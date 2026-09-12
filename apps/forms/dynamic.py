from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .executor import FormExecutor
from apps.knowledge.store import KnowledgeStore
from .models import (
    FieldKind,
    FormField,
    FormSnapshot,
    Resolution,
    ResolutionSource,
)
from apps.knowledge.resolution.ollama_v2 import StructuredLLMResolver, OllamaDecision
from .resolver import FormResolver
from .scanner import FormScanner
from .validator import FormValidator
from .verifier import FormVerifier
from apps.applications.timing import TimingContext, create_timing_context
from .classifier import get_classifier, QuestionCategory
from .country_resolver import create_country_resolver, CountryCodeResult
from .context_pack import ContextPackBuilder
from apps.applications.intelligence.adaptive_hints import ResolverHints

import os
import re
import time


def _should_log_performance() -> bool:
    """Check if performance logging is enabled."""
    return os.getenv("PERFORMANCE_DEBUG", "0") not in {"0", "false", "no", "off", ""}


@dataclass
class FormRunResult:
    snapshot: FormSnapshot
    filled: int
    unresolved: list[FormField]
    passes: int
    stopped_reason: str


class DynamicFormRunner:
    """
    Stable scan -> resolve -> validate -> execute -> rescan loop.

    Required fields:
        - Must be resolved.
        - May use LLM fallback (with structured pipeline).
        - Block completion if unresolved.

    Optional fields:
        - Are filled when a trusted profile/knowledge answer exists.
        - Never use LLM to invent an answer.
        - Never block completion.
        - Empty optional fields are simply skipped.

    Important invariants:
    - Never count an attempted fill as a successful fill.
    - Never rerun a field already satisfied in the live DOM.
    - After every pass, inspect the LIVE DOM again.
    - Stop as soon as all required fields are satisfied and no
      fillable trusted optional fields remain.
    - Stop on a genuinely unchanged unresolved state.
    - Never use a stale snapshot as the final source of truth.
    """

    def __init__(
        self,
        profile: dict,
        knowledge_path: str = "config/knowledge.json",
        ollama_model: str = "qwen3.5:2b",
        max_passes: int = 5,
        resolver_hints: ResolverHints | None = None,
    ) -> None:

        if not isinstance(
            profile,
            dict,
        ):
            raise TypeError(
                "DynamicFormRunner.profile must be dict"
            )

        self.profile = profile

        self.knowledge = KnowledgeStore(
            knowledge_path
        )

        self.scanner = FormScanner()

        self.resolver = FormResolver(
            profile=self.profile,
            knowledge=self.knowledge,
        )

        self.validator = FormValidator()

        self.executor = FormExecutor()

        self.verifier = FormVerifier()

        # New Phase 9 components
        self.classifier = get_classifier()
        self.country_resolver = create_country_resolver(profile)
        self.llm_resolver = StructuredLLMResolver(model=ollama_model)
        self.context_builder = ContextPackBuilder(self.knowledge, profile, timing_ctx=None)

        self.max_passes = max(
            1,
            max_passes,
        )

        # LLM response cache for this application run
        # Key: normalized question + field kind + options signature
        self._llm_cache: dict[str, Resolution] = {}
        
        # Track scan reasons for observability
        self._scan_reasons: list[str] = []
        
        # Track related resolutions for context building
        self._related_resolutions: dict[str, str] = {}
        
        # Adaptive scanner hints from form pattern matching
        self._scanner_hints: ScannerHints | None = None
        
        # Adaptive resolver hints from form pattern matching
        self._resolver_hints = resolver_hints

    def set_scanner_hints(self, hints: ScannerHints) -> None:
        """Set adaptive scanner hints from form pattern matching."""
        self._scanner_hints = hints

    def set_resolver_hints(self, hints: ResolverHints) -> None:
        """Set adaptive resolver hints from form pattern matching."""
        self._resolver_hints = hints

    def _record_scan_reason(self, reason: str) -> None:
        """Record the reason for a scan for performance analysis."""
        self._scan_reasons.append(reason)
        if _should_log_performance():
            print(f"[form][scan] reason={reason}")

    # ================================================================
    # LLM Cache Helpers
    # ================================================================

    def _llm_cache_key(self, field: FormField) -> str:
        """Generate a stable cache key for LLM responses."""
        question_norm = re.sub(
            r"\s+", " ",
            (field.question or "").strip().lower()
        )
        kind = field.kind.value if field.kind else "unknown"
        options_sig = ""
        if field.options:
            option_labels = tuple(
                sorted(opt.label.strip().lower() for opt in field.options)
            )
            options_sig = "|".join(option_labels)
        return f"{question_norm}|{kind}|{options_sig}"

    def _get_cached_llm(self, field: FormField) -> Resolution | None:
        """Retrieve cached LLM response if available."""
        key = self._llm_cache_key(field)
        return self._llm_cache.get(key)

    def _set_cached_llm(self, field: FormField, resolution: Resolution) -> None:
        """Store LLM response in cache."""
        key = self._llm_cache_key(field)
        self._llm_cache[key] = resolution

    # ================================================================
    # Phase 9: Enhanced Resolution Pipeline
    # ================================================================

    def _resolve_with_pipeline(
        self,
        field: FormField,
        timing_ctx: TimingContext | None = None,
        is_optional: bool = False,
    ) -> Resolution:
        """
        Enhanced resolution pipeline:
        
        LEVEL 0: Cache hit
        LEVEL 1: Country/country-code deterministic (NEW)
        LEVEL 2: Profile-direct deterministic (existing)
        LEVEL 3: Knowledge exact match (existing)
        LEVEL 4: Option-aware deterministic (NEW - for select/radio with known profile)
        LEVEL 5: LLM fallback with structured pipeline (NEW)
        LEVEL 6: Strict validation (NEW)
        """
        
        ctx = timing_ctx or create_timing_context()
        
        # Classify the question
        classification = self.classifier.classify(field, self.profile)
        
        if _should_log_performance():
            print(f"[classifier] {field.question!r} -> {classification.category.value} "
                  f"(confidence={classification.confidence:.2f}, deterministic={classification.is_deterministic_candidate})")
        
        # Check adaptive hints first (LEVEL 1.5)
        if self._resolver_hints and self._resolver_hints.confidence > 0.5:
            hint = self._resolver_hints.get_hint_for_field(field.question, field.canonical)
            if hint:
                if _should_log_performance():
                    print(f"[resolver] Using adaptive hint for {field.question!r}: {hint}")
                # Use hint to prioritize resolution strategies
                # For now, just log it - future enhancement can use it to boost confidence
                try:
                    ctx.count("resolver.hint_used", 1)
                except Exception:
                    pass
        
        # Update context builder with current timing context
        self.context_builder.timing_ctx = ctx
        
        # LEVEL 0: Check LLM cache first (for required fields that previously used LLM)
        if field.required and not is_optional:
            cached = self._get_cached_llm(field)
            if cached is not None:
                if _should_log_performance():
                    print(f"[form] LLM cache hit for {field.question!r}")
                return cached
        
        # LEVEL 1: Country/country-code deterministic resolution
        if field.kind in (FieldKind.SELECT, FieldKind.COMBOBOX, FieldKind.RADIO):
            country_result = self.country_resolver.resolve(field)
            if country_result.answer is not None:
                valid, reason = self.validator.validate(field, country_result.answer)
                if valid:
                    if _should_log_performance():
                        print(f"[country_resolver] resolved {field.question!r} -> {country_result.answer!r} "
                              f"(confidence={country_result.confidence:.2f}, reason={country_result.reason})")
                    return Resolution(
                        answer=country_result.answer,
                        source=ResolutionSource.PROFILE,
                        confidence=country_result.confidence,
                        reason=f"country_resolver: {country_result.reason}",
                    )
                else:
                    if _should_log_performance():
                        print(f"[country_resolver] answer rejected for {field.question!r}: {reason}")
        
        # LEVEL 2-4: Use existing resolver (deterministic + knowledge)
        deterministic = self.resolver.resolve(field, ctx)
        
        if deterministic.answer is not None:
            valid, reason = self.validator.validate(field, deterministic.answer)
            if valid:
                return deterministic
            
            if _should_log_performance():
                print(f"[form] deterministic answer rejected for {field.question!r}: {reason}")
        
        # LEVEL 5: LLM fallback (only for required fields)
        if field.required and not is_optional:
            # Build job_data for context
            job_data = {}
            # Could extract from page if available
            
            ollama_decision = self.llm_resolver.resolve(
                field=field,
                profile=self.profile,
                knowledge=self.knowledge,
                job_data=job_data if job_data else None,
                related_resolutions=self._related_resolutions,
                timing_ctx=ctx,
            )
            
            if ollama_decision.answer is not None:
                result = Resolution(
                    answer=ollama_decision.answer,
                    source=ResolutionSource.OLLAMA,
                    confidence=ollama_decision.confidence,
                    reason=f"ollama: {ollama_decision.reason}",
                )
                
                # Cache successful LLM resolution
                self._set_cached_llm(field, result)
                
                if _should_log_performance():
                    print(f"[ollama_v2] resolved {field.question!r} -> {ollama_decision.answer!r} "
                          f"(confidence={ollama_decision.confidence:.2f}, reason={ollama_decision.reason}, "
                          f"total_ms={ollama_decision.total_ms})")
                return result
            
            if _should_log_performance():
                print(f"[ollama_v2] unresolved {field.question!r}: {ollama_decision.reason}")
            
            return Resolution(
                answer=None,
                source=ResolutionSource.NONE,
                confidence=0.0,
                reason=ollama_decision.reason,
            )
        
        # Optional fields: no LLM fallback
        return Resolution(
            answer=None,
            source=ResolutionSource.NONE,
            confidence=0.0,
            reason="optional field has no trusted answer",
        )

    # ================================================================
    # Required-field resolver (wraps new pipeline)
    # ================================================================

    def _resolve(
        self,
        field: FormField,
        timing_ctx: TimingContext | None = None,
    ) -> Resolution:
        return self._resolve_with_pipeline(field, timing_ctx, is_optional=False)

    # ================================================================
    # Optional fields
    # ================================================================

    def _optional_fill_candidates(
        self,
        fields: list[FormField],
    ) -> list[FormField]:
        candidates: list[FormField] = []

        fillable_kinds = {
            FieldKind.TEXT,
            FieldKind.TEXTAREA,
            FieldKind.EMAIL,
            FieldKind.PHONE,
            FieldKind.NUMBER,
            FieldKind.DATE,
            FieldKind.URL,
            FieldKind.SELECT,
            FieldKind.COMBOBOX,
            FieldKind.RADIO,
            FieldKind.CHECKBOX,
        }

        for field in fields:
            if field.required:
                continue
            if field.kind not in fillable_kinds:
                continue
            if field.kind in {FieldKind.RADIO, FieldKind.CHECKBOX}:
                if field.checked:
                    continue
            elif field.kind == FieldKind.FILE:
                if field.value.strip():
                    continue
            else:
                if field.value.strip():
                    continue
            candidates.append(field)

        return candidates

    def _resolve_optional(
        self,
        field: FormField,
        timing_ctx: TimingContext | None = None,
    ) -> Resolution:
        return self._resolve_with_pipeline(field, timing_ctx, is_optional=True)

    # ================================================================
    # Unknown question recording
    # ================================================================

    def _record_unknown(
        self,
        field: FormField,
        reason: str,
    ) -> None:
        try:
            self.knowledge.record_unknown(
                field.question,
                metadata={
                    "kind": field.kind.value,
                    "reason": reason,
                    "options": [option.label for option in field.options],
                },
            )
        except Exception as exc:
            print(f"[knowledge] record_unknown failed: {type(exc).__name__}: {exc}")

    def run(
        self,
        page,
        timing_ctx: TimingContext | None = None,
        scanner_hints: ScannerHints | None = None,
    ) -> FormRunResult:

        ctx = timing_ctx or create_timing_context()
        
        # Start LLM budget tracking for this application
        self.llm_resolver.start_application()
        
        # Reset related resolutions for new form
        self._related_resolutions.clear()
        
        # Use provided hints or stored hints
        effective_hints = scanner_hints or self._scanner_hints
        
        try:
            with ctx.stage("dynamic_form_runner.run") as main_stage:
                total_filled = 0

                previous_signature = ""

                seen_signatures: set[str] = set()

                # Initial scan - record reason
                self._record_scan_reason("initial")
                final = self.scanner.scan(
                    page,
                    timing_ctx=ctx,
                    hints=effective_hints,
                )

                ctx.count("dynamic_runner.initial_scan")

                for pass_no in range(
                    1,
                    self.max_passes + 1,
                ):

                    # ALWAYS scan the live DOM at the beginning of a pass.
                    if pass_no == 1:
                        current = final
                        self._record_scan_reason("pass_1_reuse_initial")
                    else:
                        self._record_scan_reason(f"pass_{pass_no}_start")
                        current = self.scanner.scan(
                            page,
                            timing_ctx=ctx,
                            hints=effective_hints,
                        )

                    final = current

                    ctx.count("dynamic_runner.pass_scan", 1)

                    print(
                        f"[form] pass {pass_no}/"
                        f"{self.max_passes}: "
                        f"{len(current.fields)} field(s)"
                    )

                    if not current.fields:
                        return FormRunResult(
                            current,
                            total_filled,
                            [],
                            pass_no,
                            "no fields detected",
                        )

                    # REQUIRED FIELDS
                    unresolved = (
                        self.validator.unresolved(
                            current.fields
                        )
                    )

                    # OPTIONAL FIELDS
                    optional_candidates = (
                        self._optional_fill_candidates(
                            current.fields
                        )
                    )

                    # If nothing remains to do, we're complete.
                    if not unresolved and not optional_candidates:
                        empty = [
                            field.question
                            for field in current.fields
                            if (
                                not field.value.strip()
                                and field.kind
                                not in {FieldKind.RADIO, FieldKind.CHECKBOX}
                            )
                        ]
                        if empty:
                            print(
                                "[form][warning] "
                                "No fillable fields remain, "
                                f"but empty fields exist: {empty}"
                            )
                        return FormRunResult(
                            current,
                            total_filled,
                            [],
                            pass_no,
                            "form complete",
                        )

                # State signature.
                state_signature = current.signature

                if state_signature in seen_signatures:
                    return FormRunResult(
                        current,
                        total_filled,
                        unresolved,
                        pass_no,
                        "repeated form state detected",
                    )

                seen_signatures.add(state_signature)

                successful_fills = 0
                attempted_fills = 0

                # RESOLVE + EXECUTE
                fields_to_process = (
                    unresolved
                    + optional_candidates
                )

                with ctx.stage("dynamic_runner.resolve_execute") as stage:
                    stage.record_field("fields_to_process", count=len(fields_to_process))
                    
                    for field in fields_to_process:
                        if field.required:
                            resolution = self._resolve(field, ctx)
                        else:
                            resolution = self._resolve_optional(field, ctx)

                        if resolution.answer is None:
                            print(
                                f"[form] unresolved {field.question!r}: {resolution.reason}"
                            )
                            if field.required:
                                self._record_unknown(field, resolution.reason)
                            continue

                        valid, reason = self.validator.validate(field, resolution.answer)
                        if not valid:
                            print(f"[form] rejected {field.question!r}: {reason}")
                            if field.required:
                                self._record_unknown(field, reason)
                            continue

                        attempted_fills += 1

                        ok, reason = self.executor.fill(
                            page,
                            field,
                            resolution.answer,
                            timing_ctx=ctx,
                        )

                        print(
                            f"[form] fill {field.question!r}: ok={ok} reason={reason} "
                            f"source={resolution.source.value}"
                        )

                        if not ok:
                            continue

                        verified = self.verifier.verify(
                            page,
                            field,
                            resolution.answer,
                            timing_ctx=ctx,
                        )

                        print(f"[form] verify {field.question!r}: {verified}")

                        if not verified:
                            continue

                        successful_fills += 1

                        # Track successful resolution for related-field context
                        self._related_resolutions[field.question] = resolution.answer

                        # Store successful Ollama answers to knowledge
                        if resolution.source == ResolutionSource.OLLAMA:
                            try:
                                self.knowledge.save(
                                    field.question,
                                    resolution.answer,
                                    source=ResolutionSource.OLLAMA.value,
                                    confidence=resolution.confidence,
                                    metadata={
                                        "kind": field.kind.value,
                                        "options": [opt.label for opt in field.options],
                                    },
                                )
                            except Exception as exc:
                                print(f"[knowledge] save failed: {type(exc).__name__}: {exc}")

                # Give browser events a moment to settle.
                page.wait_for_timeout(200)

                # FRESH LIVE DOM
                self._record_scan_reason(f"pass_{pass_no}_post_fill")
                fresh = self.scanner.scan(page, timing_ctx=ctx, hints=effective_hints)

                final = fresh

                remaining = self.validator.unresolved(fresh.fields)

                print(
                    f"[form] after pass {pass_no}: "
                    f"successful_fills={successful_fills} "
                    f"attempted={attempted_fills} "
                    f"remaining={len(remaining)}"
                )

                fresh_optional_candidates = self._optional_fill_candidates(fresh.fields)

                if not remaining and not fresh_optional_candidates:
                    total_filled += successful_fills
                    return FormRunResult(
                        fresh,
                        total_filled,
                        [],
                        pass_no,
                        "form complete",
                    )

                total_filled += successful_fills

                # Successful fill but signature did not change.
                if successful_fills > 0 and fresh.signature == state_signature:
                    return FormRunResult(
                        fresh,
                        total_filled,
                        remaining,
                        pass_no,
                        "fill reported success but live form state did not change",
                    )

                # No successful fill and no state change.
                if successful_fills == 0 and fresh.signature == state_signature:
                    if not remaining:
                        return FormRunResult(
                            fresh,
                            total_filled,
                            [],
                            pass_no,
                            "form complete",
                        )
                    return FormRunResult(
                        fresh,
                        total_filled,
                        remaining,
                        pass_no,
                        "form stabilized with unresolved fields",
                    )

                previous_signature = fresh.signature

            # MAX PASSES
            self._record_scan_reason("max_passes_final")
            final = self.scanner.scan(page, timing_ctx=ctx, hints=effective_hints)

            main_stage.record_field("total_passes", self.max_passes)
            main_stage.record_field("scan_reasons", self._scan_reasons)

            return FormRunResult(
                final,
                total_filled,
                self.validator.unresolved(final.fields),
                self.max_passes,
                "maximum form passes reached",
            )

        except Exception as exc:
            # Handle browser failures and other exceptions gracefully
            if _should_log_performance():
                print(f"[form] Exception in run: {type(exc).__name__}: {exc}")
            
            # Create an empty snapshot for the result
            empty_snapshot = FormSnapshot(fields=[], signature="", timestamp=time.monotonic())
            
            return FormRunResult(
                empty_snapshot,
                0,
                [],
                0,
                f"form engine error: {type(exc).__name__}: {exc}",
            )