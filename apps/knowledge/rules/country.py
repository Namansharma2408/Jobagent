from __future__ import annotations

from typing import Any

from apps.knowledge.facts.store import FactType
from apps.knowledge.rules.engine import BaseRule, RuleEngine


COUNTRY_CODE_MAP = {
    "india": "+91",
    "united states": "+1",
    "usa": "+1",
    "uk": "+44",
    "united kingdom": "+44",
    "canada": "+1",
    "australia": "+61",
    "germany": "+49",
    "france": "+33",
    "japan": "+81",
    "china": "+86",
    "singapore": "+65",
    "netherlands": "+31",
    "sweden": "+46",
    "norway": "+47",
    "denmark": "+45",
    "finland": "+358",
    "switzerland": "+41",
    "austria": "+43",
    "belgium": "+32",
    "ireland": "+353",
    "new zealand": "+64",
    "south africa": "+27",
    "united arab emirates": "+971",
    "uae": "+971",
}


class CountryRule(BaseRule):
    """Rules for country and country code resolution."""

    @property
    def rule_ids(self) -> list[str]:
        return ["CURRENT_COUNTRY", "COUNTRY_CODE", "COUNTRY_FROM_CODE"]

    @property
    def name(self) -> str:
        return "Country/Code Resolution"

    @property
    def description(self) -> str:
        return "Resolve country codes from country and vice versa"

    @property
    def version(self) -> int:
        return 1

    @property
    def confidence(self) -> float:
        return 1.0

    def input_fact_keys(self) -> list[str]:
        return [
            "location.current_country",
            "location.nationality",
            "location.citizenship",
            "contact.phone_country_code",
        ]

    def parameters(self) -> list[str]:
        return ["rule_type", "country"]

    def output_type(self) -> FactType:
        return FactType.STRING

    def evaluate(
        self,
        fact_values: dict[str, Any],
        parameters: dict[str, Any],
        engine: RuleEngine,
    ) -> Any:
        rule_type = parameters.get("rule_type", "COUNTRY_CODE")

        if rule_type == "CURRENT_COUNTRY":
            for key in ["location.current_country", "location.nationality", "location.citizenship"]:
                if fact_values.get(key):
                    return str(fact_values[key]).strip()
            raise ValueError("No country fact available")

        elif rule_type == "COUNTRY_CODE":
            country = parameters.get("country")
            if not country:
                for key in ["location.current_country", "location.nationality", "location.citizenship"]:
                    if fact_values.get(key):
                        country = str(fact_values[key]).strip()
                        break
            if not country:
                raise ValueError("No country available for code lookup")
            return self._get_country_code(country)

        elif rule_type == "COUNTRY_FROM_CODE":
            code = parameters.get("code") or fact_values.get("contact.phone_country_code")
            if not code:
                raise ValueError("No country code available")
            return self._get_country_from_code(str(code).strip())

        else:
            raise ValueError(f"Unknown rule type: {rule_type}")

    def _get_country_code(self, country: str) -> str:
        normalized = country.lower().strip()
        return COUNTRY_CODE_MAP.get(normalized, "")

    def _get_country_from_code(self, code: str) -> str:
        for country, ccode in COUNTRY_CODE_MAP.items():
            if ccode == code:
                return country.title()
        return ""


def country_code_from_country(country: str) -> str:
    """Get country code from country name."""
    normalized = country.lower().strip()
    return COUNTRY_CODE_MAP.get(normalized, "")


def country_from_code(code: str) -> str:
    """Get country name from country code."""
    for country, ccode in COUNTRY_CODE_MAP.items():
        if ccode == code:
            return country.title()
    return ""