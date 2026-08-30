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
