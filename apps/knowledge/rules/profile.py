from __future__ import annotations

from typing import Any

from apps.knowledge.facts.store import FactType
from apps.knowledge.rules.engine import BaseRule, RuleEngine


class ProfileDirectRule(BaseRule):
    """Rules for direct profile fact lookups."""

    @property
    def rule_ids(self) -> list[str]:
        return [
            "EMAIL", "PHONE", "FIRST_NAME", "LAST_NAME", "FULL_NAME",
            "LINKEDIN", "GITHUB", "PORTFOLIO", "RESUME_PATH",
        ]

    @property
    def name(self) -> str:
        return "Direct Profile Lookup"

    @property
    def description(self) -> str:
        return "Direct lookup of profile facts"

    @property
    def version(self) -> int:
        return 1

    @property
    def confidence(self) -> float:
        return 1.0

    def input_fact_keys(self) -> list[str]:
        return [
            "contact.email",
            "contact.phone",
            "personal.first_name",
            "personal.last_name",
            "personal.full_name",
            "contact.linkedin",
            "contact.github",
            "contact.portfolio",
            "contact.resume_path",
        ]

    def parameters(self) -> list[str]:
        return ["fact_key"]

    def output_type(self) -> FactType:
        return FactType.STRING

    def evaluate(
        self,
        fact_values: dict[str, Any],
        parameters: dict[str, Any],
        engine: RuleEngine,
    ) -> Any:
        fact_key = parameters.get("fact_key")
        if not fact_key:
            raise ValueError("Missing required parameter: fact_key")

        value = fact_values.get(fact_key)
        if value is None:
            raise ValueError(f"Missing fact value for: {fact_key}")

        return value


def get_direct_profile_fact(fact_key: str, fact_store, entity_registry, clock) -> Any:
    """Convenience function for direct profile fact lookup."""
    engine = RuleEngine(fact_store, entity_registry, clock)
    result = engine.evaluate(fact_key, {"fact_key": fact_key})
    if result.success:
        return result.value
    raise ValueError(result.error or f"Failed to get fact: {fact_key}")