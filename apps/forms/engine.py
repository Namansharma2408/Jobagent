from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .dynamic import DynamicFormRunner, FormRunResult
from .models import PhoneGroup
from .phone import group_phone_fields
from apps.applications.intelligence.adaptive_hints import ResolverHints, ScannerHints


@dataclass
class EngineResult:
    result: FormRunResult
    phone_group: PhoneGroup


class FormEngine:
    """Public facade for the complete form engine."""

    def __init__(
        self,
        profile: dict,
        knowledge_path: str = "config/knowledge.json",
        ollama_model: str = "gpt-oss:20b",
        max_passes: int = 5,
    ) -> None:
        if not isinstance(profile, dict):
            raise TypeError(
                "FormEngine.profile must be dict"
            )

        self.profile = profile
        self.runner = DynamicFormRunner(
            profile=self.profile,
            knowledge_path=knowledge_path,
            ollama_model=ollama_model,
            max_passes=max_passes,
        )

    def process(
        self,
        page,
        scanner_hints: ScannerHints | None = None,
        resolver_hints: ResolverHints | None = None,
    ) -> EngineResult:
        if resolver_hints:
            self.runner.set_resolver_hints(resolver_hints)

        result = self.runner.run(
            page,
        )

        phone_group = group_phone_fields(
            result.snapshot.fields
        )

        return EngineResult(
            result=result,
            phone_group=phone_group,
        )
