from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from apps.knowledge.facts.store import FactStore, FactType
from apps.knowledge.facts.entities import EntityRegistry
from apps.knowledge.rules.engine import RuleEngine, RuleResult


@dataclass
class DerivedAnswer:
    success: bool
    value: Any = None
    concept: str = ""
    entity: str = ""
    rule_id: str = ""
    rule_version: int = 1
    dependencies: list[str] = field(default_factory=list)
    confidence: float = 1.0
    error: str | None = None
    explanation: str = ""


class DerivedAnswerEngine:
    """
    Central engine for computing derived answers from canonical facts.
    
    Maps: concept + entity + parameters -> rule -> answer
    """

    def __init__(
        self,
        fact_store: FactStore,
        entity_registry: EntityRegistry,
        rule_engine: RuleEngine,
    ) -> None:
        self.fact_store = fact_store
        self.entity_registry = entity_registry
        self.rule_engine = rule_engine
        self._concept_rules: dict[str, list[str]] = {}
        self._register_concept_mappings()

    def _register_concept_mappings(self) -> None:
        self._concept_rules = {
            "EXPERIENCE_YEARS": ["EXPERIENCE_YEARS"],
            "EXPERIENCE_MONTHS": ["EXPERIENCE_MONTHS"],
            "EXPERIENCE_DAYS": ["EXPERIENCE_DAYS"],
            "HAS_EXPERIENCE_AT_LEAST": ["HAS_EXPERIENCE_AT_LEAST"],
            "AGE": ["AGE"],
            "YEARS_SINCE": ["YEARS_SINCE"],
            "TENURE_YEARS": ["TENURE_YEARS"],
            "YEARS_SINCE_GRADUATION": ["YEARS_SINCE_GRADUATION"],
            "CURRENT_COUNTRY": ["CURRENT_COUNTRY"],
            "COUNTRY_CODE": ["COUNTRY_CODE"],
            "COUNTRY_FROM_CODE": ["COUNTRY_FROM_CODE"],
            "WORK_AUTHORIZATION": ["WORK_AUTHORIZATION"],
            "SPONSORSHIP_REQUIRED": ["SPONSORSHIP_REQUIRED"],
            "RELOCATION_WILLINGNESS": ["RELOCATION_WILLINGNESS"],
            "EMAIL": ["EMAIL"],
            "PHONE": ["PHONE"],
            "FIRST_NAME": ["FIRST_NAME"],
            "LAST_NAME": ["LAST_NAME"],
            "FULL_NAME": ["FULL_NAME"],
            "LINKEDIN": ["LINKEDIN"],
            "GITHUB": ["GITHUB"],
            "PORTFOLIO": ["PORTFOLIO"],
            "RESUME_PATH": ["RESUME_PATH"],
        }

    def derive(
        self,
        concept: str,
        entity: str = "",
        parameters: dict[str, Any] | None = None,
    ) -> DerivedAnswer:
        """
        Derive an answer for a concept/entity combination.
        
        Args:
            concept: The canonical concept (e.g., "EXPERIENCE_YEARS")
            entity: The entity (e.g., "python", "india")
            parameters: Additional parameters (e.g., {"years": 3})
        """
        params = parameters or {}
        params = dict(params)

        if entity:
            params["skill"] = entity
            params["country"] = entity

        rule_ids = self._concept_rules.get(concept, [])
        if not rule_ids:
            return DerivedAnswer(
                success=False,
                concept=concept,
                entity=entity,
                error=f"No rules registered for concept: {concept}",
            )

        last_error = None
        for rule_id in rule_ids:
            if entity and rule_id in ("EXPERIENCE_YEARS", "EXPERIENCE_MONTHS", "EXPERIENCE_DAYS", "HAS_EXPERIENCE_AT_LEAST"):
                params["rule_type"] = rule_id
                result = self.rule_engine.evaluate(rule_id, params)
            elif entity and rule_id in ("COUNTRY_CODE", "COUNTRY_FROM_CODE"):
                params["rule_type"] = rule_id
                params["country"] = entity
                result = self.rule_engine.evaluate(rule_id, params)
            elif rule_id in ("WORK_AUTHORIZATION",):
                params["rule_type"] = rule_id
                result = self.rule_engine.evaluate(rule_id, params)
            elif rule_id in ("EMAIL", "PHONE", "FIRST_NAME", "LAST_NAME", "FULL_NAME", "LINKEDIN", "GITHUB", "PORTFOLIO", "RESUME_PATH"):
                # Direct profile lookups - map concept to fact_key
                fact_key_map = {
                    "EMAIL": "contact.email",
                    "PHONE": "contact.phone",
                    "FIRST_NAME": "personal.first_name",
                    "LAST_NAME": "personal.last_name",
                    "FULL_NAME": "personal.full_name",
                    "LINKEDIN": "contact.linkedin",
                    "GITHUB": "contact.github",
                    "PORTFOLIO": "contact.portfolio",
                    "RESUME_PATH": "contact.resume_path",
                }
                params["fact_key"] = fact_key_map.get(rule_id)
                result = self.rule_engine.evaluate(rule_id, params)
            else:
                params["rule_type"] = rule_id
                result = self.rule_engine.evaluate(rule_id, params)

            if result.success:
                explanation = self._build_explanation(concept, entity, rule_id, result.dependencies)
                rule = self.rule_engine.get_rule(rule_id)
                rule_version = rule.version if rule else 1
                return DerivedAnswer(
                    success=True,
                    value=result.value,
                    concept=concept,
                    entity=entity,
                    rule_id=rule_id,
                    rule_version=rule_version,
                    dependencies=result.dependencies,
                    confidence=result.confidence,
                    explanation=explanation,
                )
            last_error = result.error

        return DerivedAnswer(
            success=False,
            concept=concept,
            entity=entity,
            error=last_error or "All rules failed",
        )

    def derive_experience_years(self, skill: str) -> DerivedAnswer:
        return self.derive("EXPERIENCE_YEARS", skill)

    def derive_experience_months(self, skill: str) -> DerivedAnswer:
        return self.derive("EXPERIENCE_MONTHS", skill)

    def derive_country_code(self, country: str) -> DerivedAnswer:
        return self.derive("COUNTRY_CODE", country)

    def derive_work_authorization(self, target_country: str) -> DerivedAnswer:
        return self.derive("WORK_AUTHORIZATION", target_country)

    def derive_sponsorship_required(self) -> DerivedAnswer:
        return self.derive("SPONSORSHIP_REQUIRED", "")

    def _build_explanation(
        self,
        concept: str,
        entity: str,
        rule_id: str,
        dependencies: list[str],
    ) -> str:
        parts = [f"concept={concept}"]
        if entity:
            parts.append(f"entity={entity}")
        parts.append(f"rule={rule_id}")
        parts.append(f"facts={', '.join(dependencies)}")
        return "; ".join(parts)


def create_derived_answer_engine(
    fact_store: FactStore,
    entity_registry: EntityRegistry,
    clock: Any = None,
) -> DerivedAnswerEngine:
    rule_engine = RuleEngine(fact_store, entity_registry, clock)
    return DerivedAnswerEngine(fact_store, entity_registry, rule_engine)