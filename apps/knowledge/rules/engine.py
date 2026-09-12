from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Callable

from apps.knowledge.facts.store import Fact, FactStore, FactType
from apps.knowledge.facts.entities import EntityRegistry, CanonicalEntity, EntityType


@dataclass
class RuleResult:
    success: bool
    value: Any = None
    error: str | None = None
    dependencies: list[str] = field(default_factory=list)
    rule_id: str = ""
    confidence: float = 1.0


@dataclass
class Rule:
    rule_id: str
    name: str
    input_fact_keys: list[str]
    parameters: list[str]
    output_type: FactType
    evaluator: Callable[..., Any]
    description: str = ""
    version: int = 1
    confidence: float = 1.0


class RuleEngine:
    """
    Deterministic rule engine for deriving answers from canonical facts.
    
    Rules are pure functions that take fact values and parameters, return computed answers.
    """

    def __init__(
        self,
        fact_store: FactStore,
        entity_registry: EntityRegistry,
        clock: Callable[[], date] | None = None,
    ) -> None:
        self.fact_store = fact_store
        self.entity_registry = entity_registry
        self._clock = clock or (lambda: date.today())
        self._rules: dict[str, Rule] = {}
        self._register_builtin_rules()

    def _register_builtin_rules(self) -> None:
        from .experience import ExperienceRule
        from .date import DateRule
        from .country import CountryRule
        from .authorization import AuthorizationRule
        from .profile import ProfileDirectRule

        self.register(ExperienceRule())
        self.register(DateRule())
        self.register(CountryRule())
        self.register(AuthorizationRule())
        self.register(ProfileDirectRule())

    def register(self, rule: "BaseRule") -> None:
        for rule_id in rule.rule_ids:
            self._rules[rule_id] = Rule(
                rule_id=rule_id,
                name=rule.name,
                input_fact_keys=rule.input_fact_keys(),
                parameters=rule.parameters(),
                output_type=rule.output_type(),
                evaluator=rule.evaluate,
                description=rule.description,
                version=rule.version,
                confidence=rule.confidence,
            )

    def get_rule(self, rule_id: str) -> Rule | None:
        return self._rules.get(rule_id)

    def list_rules(self) -> list[Rule]:
        return list(self._rules.values())

    def _match_fact_keys(self, pattern: str) -> list[str]:
        """Match fact keys against a pattern (supports * wildcards)."""
        if "*" not in pattern:
            fact = self.fact_store.get(pattern)
            return [pattern] if fact else []
        
        # Convert wildcard pattern to regex
        regex_pattern = "^" + pattern.replace(".", r"\.").replace("*", ".*") + "$"
        import re
        regex = re.compile(regex_pattern)
        
        matched = []
        for key in self.fact_store.all_facts().keys():
            if regex.match(key):
                matched.append(key)
        return matched

    def evaluate(self, rule_id: str, parameters: dict[str, Any] | None = None) -> RuleResult:
        rule = self._rules.get(rule_id)
        if not rule:
            return RuleResult(success=False, error=f"Rule not found: {rule_id}", rule_id=rule_id)

        params = parameters or {}

        fact_values = {}
        dependencies = []
        required_missing = []

        for fact_key in rule.input_fact_keys:
            matched_keys = self._match_fact_keys(fact_key)
            if not matched_keys:
                required_missing.append(fact_key)
                continue
            for key in matched_keys:
                fact = self.fact_store.get(key)
                if fact:
                    fact_values[key] = fact.get_typed_value()
                    dependencies.append(key)

        if required_missing:
            return RuleResult(
                success=False,
                error=f"Missing required facts: {', '.join(required_missing)}",
                rule_id=rule_id,
                dependencies=dependencies,
            )

        try:
            result = rule.evaluator(fact_values, params, self)
            return RuleResult(
                success=True,
                value=result,
                dependencies=dependencies,
                rule_id=rule_id,
                confidence=rule.confidence,
            )
        except Exception as exc:
            return RuleResult(
                success=False,
                error=f"Rule evaluation failed: {type(exc).__name__}: {exc}",
                rule_id=rule_id,
                dependencies=dependencies,
            )

    def evaluate_with_fallback(
        self,
        rule_id: str,
        parameters: dict[str, Any] | None = None,
        fallback_facts: dict[str, Any] | None = None,
    ) -> RuleResult:
        """Evaluate rule with optional fallback fact values."""
        rule = self._rules.get(rule_id)
        if not rule:
            return RuleResult(success=False, error=f"Rule not found: {rule_id}", rule_id=rule_id)

        params = parameters or {}
        fact_values = {}
        dependencies = []

        for fact_key in rule.input_fact_keys:
            fact = self.fact_store.get(fact_key)
            if fact is None:
                if fallback_facts and fact_key in fallback_facts:
                    fact_values[fact_key] = fallback_facts[fact_key]
                    dependencies.append(f"{fact_key}(fallback)")
                else:
                    return RuleResult(
                        success=False,
                        error=f"Missing required fact: {fact_key}",
                        rule_id=rule_id,
                        dependencies=dependencies,
                    )
            else:
                fact_values[fact_key] = fact.get_typed_value()
                dependencies.append(fact_key)

        try:
            result = rule.evaluator(fact_values, params, self)
            return RuleResult(
                success=True,
                value=result,
                dependencies=dependencies,
                rule_id=rule_id,
                confidence=rule.confidence,
            )
        except Exception as exc:
            return RuleResult(
                success=False,
                error=f"Rule evaluation failed: {type(exc).__name__}: {exc}",
                rule_id=rule_id,
                dependencies=dependencies,
            )

    def get_current_date(self) -> date:
        return self._clock()


class BaseRule(ABC):
    @property
    @abstractmethod
    def rule_ids(self) -> list[str]:
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        pass

    @property
    @abstractmethod
    def version(self) -> int:
        pass

    @property
    @abstractmethod
    def confidence(self) -> float:
        pass

    @abstractmethod
    def input_fact_keys(self) -> list[str]:
        pass

    @abstractmethod
    def parameters(self) -> list[str]:
        pass

    @abstractmethod
    def output_type(self) -> FactType:
        pass

    @abstractmethod
    def evaluate(
        self,
        fact_values: dict[str, Any],
        parameters: dict[str, Any],
        engine: RuleEngine,
    ) -> Any:
        pass


class RuleRegistry:
    """Central registry for rule discovery."""

    def __init__(self) -> None:
        self._rules: dict[str, BaseRule] = {}

    def register(self, rule: BaseRule) -> None:
        for rule_id in rule.rule_ids:
            self._rules[rule_id] = rule

    def get(self, rule_id: str) -> BaseRule | None:
        return self._rules.get(rule_id)

    def get_by_intent(self, intent: str) -> list[BaseRule]:
        return [r for r in self._rules.values() if intent.lower() in r.name.lower()]

    def all_rules(self) -> list[BaseRule]:
        return list(set(self._rules.values()))


_global_registry: RuleRegistry | None = None


def get_rule_registry() -> RuleRegistry:
    global _global_registry
    if _global_registry is None:
        _global_registry = RuleRegistry()
    return _global_registry