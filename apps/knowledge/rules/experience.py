from __future__ import annotations

from datetime import date, datetime
from typing import Any

from apps.knowledge.facts.store import FactType
from apps.knowledge.rules.engine import BaseRule, RuleEngine


class ExperienceRule(BaseRule):
    """Rules for calculating experience duration from start dates or direct years."""

    @property
    def rule_ids(self) -> list[str]:
        return [
            "EXPERIENCE_YEARS",
            "EXPERIENCE_MONTHS",
            "EXPERIENCE_DAYS",
            "HAS_EXPERIENCE_AT_LEAST",
        ]

    @property
    def name(self) -> str:
        return "Experience Calculation"

    @property
    def description(self) -> str:
        return "Calculate years/months/days of experience from start date or direct years"

    @property
    def version(self) -> int:
        return 1

    @property
    def confidence(self) -> float:
        return 1.0

    def input_fact_keys(self) -> list[str]:
        # skills.*.started_at and skills.*.ended_at are optional
        # skill_experience_years provides fallback
        return ["skills.experience_years", "experience.total_years"]

    def parameters(self) -> list[str]:
        return ["skill", "rule_type"]

    def output_type(self) -> FactType:
        return FactType.INTEGER

    def evaluate(
        self,
        fact_values: dict[str, Any],
        parameters: dict[str, Any],
        engine: RuleEngine,
    ) -> Any:
        rule_type = parameters.get("rule_type", "EXPERIENCE_YEARS")
        skill = parameters.get("skill")

        # If no skill specified, try total experience
        if not skill:
            total_exp = fact_values.get("experience.total_years")
            if total_exp is not None:
                try:
                    years = int(float(str(total_exp)))
                    if rule_type == "EXPERIENCE_YEARS":
                        return years
                    elif rule_type == "EXPERIENCE_MONTHS":
                        return years * 12
                    elif rule_type == "EXPERIENCE_DAYS":
                        return years * 365
                    elif rule_type == "HAS_EXPERIENCE_AT_LEAST":
                        required_years = parameters.get("years", 0)
                        return years >= required_years
                    else:
                        raise ValueError(f"Unknown rule type: {rule_type}")
                except (ValueError, TypeError):
                    pass
            raise ValueError("Missing required parameter: skill")

        skill_key = skill.lower().replace(" ", "_").replace(".", "_")

        # First try: look for explicit started_at date
        started_key = f"skills.{skill_key}.started_at"
        ended_key = f"skills.{skill_key}.ended_at"

        started_at_fact = engine.fact_store.get(started_key)
        started_at = started_at_fact.get_typed_value() if started_at_fact else None
        ended_at_fact = engine.fact_store.get(ended_key)
        ended_at = ended_at_fact.get_typed_value() if ended_at_fact else None

        # Second try: look in skill_experience_years list/dict
        if not started_at:
            exp_years = fact_values.get("skills.experience_years")
            if exp_years:
                years = self._extract_skill_years(exp_years, skill)
                if years is not None:
                    if rule_type == "EXPERIENCE_YEARS":
                        return years
                    elif rule_type == "EXPERIENCE_MONTHS":
                        return years * 12
                    elif rule_type == "EXPERIENCE_DAYS":
                        return years * 365
                    elif rule_type == "HAS_EXPERIENCE_AT_LEAST":
                        required_years = parameters.get("years", 0)
                        return years >= required_years
                    else:
                        raise ValueError(f"Unknown rule type: {rule_type}")

        # Third try: use started_at date calculation
        if started_at:
            try:
                start_date = self._parse_date(started_at)
            except ValueError:
                raise ValueError(f"Invalid start date format: {started_at}")

            if ended_at and ended_at != "present" and ended_at != "current":
                try:
                    end_date = self._parse_date(ended_at)
                except ValueError:
                    raise ValueError(f"Invalid end date format: {ended_at}")
            else:
                end_date = engine.get_current_date()

            if start_date > end_date:
                raise ValueError(f"Start date {start_date} is after end date {end_date}")

            if rule_type == "EXPERIENCE_YEARS":
                return self._calculate_years(start_date, end_date)
            elif rule_type == "EXPERIENCE_MONTHS":
                return self._calculate_months(start_date, end_date)
            elif rule_type == "EXPERIENCE_DAYS":
                return (end_date - start_date).days
            elif rule_type == "HAS_EXPERIENCE_AT_LEAST":
                required_years = parameters.get("years", 0)
                years = self._calculate_years(start_date, end_date)
                return years >= required_years
            else:
                raise ValueError(f"Unknown rule type: {rule_type}")

        raise ValueError(f"No experience data found for skill: {skill}")

    def _extract_skill_years(self, exp_data: Any, skill: str) -> int | None:
        """Extract years for a skill from various data formats."""
        skill_lower = skill.lower()

        # Handle list format from FactType.LIST
        if isinstance(exp_data, list):
            for item in exp_data:
                if isinstance(item, str) and ":" in item:
                    k, v = item.split(":", 1)
                    if k.strip().lower() == skill_lower:
                        try:
                            return int(float(v.strip()))
                        except (ValueError, TypeError):
                            continue
                elif isinstance(item, str) and item.strip().lower() == skill_lower:
                    continue

        if isinstance(exp_data, dict):
            for k, v in exp_data.items():
                if k.lower() == skill_lower:
                    try:
                        return int(float(str(v)))
                    except (ValueError, TypeError):
                        continue
        elif isinstance(exp_data, str):
            # Format: "Python: 2, C++: 3, JavaScript: 2"
            for part in exp_data.split(","):
                part = part.strip()
                if ":" in part:
                    k, v = part.split(":", 1)
                    if k.strip().lower() == skill_lower:
                        try:
                            return int(float(v.strip()))
                        except (ValueError, TypeError):
                            continue
                elif part.lower() == skill_lower:
                    continue

        return None

    def _parse_date(self, date_str: str) -> date:
        """Parse date string in various formats."""
        date_str = date_str.strip()

        for fmt in ("%Y-%m-%d", "%Y-%m", "%Y", "%B %Y", "%b %Y", "%m/%Y", "%m/%d/%Y"):
            try:
                parsed = date.fromisoformat(date_str) if fmt == "%Y-%m-%d" else date.fromisoformat("01-" + date_str) if fmt in ("%Y-%m", "%m/%Y") else date(int(date_str), 1, 1) if fmt == "%Y" else None
                if parsed:
                    return parsed
            except ValueError:
                continue

        try:
            return datetime.strptime(date_str, "%B %Y").date()
        except ValueError:
            pass
        try:
            return datetime.strptime(date_str, "%b %Y").date()
        except ValueError:
            pass

        raise ValueError(f"Cannot parse date: {date_str}")

    def _calculate_years(self, start: date, end: date) -> int:
        years = end.year - start.year
        if (end.month, end.day) < (start.month, start.day):
            years -= 1
        return max(0, years)

    def _calculate_months(self, start: date, end: date) -> int:
        months = (end.year - start.year) * 12 + (end.month - start.month)
        if end.day < start.day:
            months -= 1
        return max(0, months)


def experience_years(skill: str, fact_store, entity_registry, clock) -> int:
    """Convenience function for experience years."""
    from apps.knowledge.rules.engine import RuleEngine
    engine = RuleEngine(fact_store, entity_registry, clock)
    result = engine.evaluate("EXPERIENCE_YEARS", {"skill": skill, "rule_type": "EXPERIENCE_YEARS"})
    if result.success:
        return result.value
    raise ValueError(result.error or "Failed to calculate experience")


def experience_months(skill: str, fact_store, entity_registry, clock) -> int:
    engine = RuleEngine(fact_store, entity_registry, clock)
    result = engine.evaluate("EXPERIENCE_MONTHS", {"skill": skill, "rule_type": "EXPERIENCE_MONTHS"})
    if result.success:
        return result.value
    raise ValueError(result.error or "Failed to calculate experience")


def experience_days(skill: str, fact_store, entity_registry, clock) -> int:
    engine = RuleEngine(fact_store, entity_registry, clock)
    result = engine.evaluate("EXPERIENCE_DAYS", {"skill": skill, "rule_type": "EXPERIENCE_DAYS"})
    if result.success:
        return result.value
    raise ValueError(result.error or "Failed to calculate experience")