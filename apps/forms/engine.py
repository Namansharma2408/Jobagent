from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .dynamic import DynamicFormRunner, FormRunResult
from .models import PhoneGroup
from .phone import group_phone_fields
from apps.applications.intelligence.adaptive_hints import (
    ResolverHints,
    ScannerHints,
)


@dataclass
class EngineResult:
    result: FormRunResult
    phone_group: PhoneGroup


class FormEngine:
    """Public facade for the complete form engine."""

    def __init__(
        self,
        profile: dict[str, Any],
        knowledge_path: str = "config/knowledge.json",
        ollama_model: str = "gpt-oss:20b",
        max_passes: int = 5,
        enable_llm: bool = False,
    ) -> None:
        if not isinstance(profile, dict):
            raise TypeError(
                "FormEngine.profile must be dict"
            )

        if max_passes < 1:
            raise ValueError(
                "FormEngine.max_passes must be >= 1"
            )

        self.profile = profile
        self.knowledge_path = knowledge_path
        self.ollama_model = ollama_model
        self.max_passes = max_passes

        self.runner = DynamicFormRunner(
            profile=self.profile,
            knowledge_path=self.knowledge_path,
            ollama_model=self.ollama_model,
            max_passes=self.max_passes,
            enable_llm=enable_llm,
        )

    def set_scanner_hints(
        self,
        scanner_hints: ScannerHints | None = None,
    ) -> None:
        if scanner_hints is None:
            return

        setter = getattr(
            self.runner,
            "set_scanner_hints",
            None,
        )

        if callable(setter):
            setter(scanner_hints)

    def set_resolver_hints(
        self,
        resolver_hints: ResolverHints | None = None,
    ) -> None:
        if resolver_hints is None:
            return

        setter = getattr(
            self.runner,
            "set_resolver_hints",
            None,
        )

        if callable(setter):
            setter(resolver_hints)

    def process(
        self,
        page: Any,
        scanner_hints: ScannerHints | None = None,
        resolver_hints: ResolverHints | None = None,
        scope: Any = None,
    ) -> EngineResult:
        """``scope``: optional Playwright Frame for iframe-hosted forms
        (fields are scanned, filled, and verified inside the frame)."""
        if page is None:
            raise ValueError(
                "FormEngine.process() requires a page"
            )

        self.set_scanner_hints(scanner_hints)
        self.set_resolver_hints(resolver_hints)

        result = self.runner.run(page, scope=scope)

        if result is None:
            raise RuntimeError(
                "DynamicFormRunner.run() returned None"
            )

        if not hasattr(result, "snapshot"):
            raise TypeError(
                "DynamicFormRunner.run() returned an invalid result"
            )

        phone_group = group_phone_fields(
            result.snapshot.fields
        )

        return EngineResult(
            result=result,
            phone_group=phone_group,
        )
