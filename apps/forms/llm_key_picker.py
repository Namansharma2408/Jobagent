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

So it stays **off by default** and must not be enabled for unattended
submission. It is kept as an opt-in experiment behind the same
validation; HITL plus answer learning is the supported path.

Stdlib only (urllib); no third-party API.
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
    "model": "qwen3.5:9b",
    "url": "http://localhost:11434",
    "min_confidence": 0.8,
    "timeout_s": 20,
}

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
    numeric_question = bool(re.search(r"(how many|number of|years|yrs|days|ctc|salary|rate|percentage|\d+ ?(to|-) ?\d+)", q))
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

    def keys(self) -> list[str]:
        if self._keys is None:
            try:
                self._keys = sorted(k for k in self._list_keys() if k and not _SECRET_KEY.search(k))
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
            '{"key": <exact key from the list or null>, "confidence": <0..1>}. '
            "Use null when no key truly answers the question; never pick a loosely related key. "
            "A key about one skill never answers a question about a different skill.\nFACT KEYS:\n"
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
            reply = self._transport(body)
            content = json.loads(((reply or {}).get("message") or {}).get("content") or "{}")
        except Exception as exc:
            logger.info("LLM_KEY_PICKER_UNAVAILABLE %s", type(exc).__name__)
            return None
        key = content.get("key") if isinstance(content, dict) else None
        try:
            confidence = float(content.get("confidence", 0))
        except (TypeError, ValueError, AttributeError):
            confidence = 0.0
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
