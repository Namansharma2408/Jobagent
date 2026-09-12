from __future__ import annotations

from typing import Any

from apps.knowledge.facts.store import FactType
from apps.knowledge.rules.engine import BaseRule, RuleEngine


class AuthorizationRule(BaseRule):
    """Rules for work authorization and sponsorship."""

    @property
    def rule_ids(self) -> list[str]:
        return ["WORK_AUTHORIZATION", "SPONSORSHIP_REQUIRED", "RELOCATION_WILLINGNESS"]

    @property
    def name(self) -> str:
        return "Authorization & Sponsorship"

    @property
    def description(self) -> str:
        return "Determine work authorization, sponsorship needs, relocation willingness"

    @property
    def version(self) -> int:
        return 1

    @property
    def confidence(self) -> float:
        return 1.0

    def input_fact_keys(self) -> list[str]:
        return [
            "authorization.work_authorized",
            "authorization.sponsorship_required",
            "preferences.willing_to_relocate",
            "preferences.remote_work",
            "preferences.onsite_work",
            "preferences.hybrid_work",
        ]

    def parameters(self) -> list[str]:
        return ["rule_type", "target_country"]

    def output_type(self) -> FactType:
        return FactType.BOOLEAN

    def evaluate(
        self,
        fact_values: dict[str, Any],
        parameters: dict[str, Any],
        engine: RuleEngine,
    ) -> Any:
        rule_type = parameters.get("rule_type", "WORK_AUTHORIZATION")

        if rule_type == "WORK_AUTHORIZATION":
            target_country = parameters.get("target_country")
            if not target_country:
                target_country = fact_values.get("location.current_country", "India")

            work_auth = fact_values.get("authorization.work_authorized")
            if work_auth is not None:
                return bool(work_auth)

            legal_auth = fact_values.get("legal.work_authorized_in_india")
            if legal_auth is not None and target_country.lower() == "india":
                return bool(legal_auth)

            return None  # UNKNOWN - cannot infer from residence alone

        elif rule_type == "SPONSORSHIP_REQUIRED":
            sponsor = fact_values.get("authorization.sponsorship_required")
            if sponsor is not None:
                return bool(sponsor)

            prefs = fact_values.get("application_preferences.requires_sponsorship")
            if prefs is not None:
                return bool(prefs)

            return None  # UNKNOWN

        elif rule_type == "RELOCATION_WILLINGNESS":
            willing = fact_values.get("preferences.willing_to_relocate")
            if willing is not None:
                return bool(willing)
            return None

        else:
            raise ValueError(f"Unknown rule type: {rule_type}")


def work_authorization(target_country: str, fact_store, entity_registry, clock) -> bool | None:
    engine = RuleEngine(fact_store, entity_registry, clock)
    result = engine.evaluate("WORK_AUTHORIZATION", {"rule_type": "WORK_AUTHORIZATION", "target_country": target_country})
    if result.success:
        return result.value
    return None


def sponsorship_required(fact_store, entity_registry, clock) -> bool | None:
    engine = RuleEngine(fact_store, entity_registry, clock)
    result = engine.evaluate("SPONSORSHIP_REQUIRED", {"rule_type": "SPONSORSHIP_REQUIRED"})
    if result.success:
        return result.value
    return None