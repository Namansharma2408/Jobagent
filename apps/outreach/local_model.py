"""Optional local-model role classification fallback for People Outreach.

Replaces the removed Hugging Face zero-shot classifier
(``facebook/bart-large-mnli``). The deterministic rules in
``classification.py`` stay authoritative; this module is consulted ONLY
when the rules cannot confidently classify a profile and the campaign
opts into ``rules_then_local_model`` mode.

Strict boundaries for this module:

- Talks ONLY to a locally running Ollama service (default
  ``http://127.0.0.1:11434``). No Hugging Face, no Transformers, no
  hosted-inference API, no model download of any kind.
- Lazy initialization: nothing is created at import time and no
  connection is opened until the first profile actually needs the
  fallback. Ordinary ``rules_only`` campaigns never touch this module's
  client.
- The client is a process-wide singleton, created once and reused.
- Never raises to callers: every failure mode (missing dependency,
  unavailable service, timeout, malformed response) returns ``None``
  so the deterministic classifier remains the safe fallback.
- A missing model is never pulled/downloaded silently: an inference
  error is logged once and the profile falls back to UNKNOWN.
- Circuit breaker: after a few consecutive inference failures the
  client disables itself for the process so one unreachable service
  cannot stall a whole campaign.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from dataclasses import dataclass

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Centralized configuration (env overrides supported).
# ---------------------------------------------------------------------------

DEFAULT_LOCAL_MODEL_NAME = "qwen3:1.7b"
DEFAULT_LOCAL_MODEL_HOST = "http://127.0.0.1:11434"
DEFAULT_LOCAL_MODEL_TIMEOUT_S = 10.0
DEFAULT_LOCAL_MODEL_MIN_CONFIDENCE = 0.70

#: Consecutive inference failures before the client disables itself.
CIRCUIT_BREAKER_THRESHOLD = 3

#: Categories the model may return. Canonical campaign values plus the
#: task-facing aliases; both normalize to the same RoleCategory.
ALLOWED_MODEL_CATEGORIES: tuple[str, ...] = (
    "FOUNDER",
    "FOUNDER_EXECUTIVE",
    "ENGINEERING",
    "RECRUITING",
    "HR_RECRUITING",
    "EXCLUDED",
    "NON_TARGET",
    "UNKNOWN",
)

_CATEGORY_ALIASES: dict[str, str] = {
    "FOUNDER_EXECUTIVE": "FOUNDER",
    "HR_RECRUITING": "RECRUITING",
    "NON_TARGET": "EXCLUDED",
    "OTHER_TECHNICAL": "ENGINEERING",
}

_PROMPT_TEMPLATE = """\
You classify a person's current professional role for a recruiting \
outreach campaign. Decide ONLY from the professional evidence provided \
below (job title, headline, role description). Never infer a role from \
a person's name or unrelated personal attributes.

Choose exactly one category:
- FOUNDER: founder, co-founder, CEO, or equivalent top executive
- ENGINEERING: software/technical engineering work (engineer, developer, \
SRE, DevOps, cloud, data, QA, security, engineering manager, CTO, \
technical leadership)
- RECRUITING: recruiter, talent acquisition, HR, people operations
- EXCLUDED: sales, marketing, finance, accounting, legal, customer \
support/success, operations, intern, student, trainee, apprentice
- UNKNOWN: the evidence is insufficient or ambiguous

Rules:
- If the evidence is insufficient or ambiguous, answer UNKNOWN.
- Never invent details that are not present in the input.

Respond with STRICT JSON only (no markdown, no extra text) in this \
exact shape:
{"category": "<one of FOUNDER, ENGINEERING, RECRUITING, EXCLUDED, \
UNKNOWN>", "confidence": <float between 0 and 1>, "evidence": "<short \
verbatim quote from the input that supports the decision>", "reason": \
"<one short sentence>"}

Professional evidence:
{text}\
"""


def _env_str(name: str, default: str) -> str:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip()


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw.strip())
    except ValueError:
        logger.warning("LOCAL_MODEL_INVALID_CONFIG %s=%r; using %r", name, raw, default)
        return default


def local_model_name() -> str:
    return _env_str("PEOPLE_LOCAL_MODEL", DEFAULT_LOCAL_MODEL_NAME)


def local_model_host() -> str:
    return _env_str("PEOPLE_LOCAL_MODEL_HOST", DEFAULT_LOCAL_MODEL_HOST)


def local_model_timeout_s() -> float:
    return _env_float("PEOPLE_LOCAL_MODEL_TIMEOUT_S", DEFAULT_LOCAL_MODEL_TIMEOUT_S)


def local_model_min_confidence() -> float:
    return _env_float(
        "PEOPLE_LOCAL_MODEL_MIN_CONFIDENCE", DEFAULT_LOCAL_MODEL_MIN_CONFIDENCE
    )


def build_local_model_prompt(text: str) -> str:
    """Build the strict-JSON classification prompt for one profile."""
    return _PROMPT_TEMPLATE.format(text=(text or "").strip())


# ---------------------------------------------------------------------------
# Response parsing: strict JSON, validated category, coerced fields.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LocalModelPrediction:
    """Validated local-model classification result."""

    category: str
    confidence: float
    evidence: str = ""
    reason: str = ""


def normalize_model_category(raw: object) -> str | None:
    """Normalize a model category to a canonical campaign value (or None)."""
    if not isinstance(raw, str):
        return None
    key = raw.strip().upper()
    if not key:
        return None
    if key in _CATEGORY_ALIASES:
        key = _CATEGORY_ALIASES[key]
    if key in ALLOWED_MODEL_CATEGORIES and key not in _CATEGORY_ALIASES:
        return key
    return None


def parse_local_model_response(raw: object) -> LocalModelPrediction | None:
    """Parse and validate the model's JSON text. None when unusable.

    Accepts only a JSON object with a valid category and a numeric
    confidence in [0, 1]; evidence/reason must be string-coercible.
    """
    if isinstance(raw, (bytes, bytearray)):
        try:
            raw = raw.decode("utf-8")
        except Exception:
            return None
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text:
        return None
    try:
        payload = json.loads(text)
    except Exception:
        logger.info("LOCAL_MODEL_MALFORMED_RESPONSE not-json")
        return None
    if not isinstance(payload, dict):
        logger.info("LOCAL_MODEL_MALFORMED_RESPONSE not-object")
        return None
    category = normalize_model_category(payload.get("category"))
    if category is None:
        logger.info(
            "LOCAL_MODEL_MALFORMED_RESPONSE category=%r", payload.get("category")
        )
        return None
    confidence = payload.get("confidence")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        logger.info("LOCAL_MODEL_MALFORMED_RESPONSE confidence=%r", confidence)
        return None
    try:
        confidence_f = float(confidence)
    except Exception:
        return None
    if not 0.0 <= confidence_f <= 1.0:
        logger.info("LOCAL_MODEL_MALFORMED_RESPONSE confidence=%.3f", confidence_f)
        return None

    def _as_str(value: object) -> str:
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        return str(value).strip()

    return LocalModelPrediction(
        category=category,
        confidence=round(confidence_f, 4),
        evidence=_as_str(payload.get("evidence")),
        reason=_as_str(payload.get("reason")),
    )


# ---------------------------------------------------------------------------
# Classifier (lazy singleton Ollama client).
# ---------------------------------------------------------------------------


def _extract_response_text(response: object) -> str:
    """Pull the generated text out of an ollama generate response."""
    if response is None:
        return ""
    if isinstance(response, dict):
        text = response.get("response", "")
    else:
        text = getattr(response, "response", "")
    if isinstance(text, (bytes, bytearray)):
        try:
            return text.decode("utf-8")
        except Exception:
            return ""
    return text if isinstance(text, str) else str(text or "")


class OllamaLocalModelClassifier:
    """Thin wrapper around a lazily-created Ollama client.

    ``client_factory`` is injectable for unit tests so no Ollama service
    is ever required to exercise this class.
    """

    def __init__(
        self,
        model_name: str | None = None,
        host: str | None = None,
        timeout_s: float | None = None,
        client_factory=None,
    ) -> None:
        self._model_name = model_name or local_model_name()
        self._host = (host or local_model_host()).rstrip("/")
        try:
            self._timeout_s = (
                float(timeout_s)
                if timeout_s is not None
                else local_model_timeout_s()
            )
        except (TypeError, ValueError):
            self._timeout_s = DEFAULT_LOCAL_MODEL_TIMEOUT_S
        if self._timeout_s <= 0:
            self._timeout_s = DEFAULT_LOCAL_MODEL_TIMEOUT_S
        self._client_factory = client_factory
        self._client = None
        self._load_failed = False
        self._disabled = False
        self._consecutive_failures = 0
        self._lock = threading.Lock()

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def host(self) -> str:
        return self._host

    def _ensure_client(self):
        """Return the shared Ollama client, loading it once; None on failure."""
        if self._client is not None:
            return self._client
        if self._load_failed:
            return None
        with self._lock:
            if self._client is not None:
                return self._client
            if self._load_failed:
                return None
            factory = self._client_factory
            if factory is None:
                try:
                    import ollama  # type: ignore
                except Exception:
                    logger.warning("LOCAL_MODEL_UNAVAILABLE ollama-missing")
                    self._load_failed = True
                    return None

                def factory():  # noqa: E306 - closure over host/timeout
                    return ollama.Client(host=self._host, timeout=self._timeout_s)

            try:
                self._client = factory()
            except Exception as exc:
                logger.warning(
                    "LOCAL_MODEL_CLIENT_INIT_FAILED host=%s error=%s",
                    self._host,
                    type(exc).__name__,
                )
                self._load_failed = True
                return None
            return self._client

    def _note_failure(self) -> None:
        self._consecutive_failures += 1
        if self._consecutive_failures >= CIRCUIT_BREAKER_THRESHOLD:
            if not self._disabled:
                logger.warning(
                    "LOCAL_MODEL_DISABLED consecutive_failures=%d host=%s",
                    self._consecutive_failures,
                    self._host,
                )
            self._disabled = True

    def _note_success(self) -> None:
        self._consecutive_failures = 0

    def classify(self, text: str) -> LocalModelPrediction | None:
        """Classify one text; None when unavailable/failed/malformed."""
        cleaned = (text or "").strip()
        if not cleaned:
            return None
        with self._lock:
            if self._disabled:
                logger.info("LOCAL_MODEL_FALLBACK_DETERMINISTIC circuit-open")
                return None
        client = self._ensure_client()
        if client is None:
            logger.info("LOCAL_MODEL_FALLBACK_DETERMINISTIC client-unavailable")
            return None
        try:
            response = client.generate(
                model=self._model_name,
                prompt=build_local_model_prompt(cleaned),
                format="json",
                stream=False,
                options={"temperature": 0.0, "num_predict": 256},
            )
        except Exception as exc:
            self._note_failure()
            logger.warning(
                "LOCAL_MODEL_INFERENCE_FAILED model=%s error=%s",
                self._model_name,
                type(exc).__name__,
            )
            return None
        raw = _extract_response_text(response)
        prediction = parse_local_model_response(raw)
        if prediction is None:
            self._note_failure()
            return None
        self._note_success()
        return prediction


# ---------------------------------------------------------------------------
# Process-wide singleton (lazy, reused across profiles).
# ---------------------------------------------------------------------------

_instance: OllamaLocalModelClassifier | None = None
_instance_lock = threading.Lock()


def get_local_model_classifier(
    model_name: str | None = None,
    host: str | None = None,
    timeout_s: float | None = None,
) -> OllamaLocalModelClassifier:
    """Return the shared classifier (created once, then reused)."""
    global _instance
    if _instance is not None:
        if model_name is not None and _instance.model_name != model_name:
            with _instance_lock:
                if _instance is not None and _instance.model_name != model_name:
                    _instance = OllamaLocalModelClassifier(
                        model_name=model_name, host=host, timeout_s=timeout_s
                    )
        return _instance
    with _instance_lock:
        if _instance is None:
            _instance = OllamaLocalModelClassifier(
                model_name=model_name, host=host, timeout_s=timeout_s
            )
        elif model_name is not None and _instance.model_name != model_name:
            _instance = OllamaLocalModelClassifier(
                model_name=model_name, host=host, timeout_s=timeout_s
            )
        return _instance


def reset_local_model_classifier() -> None:
    """Drop the shared instance (for tests)."""
    global _instance
    with _instance_lock:
        _instance = None
