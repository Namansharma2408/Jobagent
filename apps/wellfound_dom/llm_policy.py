"""Mistral-only enforcement for the production Wellfound answer path.

Development tooling may use other providers (OpenRouter/OpenCode/Ollama),
but ``generate_answer`` in production must use Mistral exclusively:

- ``resolve_mistral()`` builds a Mistral provider from established config
  (``MISTRAL_API_KEY`` / ``MISTRAL_MODEL`` via ``MistralProvider.from_env``).
- ``require_mistral_provider(obj)`` fails closed unless ``obj`` is a
  Mistral provider instance.
- ``provider_identity(obj)`` records provider/model for logs and reports
  without exposing keys.

No fallback lives here by design: callers handle Mistral failure by
leaving the field unresolved / for review, never by switching providers.
"""

from __future__ import annotations

from typing import Any


def resolve_mistral(
    model_override: str | None = None, timeout_s: float = 60, max_tokens: int = 400
) -> Any:
    """Build the Mistral provider from established configuration."""
    from apps.llm.mistral import MistralProvider

    if model_override:
        return MistralProvider(
            model=model_override, timeout_s=timeout_s, max_tokens=max_tokens
        )
    return MistralProvider.from_env()


def is_mistral_provider(obj: Any) -> bool:
    """True only for the real Mistral provider (module + class check)."""
    try:
        from apps.llm.mistral import MistralProvider

        return isinstance(obj, MistralProvider)
    except Exception:
        return False


def require_mistral_provider(obj: Any) -> Any:
    """Return ``obj`` when it is a Mistral provider, else raise."""
    if obj is None:
        raise RuntimeError("Mistral provider unavailable (None); refusing fallback.")
    if not is_mistral_provider(obj):
        raise RuntimeError(
            f"Non-Mistral provider {type(obj).__name__} rejected from "
            "production Wellfound answer path; refusing fallback."
        )
    return obj


def provider_identity(obj: Any) -> dict[str, str]:
    """Secrets-free provider/model identity for logs and reports."""
    if obj is None:
        return {"provider": "none", "model": ""}
    try:
        from apps.llm.mistral import MistralProvider as MP
        from apps.llm.openrouter import OpenRouterProvider as OP
        from apps.llm.opencode_provider import OpenCodeProvider as OCP

        if isinstance(obj, MP):
            return {"provider": "mistral", "model": str(getattr(obj, "model", ""))}
        if isinstance(obj, OP):
            return {"provider": "openrouter", "model": str(getattr(obj, "model", ""))}
        if isinstance(obj, OCP):
            return {"provider": "opencode", "model": str(getattr(obj, "model", ""))}
    except Exception:
        pass
    name = type(obj).__name__
    lowered = name.lower()
    for key in ("mistral", "openrouter", "opencode", "ollama"):
        if key in lowered:
            return {"provider": key, "model": str(getattr(obj, "model", ""))}
    return {"provider": name, "model": str(getattr(obj, "model", ""))}
