"""Centralized configuration.

All environment-driven settings live here so ranking constants and
provider configuration are not scattered through the codebase.

Environment variables (workplan §41):

    MISTRAL_API_KEY
    MISTRAL_MODEL
    OLLAMA_URL
    OLLAMA_MODEL
    EMBEDDING_MODEL
    DATABASE_URL
    AUTO_SUBMIT_ENABLED

Defaults are safe: auto-submit is disabled unless explicitly enabled.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env(name: str, default: str = "") -> str:
    value = os.getenv(name, "")
    return value if value else default


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name, "").strip().lower()
    if not value:
        return default
    return value in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class RetrievalWeights:
    """Hybrid ranking weights (workplan §10).

    final_score is a weighted blend plus a direct-match boost and an
    entity-mismatch penalty. Keep all tuning here, never at call sites.
    """

    exact: float = 0.30
    fts: float = 0.20
    semantic: float = 0.25
    entity: float = 0.15
    metadata: float = 0.10
    direct_boost: float = 0.20
    entity_mismatch_penalty: float = 0.45


@dataclass(frozen=True)
class Settings:
    mistral_api_key: str = field(
        default_factory=lambda: _env("MISTRAL_API_KEY")
    )
    mistral_model: str = field(
        default_factory=lambda: _env(
            "MISTRAL_MODEL", "mistral-large-latest"
        )
    )
    ollama_url: str = field(
        default_factory=lambda: _env(
            "OLLAMA_URL", "http://127.0.0.1:11434"
        )
    )
    ollama_model: str = field(
        default_factory=lambda: _env("OLLAMA_MODEL", "gpt-oss:20b")
    )
    embedding_model: str = field(
        default_factory=lambda: _env(
            "EMBEDDING_MODEL", "nomic-embed-text:latest"
        )
    )
    database_url: str = field(
        default_factory=lambda: _env("DATABASE_URL", "")
    )
    auto_submit_enabled: bool = field(
        default_factory=lambda: _env_bool(
            "AUTO_SUBMIT_ENABLED", False
        )
    )
    google_forms_enabled: bool = field(
        default_factory=lambda: _env_bool(
            "GOOGLE_FORMS_ENABLED", True
        )
    )
    google_forms_workers: int = field(
        default_factory=lambda: int(_env("GOOGLE_FORMS_WORKERS", "2"))
    )
    google_forms_max_attempts: int = field(
        default_factory=lambda: int(_env("GOOGLE_FORMS_MAX_ATTEMPTS", "3"))
    )
    google_forms_timeout_ms: int = field(
        default_factory=lambda: int(_env("GOOGLE_FORMS_TIMEOUT_MS", "90000"))
    )
    google_forms_poll_seconds: float = field(
        default_factory=lambda: float(_env("GOOGLE_FORMS_POLL_SECONDS", "5"))
    )
    google_forms_headless: bool = field(
        default_factory=lambda: _env_bool(
            "GOOGLE_FORMS_HEADLESS", False
        )
    )
    google_forms_resume_path: str = field(
        default_factory=lambda: _env("GOOGLE_FORMS_RESUME_PATH", "")
    )
    google_forms_profile_dir: str = field(
        default_factory=lambda: _env(
            "GOOGLE_FORMS_PROFILE_DIR", "data/browser_profile_google_forms"
        )
    )
    # --- Discovery / application separation (browser isolation) -----
    application_profile_dir: str = field(
        default_factory=lambda: _env(
            "JOBAGENT_APPLICATION_PROFILE", "data/browser_profile"
        )
    )
    discovery_profile_dir: str = field(
        default_factory=lambda: _env(
            "JOBAGENT_DISCOVERY_PROFILE", "data/browser_profile_discovery"
        )
    )
    discovery_headless: bool = field(
        default_factory=lambda: _env_bool("JOBAGENT_DISCOVERY_HEADLESS", True)
    )
    application_headless: bool = field(
        default_factory=lambda: _env_bool("JOBAGENT_APPLICATION_HEADLESS", False)
    )
    discovery_proxy_server: str = field(
        default_factory=lambda: _env("DISCOVERY_PROXY_SERVER")
    )
    discovery_proxy_username: str = field(
        default_factory=lambda: _env("DISCOVERY_PROXY_USERNAME")
    )
    discovery_proxy_password: str = field(
        default_factory=lambda: _env("DISCOVERY_PROXY_PASSWORD")
    )
    application_proxy_server: str = field(
        default_factory=lambda: _env("APPLICATION_PROXY_SERVER")
    )
    application_proxy_username: str = field(
        default_factory=lambda: _env("APPLICATION_PROXY_USERNAME")
    )
    application_proxy_password: str = field(
        default_factory=lambda: _env("APPLICATION_PROXY_PASSWORD")
    )
    discovery_concurrency: int = field(
        default_factory=lambda: int(_env("JOBAGENT_DISCOVERY_CONCURRENCY", "2"))
    )
    application_concurrency: int = field(
        default_factory=lambda: int(_env("JOBAGENT_APPLICATION_CONCURRENCY", "1"))
    )
    discovery_poll_seconds: float = field(
        default_factory=lambda: float(_env("JOBAGENT_DISCOVERY_POLL_SECONDS", "30"))
    )
    application_poll_seconds: float = field(
        default_factory=lambda: float(_env("JOBAGENT_APPLICATION_POLL_SECONDS", "10"))
    )
    ready_score_threshold: int = field(
        default_factory=lambda: int(_env("JOBAGENT_READY_SCORE_THRESHOLD", "75"))
    )
    claim_lease_seconds: int = field(
        default_factory=lambda: int(_env("JOBAGENT_CLAIM_LEASE_SECONDS", "900"))
    )
    stale_job_hours: int = field(
        default_factory=lambda: int(_env("JOBAGENT_STALE_JOB_HOURS", "168"))
    )
    max_queued: int = field(
        default_factory=lambda: int(_env("JOBAGENT_MAX_QUEUED", "500"))
    )
    applicant_id: str = field(
        default_factory=lambda: _env("JOBAGENT_APPLICANT_ID", "default")
    )
    retrieval_weights: RetrievalWeights = field(
        default_factory=RetrievalWeights
    )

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
