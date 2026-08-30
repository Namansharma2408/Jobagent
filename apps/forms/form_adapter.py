from __future__ import annotations

from .engine import FormEngine


class ApplicationFormAdapter:
    """Thin bridge for the existing application state machine."""

    def __init__(self, profile: dict, knowledge_path: str = "config/knowledge.json", ollama_model: str = "gpt-oss:20b") -> None:
        self.engine = FormEngine(
            profile=profile,
            knowledge_path=knowledge_path,
            ollama_model=ollama_model,
            max_passes=5,
        )

    def process(self, page):
        return self.engine.process(page)
