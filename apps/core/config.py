"""Centralized configuration with strict environment parsing and validation.

All environment-driven settings live here so configuration failures are
reported once, clearly, instead of surfacing later in unrelated workers.
Auto-submit remains disabled unless explicitly enabled.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


_TRUE_VALUES = {"1", "true", "yes", "on"}
_FALSE_VALUES = {"0", "false", "no", "off"}


def _env(name: str, default: str = "") -> str:
    value = os.getenv(name, "")
    return value if value else default


def _browser_user_data_root() -> str:
    """Return the single configured persistent browser root for all commands."""
    return _env(
        "JOBAGENT_BROWSER_USER_DATA_DIR",
        _env("JOBAGENT_APPLICATION_PROFILE", "data/browser_profile"),
    )


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    if raw in _TRUE_VALUES:
        return True
    if raw in _FALSE_VALUES:
        return False
    allowed = ", ".join(sorted(_TRUE_VALUES | _FALSE_VALUES))
    raise ValueError(f"{name} must be one of: {allowed}; got {raw!r}")


def _env_int(name: str, default: int, *, minimum: int | None = None,
             maximum: int | None = None) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        value = default
    else:
        try:
            value = int(raw)
        except ValueError as exc:
            raise ValueError(f"{name} must be an integer; got {raw!r}") from exc
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}; got {value}")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} must be <= {maximum}; got {value}")
    return value


def _env_float(name: str, default: float, *, minimum: float | None = None,
               maximum: float | None = None) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        value = default
    else:
        try:
            value = float(raw)
        except ValueError as exc:
            raise ValueError(f"{name} must be a number; got {raw!r}") from exc
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError(f"{name} must be finite; got {raw!r}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}; got {value}")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} must be <= {maximum}; got {value}")
    return value


@dataclass(frozen=True)
class RetrievalWeights:
    """Hybrid ranking weights (workplan §10)."""

    exact: float = 0.30
    fts: float = 0.20
    semantic: float = 0.25
    entity: float = 0.15
    metadata: float = 0.10
    direct_boost: float = 0.20
    entity_mismatch_penalty: float = 0.45


@dataclass(frozen=True)
class Settings:
    mistral_api_key: str = field(default_factory=lambda: _env("MISTRAL_API_KEY"))
    mistral_model: str = field(
        default_factory=lambda: _env("MISTRAL_MODEL", "mistral-large-latest")
    )
    ollama_url: str = field(
        default_factory=lambda: _env("OLLAMA_URL", "http://127.0.0.1:11434")
    )
    ollama_model: str = field(default_factory=lambda: _env("OLLAMA_MODEL", "gpt-oss:20b"))
    embedding_model: str = field(
        default_factory=lambda: _env("EMBEDDING_MODEL", "nomic-embed-text:latest")
    )
    database_url: str = field(default_factory=lambda: _env("DATABASE_URL", ""))
    auto_submit_enabled: bool = field(
        default_factory=lambda: _env_bool("AUTO_SUBMIT_ENABLED", False)
    )

    # Authorized, human-supervised Indeed browser discovery. Disabled by default.
    indeed_authorized_browser: bool = field(
        default_factory=lambda: _env_bool("JOBAGENT_INDEED_AUTHORIZED_BROWSER", False)
    )
    # Separate capability; discovery never implicitly enables submission.
    indeed_authorized_apply: bool = field(
        default_factory=lambda: _env_bool("JOBAGENT_INDEED_AUTHORIZED_APPLY", False)
    )

    google_forms_enabled: bool = field(
        default_factory=lambda: _env_bool("GOOGLE_FORMS_ENABLED", True)
    )
    google_forms_workers: int = field(
        default_factory=lambda: _env_int("GOOGLE_FORMS_WORKERS", 2, minimum=1, maximum=32)
    )
    google_forms_max_attempts: int = field(
        default_factory=lambda: _env_int("GOOGLE_FORMS_MAX_ATTEMPTS", 3, minimum=1, maximum=20)
    )
    google_forms_timeout_ms: int = field(
        default_factory=lambda: _env_int("GOOGLE_FORMS_TIMEOUT_MS", 90000, minimum=1000)
    )
    google_forms_poll_seconds: float = field(
        default_factory=lambda: _env_float("GOOGLE_FORMS_POLL_SECONDS", 5.0, minimum=0.1)
    )
    google_forms_headless: bool = field(
        default_factory=lambda: _env_bool("GOOGLE_FORMS_HEADLESS", False)
    )
    google_forms_resume_path: str = field(
        default_factory=lambda: _env("GOOGLE_FORMS_RESUME_PATH", "")
    )
    google_forms_profile_dir: str = field(
        default_factory=_browser_user_data_root
    )

    # All browser workflows use the same persistent user-data root.
    application_profile_dir: str = field(
        default_factory=_browser_user_data_root
    )
    discovery_profile_dir: str = field(
        default_factory=_browser_user_data_root
    )
    discovery_headless: bool = field(
        default_factory=lambda: _env_bool("JOBAGENT_DISCOVERY_HEADLESS", True)
    )
    application_headless: bool = field(
        default_factory=lambda: _env_bool("JOBAGENT_APPLICATION_HEADLESS", False)
    )

    # Optional system Chrome profile selection for the application browser.
    browser_type: str = field(default_factory=lambda: _env("JOBAGENT_BROWSER_TYPE", ""))
    browser_user_data_dir: str = field(
        default_factory=lambda: _env("JOBAGENT_BROWSER_USER_DATA_DIR", "")
    )
    browser_profile_directory: str = field(
        default_factory=lambda: _env("JOBAGENT_BROWSER_PROFILE_DIRECTORY", "")
    )
    browser_executable_path: str = field(
        default_factory=lambda: _env("JOBAGENT_BROWSER_EXECUTABLE_PATH", "")
    )
    browser_channel: str = field(default_factory=lambda: _env("JOBAGENT_BROWSER_CHANNEL", ""))

    discovery_proxy_server: str = field(default_factory=lambda: _env("DISCOVERY_PROXY_SERVER"))
    discovery_proxy_username: str = field(default_factory=lambda: _env("DISCOVERY_PROXY_USERNAME"))
    discovery_proxy_password: str = field(default_factory=lambda: _env("DISCOVERY_PROXY_PASSWORD"))
    application_proxy_server: str = field(default_factory=lambda: _env("APPLICATION_PROXY_SERVER"))
    application_proxy_username: str = field(default_factory=lambda: _env("APPLICATION_PROXY_USERNAME"))
    application_proxy_password: str = field(default_factory=lambda: _env("APPLICATION_PROXY_PASSWORD"))

    discovery_concurrency: int = field(
        default_factory=lambda: _env_int("JOBAGENT_DISCOVERY_CONCURRENCY", 2, minimum=1, maximum=64)
    )
    application_concurrency: int = field(
        default_factory=lambda: _env_int("JOBAGENT_APPLICATION_CONCURRENCY", 1, minimum=1, maximum=16)
    )
    discovery_poll_seconds: float = field(
        default_factory=lambda: _env_float("JOBAGENT_DISCOVERY_POLL_SECONDS", 30.0, minimum=0.1)
    )
    application_poll_seconds: float = field(
        default_factory=lambda: _env_float("JOBAGENT_APPLICATION_POLL_SECONDS", 10.0, minimum=0.1)
    )
    ready_score_threshold: int = field(
        default_factory=lambda: _env_int("JOBAGENT_READY_SCORE_THRESHOLD", 75, minimum=0, maximum=100)
    )
    claim_lease_seconds: int = field(
        default_factory=lambda: _env_int("JOBAGENT_CLAIM_LEASE_SECONDS", 900, minimum=1)
    )
    stale_job_hours: int = field(
        default_factory=lambda: _env_int("JOBAGENT_STALE_JOB_HOURS", 168, minimum=0)
    )
    max_queued: int = field(
        default_factory=lambda: _env_int("JOBAGENT_MAX_QUEUED", 500, minimum=1)
    )
    applicant_id: str = field(
        default_factory=lambda: _env("JOBAGENT_APPLICANT_ID", "default")
    )
    retrieval_weights: RetrievalWeights = field(default_factory=RetrievalWeights)

    def __post_init__(self) -> None:
        if not self.applicant_id.strip():
            raise ValueError("JOBAGENT_APPLICANT_ID must not be empty")
        if not self.ollama_url.strip():
            raise ValueError("OLLAMA_URL must not be empty")

    @property
    def ollama_chat_url(self) -> str:
        return f"{self.ollama_url.rstrip('/')}/api/chat"

    @property
    def ollama_embeddings_url(self) -> str:
        return f"{self.ollama_url.rstrip('/')}/api/embeddings"

    @property
    def ollama_base_url(self) -> str:
        return self.ollama_url.rstrip("/")


settings = Settings()
