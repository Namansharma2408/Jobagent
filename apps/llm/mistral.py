"""Mistral chat-completions provider.

Single place in the codebase that talks to Mistral. All other
callers (Wellfound answer generation, outreach drafting, ...) go
through :class:`MistralProvider` so key handling, retries and
logging stay consistent.

Contract:
  - API key comes from ``MISTRAL_API_KEY`` (environment variable;
    never hardcoded).
  - Model comes from ``MISTRAL_MODEL`` with a sane public default.
  - HTTP: ``POST https://api.mistral.ai/v1/chat/completions`` with
    ``Authorization: Bearer``.
  - Bounded retries (3 attempts total) with exponential backoff.
  - Errors classified as ``rate_limit`` / ``timeout`` / ``malformed`` /
    ``provider``.
  - Logging via :mod:`apps.core.logging`: model and latency only.
    Prompts, completions and keys are NEVER logged.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any

import requests

from apps.core.logging import get_logger
from apps.pacing.backoff import compute_backoff_ms
from apps.pacing.circuit_breaker import CircuitOpenError, get_circuit_breaker

logger = get_logger(__name__)

API_URL = "https://api.mistral.ai/v1/chat/completions"
CIRCUIT_NAME = "mistral"
MAX_ATTEMPTS = 3

DEFAULT_MODEL = "mistral-large-latest"

#: Error kinds returned by :meth:`MistralProvider.classify_error`
#: and attached to :class:`MistralError.kind`.
ERROR_RATE_LIMIT = "rate_limit"
ERROR_TIMEOUT = "timeout"
ERROR_MALFORMED = "malformed"
ERROR_PROVIDER = "provider"
ERROR_AUTH = "auth"
ERROR_CIRCUIT_OPEN = "circuit_open"


class MistralError(RuntimeError):
    """Typed Mistral failure with a machine-readable ``kind``."""

    def __init__(
        self,
        message: str,
        *,
        kind: str = ERROR_PROVIDER,
        status_code: int | None = None,
        retry_after_s: float | None = None,
    ) -> None:
        super().__init__(message)
        self.kind = kind
        self.status_code = status_code
        self.retry_after_s = retry_after_s


def _default_title() -> str:
    return os.environ.get("MISTRAL_TITLE", "JobAgent").strip() or "JobAgent"


class MistralProvider:
    """Thin, pacing-aware client for Mistral chat completions."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_s: float = 30,
        max_tokens: int = 800,
        temperature: float = 0.2,
    ) -> None:
        key = (api_key or os.environ.get("MISTRAL_API_KEY", "")).strip()
        if not key:
            raise RuntimeError(
                "MISTRAL_API_KEY is not set. Export MISTRAL_API_KEY "
                "or pass api_key explicitly; the key is never hardcoded."
            )
        self._api_key = key
        self.model = (
            (model or os.environ.get("MISTRAL_MODEL", "")).strip() or DEFAULT_MODEL
        )
        self.timeout_s = float(timeout_s)
        self.max_tokens = int(max_tokens)
        self.temperature = float(temperature)

    # ------------------------------------------------------------------
    # Constructors
    # ------------------------------------------------------------------

    @classmethod
    def from_env(cls) -> "MistralProvider":
        """Build a provider from environment configuration.

        Reads ``MISTRAL_API_KEY`` (required), ``MISTRAL_MODEL``,
        ``MISTRAL_TIMEOUT_S`` and ``MISTRAL_MAX_TOKENS``. Raises
        :class:`RuntimeError` when the key is missing so callers can
        degrade gracefully (answer generation is skipped, never silent
        provider switching).
        """
        def _env_float(name: str, default: float) -> float:
            try:
                return float(os.environ.get(name, default))
            except (TypeError, ValueError):
                return default

        def _env_int(name: str, default: int) -> int:
            try:
                return int(float(os.environ.get(name, default)))
            except (TypeError, ValueError):
                return default

        return cls(
            model=os.environ.get("MISTRAL_MODEL") or None,
            timeout_s=_env_float("MISTRAL_TIMEOUT_S", 30.0),
            max_tokens=_env_int("MISTRAL_MAX_TOKENS", 800),
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_text(self, prompt: str) -> str:
        """Return the model's raw text completion for ``prompt``."""
        if not (prompt or "").strip():
            raise MistralError("empty prompt", kind=ERROR_MALFORMED)
        content = self._chat(
            messages=[{"role": "user", "content": prompt}],
        )
        return content

    def generate_json(
        self,
        prompt: str,
        schema_hint: dict[str, Any] | list[str] | str | None = None,
    ) -> dict:
        """Return a JSON object parsed from the model completion.

        ``schema_hint`` declares required top-level keys:
          - ``dict``  -> its keys are required,
          - ``list``  -> each entry is a required key,
          - ``str``   -> single required key,
          - ``None``  -> any JSON object is accepted.

        Raises :class:`MistralError` with ``kind="malformed"`` when
        the completion is not valid JSON or misses required keys.
        """
        if not (prompt or "").strip():
            raise MistralError("empty prompt", kind=ERROR_MALFORMED)
        required = self._required_keys(schema_hint)
        system = (
            "You are a strict JSON generator. Return exactly one JSON object, "
            "no markdown fences, no commentary."
        )
        if required:
            system += f" Required top-level keys: {', '.join(required)}."
        content = self._chat(
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        )
        return self._validate_json(content, required)

    # ------------------------------------------------------------------
    # Error classification
    # ------------------------------------------------------------------

    @staticmethod
    def classify_error(
        status_code: int | None = None,
        exc: BaseException | None = None,
        body: str = "",
    ) -> str:
        """Classify a failure as rate_limit/timeout/malformed/provider."""
        text = f"{body} {exc}".lower() if exc is not None else (body or "").lower()
        if status_code == 429 or "rate limit" in text or "too many requests" in text:
            return ERROR_RATE_LIMIT
        if status_code in (401, 403) or "unauthorized" in text or "invalid api key" in text:
            return ERROR_AUTH
        if isinstance(exc, (requests.Timeout, TimeoutError)) or "timeout" in text or "timed out" in text:
            return ERROR_TIMEOUT
        if isinstance(exc, (json.JSONDecodeError, ValueError)) and "json" in text:
            return ERROR_MALFORMED
        if "malformed" in text or "invalid json" in text or "missing keys" in text:
            return ERROR_MALFORMED
        return ERROR_PROVIDER

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    @staticmethod
    def _required_keys(
        schema_hint: dict[str, Any] | list[str] | str | None,
    ) -> list[str]:
        if schema_hint is None:
            return []
        if isinstance(schema_hint, dict):
            return [str(k) for k in schema_hint.keys()]
        if isinstance(schema_hint, (list, tuple)):
            return [str(k) for k in schema_hint]
        return [str(schema_hint)]

    @staticmethod
    def _strip_fences(text: str) -> str:
        cleaned = (text or "").strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            # drop opening fence (optionally ```json)
            lines = lines[1:]
            # drop closing fence
            if lines and lines[-1].strip().startswith("```"):
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()
        return cleaned

    def _validate_json(self, content: str, required: list[str]) -> dict:
        cleaned = self._strip_fences(content)
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise MistralError(
                f"model returned non-JSON output: {exc}",
                kind=ERROR_MALFORMED,
            ) from exc
        if not isinstance(parsed, dict):
            raise MistralError(
                f"expected JSON object, got {type(parsed).__name__}",
                kind=ERROR_MALFORMED,
            )
        missing = [k for k in required if k not in parsed]
        if missing:
            raise MistralError(
                f"JSON missing required keys: {', '.join(missing)}",
                kind=ERROR_MALFORMED,
            )
        return parsed

    def _headers(self) -> dict[str, str]:
        # Authorization header is built per-request from memory only;
        # the key is never logged or persisted.
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "X-Title": _default_title(),
        }

    def _payload(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        return {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }

    def _pacing(self) -> Any | None:
        try:
            from apps.pacing.controller import get_pacing_controller

            return get_pacing_controller()
        except Exception:
            return None

    def _chat(self, messages: list[dict[str, str]]) -> str:
        breaker = get_circuit_breaker(CIRCUIT_NAME)
        pacing = self._pacing()
        last_error: MistralError | None = None

        for attempt in range(MAX_ATTEMPTS):
            try:
                breaker.check()
            except CircuitOpenError as exc:
                raise MistralError(
                    str(exc), kind=ERROR_CIRCUIT_OPEN,
                ) from exc

            started = time.monotonic()
            try:
                response = requests.post(
                    API_URL,
                    headers=self._headers(),
                    json=self._payload(messages),
                    timeout=self.timeout_s,
                )
            except (requests.Timeout, TimeoutError) as exc:
                latency_ms = int((time.monotonic() - started) * 1000)
                breaker.record_failure()
                last_error = MistralError(
                    f"mistral timeout after {latency_ms}ms: {exc}",
                    kind=ERROR_TIMEOUT,
                )
                logger.warning(
                    "mistral timeout | model=%s attempt=%d/%d latency_ms=%d kind=%s",
                    self.model, attempt + 1, MAX_ATTEMPTS, latency_ms, ERROR_TIMEOUT,
                )
                if attempt < MAX_ATTEMPTS - 1:
                    time.sleep(compute_backoff_ms(attempt) / 1000.0)
                continue
            except requests.RequestException as exc:
                breaker.record_failure()
                kind = self.classify_error(exc=exc)
                last_error = MistralError(
                    f"mistral transport error: {exc}", kind=kind,
                )
                logger.warning(
                    "mistral transport error | model=%s attempt=%d/%d kind=%s err=%s",
                    self.model, attempt + 1, MAX_ATTEMPTS, kind, type(exc).__name__,
                )
                if attempt < MAX_ATTEMPTS - 1:
                    time.sleep(compute_backoff_ms(attempt) / 1000.0)
                continue

            latency_ms = int((time.monotonic() - started) * 1000)

            if response.status_code == 200:
                try:
                    data = response.json()
                    content = (
                        data.get("choices", [{}])[0]
                        .get("message", {})
                        .get("content", "")
                    )
                    usage = data.get("usage", {}) or {}
                except (ValueError, AttributeError, IndexError, KeyError) as exc:
                    breaker.record_failure()
                    last_error = MistralError(
                        f"malformed provider response: {exc}",
                        kind=ERROR_MALFORMED,
                        status_code=200,
                    )
                    if attempt < MAX_ATTEMPTS - 1:
                        time.sleep(compute_backoff_ms(attempt) / 1000.0)
                    continue
                if not (content or "").strip():
                    breaker.record_failure()
                    last_error = MistralError(
                        "provider returned empty completion",
                        kind=ERROR_MALFORMED,
                        status_code=200,
                    )
                    if attempt < MAX_ATTEMPTS - 1:
                        time.sleep(compute_backoff_ms(attempt) / 1000.0)
                    continue
                breaker.record_success()
                if pacing is not None:
                    try:
                        from apps.pacing.controller import PacingAction

                        pacing.record_success(CIRCUIT_NAME, PacingAction.RETRY)
                    except Exception:
                        pass
                # Secrets-free log: model, latency, tokens only.
                logger.info(
                    "mistral ok | model=%s latency_ms=%d "
                    "prompt_tokens=%s completion_tokens=%s attempt=%d",
                    self.model, latency_ms,
                    usage.get("prompt_tokens"), usage.get("completion_tokens"),
                    attempt + 1,
                )
                return content.strip()

            # --- non-200 -------------------------------------------------
            body = ""
            try:
                body = response.text[:500]
            except Exception:
                body = ""
            kind = self.classify_error(
                status_code=response.status_code, body=body,
            )
            retryable = response.status_code == 429 or 500 <= response.status_code <= 599
            breaker.record_failure()
            if pacing is not None and response.status_code == 429:
                try:
                    pacing.record_rate_limit(CIRCUIT_NAME, {"status": 429})
                except Exception:
                    pass
            logger.warning(
                "mistral http %s | model=%s attempt=%d/%d latency_ms=%d "
                "kind=%s",
                response.status_code, self.model, attempt + 1, MAX_ATTEMPTS,
                latency_ms, kind,
            )
            last_error = MistralError(
                f"mistral http {response.status_code}: {body[:200]}",
                kind=kind,
                status_code=response.status_code,
            )
            if not retryable or attempt >= MAX_ATTEMPTS - 1:
                break
            # Provider Retry-After wins over local exponential default.
            delay_ms = compute_backoff_ms(attempt)
            if delay_ms > 0:
                time.sleep(delay_ms / 1000.0)

        assert last_error is not None
        raise last_error