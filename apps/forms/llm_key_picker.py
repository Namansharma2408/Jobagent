"""Optional local-LLM fact-key picker (opt-in).

When neither the deterministic resolver nor ``apps.forms.intents`` can
answer a field, a local model (Ollama) may *point at* one of the
applicant's existing fact keys. The model never writes the value: the
value is read from the fact store and validated here, so the worst case
is a wrong pointer, which the type checks below are designed to catch.

Disabled by default. Enable in ``config/automation.yaml``::

    answers:
      llm_key_picker:
        enabled: true
        model: qwen3.5:9b

or with ``JOBAGENT_LLM_KEY_PICKER=1`` (``=0`` forces it off).

Measured on this machine (RTX 4070 Laptop, 8 GB), 2026-11-28:

* Easy set (20 real questions the rules now also answer): qwen3.5:9b
  picked the right key or abstained 20/20; qwen3.5:4b was confidently
  wrong 3/20.
* **Long tail** (the questions intents/rules could NOT answer): with
  qwen3.5:9b at min_confidence 0.8 it answered 16 distinct questions and
  only ~4 picks were right by key name (e.g. "what is your age?" ->
  ``age_confirmation``, Japanese level -> ``personal.language``,
  "last working day" -> ``notice_period_days``).

Update 2026-11-29 (operator decision): the picker runs on **Mistral**
(``MISTRAL_API_KEY``) by default. Only the question, its options and the
fact *key names* are sent, never fact values. When Mistral fails, the
rest of the current application uses local Ollama, and
``primary_failed()`` turns true so the run stops after that application,
until the operator fixes the key. Besides pointing at a fact key, the
model may label a choice question as a *willingness* question ("are you
comfortable / willing ..."). That is answered Yes unless the wording
states a fact or terms (same guard as ``intents._NOT_WILLINGNESS``).
"""

from __future__ import annotations

import json
import logging
import os
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

logger = logging.getLogger(__name__)

_DEFAULTS = {
    "enabled": False,
    "provider": "mistral",
    "model": "qwen3.5:9b",
    "url": "http://localhost:11434",
    "min_confidence": 0.8,
    "timeout_s": 20,
}

# Set when the primary provider (Mistral) failed during this process.
# The run loop reads it to stop after the current application.
_PRIMARY_FAILED: dict[str, str] = {}


def primary_failed() -> str | None:
    """Why the primary provider failed in this process, or None."""
    return _PRIMARY_FAILED.get("reason")


def reset_primary_failure() -> None:
    _PRIMARY_FAILED.clear()

# Keys that must never be offered to a model or written into a form.
_SECRET_KEY = re.compile(r"(password|passphrase|secret|token|otp|verify_acc|api_key)", re.I)


@dataclass(frozen=True)
class KeyPick:
    key: str
    answer: str
    confidence: float
    reason: str


def load_settings(path: Path | None = None) -> dict[str, Any]:
    settings = dict(_DEFAULTS)
    try:
        import yaml

        cfg_path = path or Path(os.environ.get("JOBAGENT_AUTOMATION_CONFIG", "config/automation.yaml"))
        raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        section = ((raw.get("answers") or {}).get("llm_key_picker") or {})
        if isinstance(section, dict):
            settings.update({k: v for k, v in section.items() if k in _DEFAULTS})
    except Exception:
        pass
    env = os.environ.get("JOBAGENT_LLM_KEY_PICKER")
    if env is not None:
        settings["enabled"] = env.strip().lower() in {"1", "true", "yes", "on"}
    return settings


def _is_number(text: str) -> bool:
    try:
        float(str(text).replace(",", ""))
        return True
    except ValueError:
        return False


def _compatible(question: str, kind: str, options: list[str], value: Any) -> str | None:
    """Return the form-ready string for ``value`` or None if it does not fit."""
    if value is None or isinstance(value, (dict, list, tuple)):
        return None
    if isinstance(value, bool):
        text = "Yes" if value else "No"
    else:
        text = str(value).strip()
    if not text:
        return None
    q = question.lower()
    try:
        from apps.forms.intents import _YEARS, fold

        multilingual_years = bool(_YEARS.search(fold(question)))
    except Exception:
        multilingual_years = False
    numeric_question = multilingual_years or bool(
        re.search(r"(how many|number of|years|yrs|days|ctc|salary|rate|percentage|\d+ ?(to|-) ?\d+)", q))
    if (multilingual_years or re.search(r"(\bage\b|how old)", q)) and not _is_number(text):
        return None
    if re.search(r"(\bdate\b|\bday\b|dd ?/?mm|yyyy|\bwhen\b)", q) and not re.search(r"\d{1,4}[-/.]\d{1,2}|\d{6,8}|immediate", text.lower()):
        return None
    if kind == "number" and not _is_number(text):
        return None
    if numeric_question and kind in {"number", "text", ""} and not _is_number(text) and len(text) > 25:
        return None
    if isinstance(value, bool) and kind not in {"radio", "select", "combobox", "checkbox"} and not re.match(
        r"^(do|are|is|have|can|will|would|did)\b", q
    ):
        return None
    if kind != "textarea" and len(text) > 200:
        return None
    if options:
        folded = {o.strip().lower(): o for o in options}
        if text.lower() in folded:
            return folded[text.lower()]
        partial = [o for o in options if text.lower() in o.lower() or o.lower() in text.lower()]
        return partial[0] if len(partial) == 1 else None
    return text


class LLMKeyPicker:
    """Ask a local model which fact key answers a question."""

    def __init__(
        self,
        *,
        list_keys: Callable[[], list[str]],
        lookup: Callable[[str], Any],
        settings: dict[str, Any] | None = None,
        transport: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    ) -> None:
        self.settings = settings or load_settings()
        self._list_keys = list_keys
        self._lookup = lookup
        self._transport = transport or self._http
        self._primary = None if transport is not None else self._primary_transport()
        self._keys: list[str] | None = None
        self._memo: dict[tuple, KeyPick | None] = {}

    @property
    def enabled(self) -> bool:
        return bool(self.settings.get("enabled"))

    def _http(self, body: dict[str, Any]) -> dict[str, Any]:
        url = str(self.settings["url"]).rstrip("/") + "/api/chat"
        request = urllib.request.Request(
            url, json.dumps(body).encode("utf-8"), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=float(self.settings["timeout_s"])) as response:
            return json.load(response)

    def _primary_transport(self) -> Callable[[dict[str, Any]], dict[str, Any]] | None:
        """Mistral, wrapped to look like an Ollama /api/chat reply."""
        if str(self.settings.get("provider", "mistral")).lower() != "mistral":
            return None
        try:
            from apps.llm.mistral import MistralProvider

            provider = MistralProvider.from_env()
        except Exception as exc:  # missing key: fall back now, and stop the run after this application
            _PRIMARY_FAILED.setdefault("reason", f"mistral unavailable ({type(exc).__name__})")
            return None

        def call(body: dict[str, Any]) -> dict[str, Any]:
            return {"message": {"content": provider._chat(body["messages"])}}

        return call

    def _ask(self, body: dict[str, Any]) -> dict[str, Any]:
        if self._primary is not None and not primary_failed():
            try:
                return self._primary(body)
            except Exception as exc:
                _PRIMARY_FAILED.setdefault("reason", f"mistral failed ({getattr(exc, 'kind', type(exc).__name__)})")
                logger.warning("LLM_KEY_PICKER_PRIMARY_FAILED %s; using Ollama for this application", primary_failed())
        return self._transport(body)

    def keys(self) -> list[str]:
        if self._keys is None:
            try:
                # Only canonical, namespaced keys ("location.current_city").
                # Legacy keys named after one question ("do_you_have_5_years_...")
                # were the model's most common wrong picks (eval 2026-11-29).
                self._keys = sorted(
                    k for k in self._list_keys() if k and "." in k and not _SECRET_KEY.search(k)
                )
            except Exception:
                self._keys = []
        return self._keys

    def pick(self, question: str, *, kind: str = "", options: list[str] | None = None) -> KeyPick | None:
        if not self.enabled or not question.strip():
            return None
        options = [str(o) for o in (options or []) if str(o).strip()]
        memo_key = (question.strip().lower(), kind, tuple(options))
        if memo_key in self._memo:
            return self._memo[memo_key]
        result = self._pick(question, kind, options)
        self._memo[memo_key] = result
        return result

    def _pick(self, question: str, kind: str, options: list[str]) -> KeyPick | None:
        keys = self.keys()
        if not keys:
            return None
        system = (
            "You map job-application form questions to the applicant's stored fact keys. "
            "Questions may be in any language. Reply ONLY with JSON: "
            '{"key": <exact key from the list or null>, "willing": <true|false>, "confidence": <0..1>}. '
            "Use null when no key truly answers the question; never pick a loosely related key. "
            "A key about one skill never answers a question about a different skill. "
            'Set "willing" true only when the question asks whether the applicant is willing, comfortable, '
            "open or ready to do something (commute, relocate, shifts, travel, work from office, sign an "
            "agreement, take a test) rather than asking a fact about them; then key is null.\nFACT KEYS:\n"
            + "\n".join(keys)
        )
        user = question if not options else f"{question}\nOPTIONS: {' | '.join(options[:30])}"
        body = {
            "model": self.settings["model"],
            "stream": False,
            "format": "json",
            "think": False,
            "options": {"temperature": 0, "num_ctx": 8192},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        try:
            reply = self._ask(body)
            raw = ((reply or {}).get("message") or {}).get("content") or "{}"
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
            content = json.loads(raw)
        except Exception as exc:
            logger.info("LLM_KEY_PICKER_UNAVAILABLE %s", type(exc).__name__)
            return None
        key = content.get("key") if isinstance(content, dict) else None
        try:
            confidence = float(content.get("confidence", 0))
        except (TypeError, ValueError, AttributeError):
            confidence = 0.0
        if isinstance(content, dict) and content.get("willing") is True and not key:
            return self._willing(question, kind, options, confidence)
        if not key or key not in keys:
            return None
        if confidence < float(self.settings["min_confidence"]):
            logger.info("LLM_KEY_PICKER_LOW_CONFIDENCE key=%s confidence=%.2f", key, confidence)
            return None
        try:
            value = self._lookup(key)
        except Exception:
            value = None
        answer = _compatible(question, kind, options, value)
        if answer is None:
            logger.info("LLM_KEY_PICKER_INCOMPATIBLE key=%s kind=%s", key, kind)
            return None
        return KeyPick(key=key, answer=answer, confidence=confidence, reason=f"llm_key_picker:{key}")

    def _willing(self, question: str, kind: str, options: list[str], confidence: float) -> KeyPick | None:
        from apps.forms.intents import _NOT_WILLINGNESS, _yes_no, fold

        if kind not in {"radio", "select", "combobox", "checkbox"} or _NOT_WILLINGNESS.search(fold(question)):
            return None
        if confidence < float(self.settings["min_confidence"]):
            return None
        answer = _yes_no(True, kind, options)
        if answer is None:
            return None
        return KeyPick(key="operator rule", answer=answer, confidence=confidence,
                       reason="llm_key_picker:willingness (operator default: yes)")
