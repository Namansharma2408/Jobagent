from __future__ import annotations

from datetime import date, datetime
from typing import Any

from apps.knowledge.facts.store import FactType
from apps.knowledge.rules.engine import BaseRule, RuleEngine


class DateRule(BaseRule):
    """Rules for date-based calculations."""

    @property
    def rule_ids(self) -> list[str]:
        return ["AGE", "YEARS_SINCE", "TENURE_YEARS", "YEARS_SINCE_GRADUATION"]

    @property
    def name(self) -> str:
        return "Date Calculations"

    @property
    def description(self) -> str:
        return "Calculate age, tenure, years since date"

    @property
    def version(self) -> int:
        return 1

    @property
    def confidence(self) -> float:
        return 1.0

    def input_fact_keys(self) -> list[str]:
        return [
            "personal.date_of_birth",
            "experience.current_role_start",
            "education.graduation_year",
            "education.degree_start",
        ]

    def parameters(self) -> list[str]:
        return ["fact_key", "rule_type"]

    def output_type(self) -> FactType:
        return FactType.INTEGER

    def evaluate(
        self,
        fact_values: dict[str, Any],
        parameters: dict[str, Any],
        engine: RuleEngine,
    ) -> Any:
        rule_type = parameters.get("rule_type", "AGE")
        fact_key = parameters.get("fact_key")

        if not fact_key:
            raise ValueError("Missing required parameter: fact_key")

        value = fact_values.get(fact_key)
        if not value:
            raise ValueError(f"Missing fact value for: {fact_key}")

        try:
            start_date = self._parse_date(value)
        except ValueError:
            raise ValueError(f"Invalid date format: {value}")

        current_date = engine.get_current_date()

        if rule_type == "AGE":
            return self._calculate_years(start_date, current_date)
        elif rule_type == "YEARS_SINCE":
            return self._calculate_years(start_date, current_date)
        elif rule_type == "TENURE_YEARS":
            return self._calculate_years(start_date, current_date)
        elif rule_type == "YEARS_SINCE_GRADUATION":
            if isinstance(value, str) and value.isdigit() and len(value) == 4:
                grad_year = int(value)
                return current_date.year - grad_year
            return self._calculate_years(start_date, current_date)
        else:
            raise ValueError(f"Unknown rule type: {rule_type}")

    def _parse_date(self, date_str: str) -> date:
        date_str = date_str.strip()

        for fmt in ("%Y-%m-%d", "%Y-%m", "%Y", "%B %Y", "%b %Y", "%m/%Y", "%m/%d/%Y", "%d %B %Y", "%d %b %Y"):
            try:
                if fmt in ("%Y-%m", "%m/%Y"):
                    return datetime.strptime("01-" + date_str.replace("/", "-"), "%d-%m-%Y").date()
                elif fmt == "%Y":
                    return date(int(date_str), 1, 1)
                else:
                    return datetime.strptime(date_str, fmt).date()
            except ValueError:
                continue

        raise ValueError(f"Cannot parse date: {date_str}")

    def _calculate_years(self, start: date, end: date) -> int:
        years = end.year - start.year
        if (end.month, end.day) < (start.month, start.day):
            years -= 1
        return max(0, years)


def age_years(date_of_birth: str, fact_store, entity_registry, clock) -> int:
    engine = RuleEngine(fact_store, entity_registry, clock)
    result = engine.evaluate("AGE", {"fact_key": "personal.date_of_birth", "rule_type": "AGE"})
    if result.success:
        return result.value
    raise ValueError(result.error or "Failed to calculate age")


def years_since(start_date: str, fact_store, entity_registry, clock) -> int:
    engine = RuleEngine(fact_store, entity_registry, clock)
    result = engine.evaluate("YEARS_SINCE", {"fact_key": start_date, "rule_type": "YEARS_SINCE"})
    if result.success:
        return result.value
    raise ValueError(result.error or "Failed to calculate years since")