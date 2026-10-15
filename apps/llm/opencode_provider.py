"""OpenCode CLI provider (last-resort fallback for answer generation).

Single place in the codebase that talks to the ``opencode`` CLI. It is used
only when the primary providers (Mistral, then OpenRouter) are unreachable,
and only via explicit selection in the live dry-run runner — never silently.

Contract:
  - Binary comes from ``OPENCODE_BIN`` (default: ``opencode`` on PATH).
  - Model comes from ``OPENCODE_MODEL`` with a sane verified default.
  - Runs ``opencode run --model <model> <prompt>`` non-interactively with a
    bounded timeout; prompts/completions are NEVER logged.
  - Errors classified as ``rate_limit`` / ``timeout`` / ``malformed`` /
    ``provider`` (plus ``auth`` / ``circuit_open`` for callers).
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from typing import Any

from apps.core.logging import get_logger
from apps.pacing.backoff import compute_backoff_ms
from apps.pacing.circuit_breaker import CircuitOpenError, get_circuit_breaker

logger = get_logger(__name__)

CIRCUIT_NAME = "opencode"
MAX_ATTEMPTS = 2

DEFAULT_MODEL = "opencode/muse-spark-1.3-contributor-free"

ERROR_RATE_LIMIT = "rate_limit"
ERROR_TIMEOUT = "timeout"
ERROR_MALFORMED = "malformed"
ERROR_PROVIDER = "provider"
ERROR_AUTH = "auth"
ERROR_CIRCUIT_OPEN = "circuit_open"

_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07")


class OpenCodeError(RuntimeError):
    """Typed OpenCode CLI failure with a machine-readable ``kind``."""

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


def _strip_progress(output: str) -> str:
    """Remove ANSI codes and ``> ...`` progress lines from CLI output."""
    text = _ANSI_RE.sub("", output or "")
    kept = [
        line for line in (l.strip() for l in text.splitlines())
        if line and not line.startswith(">") and line not in {"build"}
    ]
    return "\n".join(kept).strip()


class OpenCodeProvider:
    """Thin client for ``opencode run`` used for answer drafting."""

    def __init__(
        self,
        model: str | None = None,
        timeout_s: float = 120,
        max_tokens: int = 800,
        temperature: float = 0.2,
        bin_path: str | None = None,
    ) -> None:
        self.model = (
            (model or os.environ.get("OPENCODE_MODEL", "")).strip() or DEFAULT_MODEL
        )
        self.timeout_s = float(timeout_s)
        self.max_tokens = int(max_tokens)
        self.temperature = float(temperature)
        self.bin = (bin_path or os.environ.get("OPENCODE_BIN", "")).strip() or "opencode"
        if shutil.which(self.bin) is None:
            raise RuntimeError(
                f"OpenCode binary not found: {self.bin!r}. Install opencode or set OPENCODE_BIN."
            )

    @classmethod
    def from_env(cls) -> "OpenCodeProvider":
        return cls()

    @staticmethod
    def classify_error(text: str = "") -> str:
        low = (text or "").lower()
        if "unauthorized" in low or "invalid token" in low or "forbidden" in low:
            return ERROR_AUTH
        if "rate limit" in low or "rate-limited" in low or "429" in low:
            return ERROR_RATE_LIMIT
        if "timed out" in low or "timeout" in low:
            return ERROR_TIMEOUT
        if "does not exist" in low or "not found" in low:
            return ERROR_MALFORMED
        return ERROR_PROVIDER

    def generate_text(self, prompt: str) -> str:
        if not (prompt or "").strip():
            raise OpenCodeError("empty prompt", kind=ERROR_MALFORMED)
        breaker = get_circuit_breaker(CIRCUIT_NAME)
        last_error: OpenCodeError | None = None
        # Constrained wrapper: the runner needs raw answer text, not chat.
        full_prompt = (
            "Reply with only the requested answer text, no preamble, "
            "no markdown fences, no commentary.\n\n" + prompt
        )
        for attempt in range(MAX_ATTEMPTS):
            try:
                breaker.check()
            except CircuitOpenError as exc:
                raise OpenCodeError(str(exc), kind=ERROR_CIRCUIT_OPEN) from exc
            started = time.monotonic()
            try:
                proc = subprocess.run(
                    [self.bin, "run", "--model", self.model, full_prompt],
                    capture_output=True,
                    text=True,
                    timeout=self.timeout_s,
                )
            except subprocess.TimeoutExpired as exc:
                latency_ms = int((time.monotonic() - started) * 1000)
                breaker.record_failure()
                last_error = OpenCodeError(
                    f"opencode timeout after {latency_ms}ms", kind=ERROR_TIMEOUT
                )
                logger.warning(
                    "opencode timeout | model=%s attempt=%d/%d latency_ms=%d",
                    self.model, attempt + 1, MAX_ATTEMPTS, latency_ms,
                )
                if attempt < MAX_ATTEMPTS - 1:
                    time.sleep(compute_backoff_ms(attempt) / 1000.0)
                continue
            except OSError as exc:
                breaker.record_failure()
                last_error = OpenCodeError(f"opencode exec failed: {exc}", kind=ERROR_PROVIDER)
                break
            latency_ms = int((time.monotonic() - started) * 1000)
            combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
            if proc.returncode == 0:
                content = _strip_progress(proc.stdout or "")
                if not content:
                    breaker.record_failure()
                    last_error = OpenCodeError(
                        "opencode returned empty completion", kind=ERROR_MALFORMED
                    )
                    if attempt < MAX_ATTEMPTS - 1:
                        time.sleep(compute_backoff_ms(attempt) / 1000.0)
                    continue
                breaker.record_success()
                logger.info(
                    "opencode ok | model=%s latency_ms=%d attempt=%d",
                    self.model, latency_ms, attempt + 1,
                )
                return content.strip()
            kind = self.classify_error(combined)
            breaker.record_failure()
            logger.warning(
                "opencode rc=%s | model=%s attempt=%d/%d latency_ms=%d kind=%s",
                proc.returncode, self.model, attempt + 1, MAX_ATTEMPTS, latency_ms, kind,
            )
            last_error = OpenCodeError(
                f"opencode rc={proc.returncode}: {combined.strip()[:200]}", kind=kind
            )
            if kind in (ERROR_AUTH, ERROR_MALFORMED) or attempt >= MAX_ATTEMPTS - 1:
                break
            time.sleep(compute_backoff_ms(attempt) / 1000.0)
        assert last_error is not None
        raise last_error

    def generate_json(self, prompt: str, schema_hint: Any | None = None) -> dict:
        import json as _json

        text = self.generate_text(prompt + "\nReturn exactly one JSON object.")
        cleaned = text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()[1:]
            if lines and lines[-1].strip().startswith("```"):
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()
        try:
            parsed = _json.loads(cleaned)
        except ValueError as exc:
            raise OpenCodeError(f"non-JSON output: {exc}", kind=ERROR_MALFORMED) from exc
        if not isinstance(parsed, dict):
            raise OpenCodeError("expected JSON object", kind=ERROR_MALFORMED)
        return parsed
