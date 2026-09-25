from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)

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
from apps.applications.easy_apply import find_review_button
import os
import re
import time
import hashlib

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

def _unresolved_signature(
    self,
    fields: list[FormField],
) -> str:
    """Signature of unresolved live field state.

    Unlike the structural scanner signature, this includes current values
    and checked state so normal input filling counts as progress.
    """
    unresolved, _ = self.validator.unresolved(fields)

    parts: list[str] = []

    for field in unresolved:
        parts.append(
            "|".join(
                [
                    field.field_id,
                    field.kind.value,
                    field.canonical,
                    str(field.required),
                    str(field.checked),
                    str(field.visible),
                    str(field.enabled),
                    field.value or "",
                ]
            )
        )

    return hashlib.sha256(
        "||".join(parts).encode("utf-8")
    ).hexdigest()
    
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
        resolver_hints: Any = None,
    ) -> None:

        if not isinstance(profile, dict):
            raise TypeError("DynamicFormRunner.profile must be dict")

        self.profile = profile
        self.knowledge = KnowledgeStore(knowledge_path)
        self.scanner = FormScanner()
        self.resolver = FormResolver(profile=self.profile, knowledge=self.knowledge)
        self.validator = FormValidator()
        self.executor = FormExecutor()
        self.verifier = FormVerifier()
        # New Phase 9 components
        self.classifier = get_classifier()
        self.country_resolver = create_country_resolver(profile)
        self.llm_resolver = StructuredLLMResolver(model=ollama_model)
        self.context_builder = ContextPackBuilder(self.knowledge, profile, timing_ctx=None)

        self.max_passes = max(1, max_passes)

        # LLM response cache for this application run
        # Key: normalized question + field kind + options signature
        self._llm_cache: dict[str, Resolution] = {}

        # Track scan reasons for observability
        self._scan_reasons: list[str] = []

        # Track related resolutions for context building
        self._related_resolutions: dict[str, str] = {}

        # Adaptive scanner hints from form pattern matching
        self._scanner_hints: Any = None

        # Adaptive resolver hints from form pattern matching
        self._resolver_hints = resolver_hints

    # ================================================================
    # LLM Cache Helpers
    # ================================================================

    def set_scanner_hints(self, hints: Any) -> None:
        """Set adaptive scanner hints from form pattern matching."""
        self._scanner_hints = hints

    def set_resolver_hints(self, hints: Any) -> None:
        """Set adaptive resolver hints from form pattern matching."""
        self._resolver_hints = hints

    def _record_scan_reason(self, reason: str) -> None:
        """Record the reason for a scan for performance analysis."""
        self._scan_reasons.append(reason)
        if _should_log_performance():
            print(f"[form][scan] reason={reason}")

    def _llm_cache_key(self, field: FormField) -> str:
        """Generate a stable cache key for LLM responses."""
        question_norm = re.sub(r"\s+", " ", (field.question or "").strip().lower())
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
            print(
                f"[classifier] {field.question!r} -> {classification.category.value} "
                f"(confidence={classification.confidence:.2f}, deterministic={classification.is_deterministic_candidate})"
            )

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
                        print(
                            f"[country_resolver] resolved {field.question!r} -> {country_result.answer!r} "
                            f"(confidence={country_result.confidence:.2f}, reason={country_result.reason})"
                        )
                    return Resolution(
                        answer=country_result.answer,
                        source=ResolutionSource.PROFILE,
                        confidence=country_result.confidence,
                        reason=f"country_resolver: {country_result.reason}",
                    )
                else:
                    if _should_log_performance():
                        print(
                            f"[country_resolver] answer rejected for {field.question!r}: {reason}"
                        )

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
                    print(
                        f"[ollama_v2] resolved {field.question!r} -> {ollama_decision.answer!r} "
                        f"(confidence={ollama_decision.confidence:.2f}, reason={ollama_decision.reason}, "
                        f"total_ms={ollama_decision.total_ms})"
                    )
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
            if (field.metadata or {}).get("verified_filled"):
                continue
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

    # ================================================================
    # Main run method — event/state-driven form engine
    # ================================================================
    def _mark_verified_fields(
        self,
        fields: list[FormField],
        verified_field_ids: set[str],
    ) -> None:
        """Carry live verification across scans without retaining raw values."""
        for field in fields:
            field_key = field.field_id or field.canonical or field.question
            if (
                field_key in verified_field_ids
                and bool((field.metadata or {}).get("value_present"))
            ):
                field.metadata["verified_filled"] = True

    def run(
        self,
        page,
        timing_ctx: TimingContext | None = None,
        scanner_hints: Any = None,
    ) -> FormRunResult:

        ctx = timing_ctx or create_timing_context()

        self.llm_resolver.start_application()
        self._related_resolutions.clear()

        effective_hints = (
            scanner_hints
            or self._scanner_hints
        )

        # Track unique fields successfully filled
        # during this complete runner invocation.
        filled_field_ids: set[str] = set()

        try:
            with ctx.stage(
                "dynamic_form_runner.run"
            ) as main_stage:

                no_progress_passes = 0

                # ----------------------------------------------------
                # Phase 0: pre-apply detection
                # ----------------------------------------------------

                from apps.applications.easy_apply import (
                    detect_application_state,
                    find_review_button,
                    is_easy_apply_dialog_open,
                )

                initial_state = (
                    detect_application_state(page)
                )

                if initial_state == "submitted":
                    return FormRunResult(
                        FormSnapshot(
                            fields=[],
                            signature="",
                            timestamp=time.monotonic(),
                        ),
                        0,
                        [],
                        0,
                        "already submitted",
                    )

                if initial_state == "review":
                    self._record_scan_reason(
                        "start_on_review"
                    )

                # ----------------------------------------------------
                # Phase 1: initial scan
                # ----------------------------------------------------

                self._record_scan_reason(
                    "initial"
                )

                final = self.scanner.scan(
                    page,
                    timing_ctx=ctx,
                    hints=effective_hints,
                )
                self._mark_verified_fields(
                    final.fields,
                    filled_field_ids,
                )

                ctx.count(
                    "dynamic_runner.initial_scan"
                )

                if not final.fields:
                    # Easy Apply can confirm its dialog before React mounts
                    # the first form step. Give an open dialog a short,
                    # bounded render window before declaring it fieldless.
                    try:
                        dialog_open = is_easy_apply_dialog_open(page)
                    except Exception:
                        dialog_open = False
                    deadline = time.monotonic() + (3.0 if dialog_open else 0.0)
                    while not final.fields and time.monotonic() < deadline:
                        try:
                            page.wait_for_timeout(250)
                        except Exception:
                            break
                        final = self.scanner.scan(
                            page,
                            timing_ctx=ctx,
                            hints=effective_hints,
                        )
                        self._mark_verified_fields(
                            final.fields,
                            filled_field_ids,
                        )
                        ctx.count("dynamic_runner.readiness_scan", 1)

                if not final.fields:
                    return FormRunResult(
                        final,
                        0,
                        [],
                        0,
                        "no fields detected",
                    )

                # ----------------------------------------------------
                # Phase 2: main loop
                # ----------------------------------------------------

                for pass_no in range(
                    1,
                    self.max_passes + 1,
                ):

                    # ==================================================
                    # LIVE SCAN
                    # ==================================================

                    self._record_scan_reason(
                        f"pass_{pass_no}_start"
                    )

                    current = self.scanner.scan(
                        page,
                        timing_ctx=ctx,
                        hints=effective_hints,
                    )
                    self._mark_verified_fields(
                        current.fields,
                        filled_field_ids,
                    )

                    ctx.count(
                        "dynamic_runner.pass_scan",
                        1,
                    )

                    final = current

                    if not current.fields:
                        return FormRunResult(
                            current,
                            len(filled_field_ids),
                            [],
                            pass_no,
                            "no fields detected",
                        )

                    if _should_log_performance():
                        print(
                            f"[form] pass "
                            f"{pass_no}/{self.max_passes}: "
                            f"{len(current.fields)} field(s)"
                        )

                    # Phase 0 item 3: field lifecycle — DISCOVERED.
                    try:
                        from apps.observability.field_trace import format_prefix

                        _scan_pfx = format_prefix(form_pass=pass_no)
                    except Exception:
                        _scan_pfx = f"[pass={pass_no}]"
                    try:
                        from apps.observability.pii import truncate_for_log as _tr

                        for _f in current.fields:
                            logger.debug(
                                f"{_scan_pfx} FIELD_DISCOVERED "
                                f"field={str(_f.field_id)[:12]} "
                                f"question={_tr(_f.question, 80)!r} "
                                f"kind={_f.kind.value!r} required={_f.required} "
                                f"locator={_f.locator.value[:60] if _f.locator else None!r}"
                            )
                    except Exception:
                        pass

                    # ==================================================
                    # REVIEW DETECTION
                    # ==================================================

                    review_btn = find_review_button(page)

                    review_detected = (
                        review_btn is not None
                    )

                    if review_detected:
                        self._record_scan_reason(
                            "review_detected"
                        )

                    # ==================================================
                    # REQUIRED FIELDS
                    # ==================================================

                    unresolved, _ = (
                        self.validator.unresolved(
                            current.fields
                        )
                    )

                    # ==================================================
                    # OPTIONAL FIELDS
                    # ==================================================

                    optional_candidates = (
                        self._optional_fill_candidates(
                            current.fields
                        )
                    )

                    # Log only after all scan state has been initialized.
                    # Logging these values before calculating them raised
                    # UnboundLocalError on every populated form.
                    logger.info(
                        f"{_scan_pfx} SCAN fields={len(current.fields)} "
                        f"unresolved={len(unresolved)} "
                        f"optional_candidates={len(optional_candidates)} "
                        f"review_detected={review_detected}"
                    )

                    # ==================================================
                    # NOTHING TO DO
                    # ==================================================

                    if (
                        not unresolved
                        and not optional_candidates
                    ):
                        return FormRunResult(
                            current,
                            len(filled_field_ids),
                            [],
                            pass_no,
                            "form complete",
                        )

                    successful_fills = 0
                    attempted_fills = 0

                    fields_to_process = (
                        list(unresolved)
                        + list(optional_candidates)
                    )

                    # ==================================================
                    # RESOLVE + EXECUTE
                    # ==================================================

                    with ctx.stage(
                        "dynamic_runner.resolve_execute"
                    ) as stage:

                        stage.record_field(
                            "fields_to_process",
                            count=len(
                                fields_to_process
                            ),
                        )

                        for field in fields_to_process:

                            # ------------------------------------------------
                            # Avoid processing a field whose live identity
                            # was already successfully handled in this run.
                            # ------------------------------------------------

                            field_key = (
                                field.field_id
                                or field.canonical
                                or field.question
                            )

                            if (
                                field_key
                                and field_key
                                in filled_field_ids
                            ):
                                continue

                            # ------------------------------------------------
                            # Resolve
                            # ------------------------------------------------

                            if field.required:
                                resolution = self._resolve(
                                    field,
                                    ctx,
                                )
                            else:
                                resolution = (
                                    self._resolve_optional(
                                        field,
                                        ctx,
                                    )
                                )

                            # ------------------------------------------------
                            # No answer
                            # ------------------------------------------------

                            if resolution.answer is None:

                                if field.required:
                                    self._record_unknown(
                                        field,
                                        resolution.reason,
                                    )

                                # Phase 0 item 3: resolution outcome.
                                try:
                                    from apps.observability.field_trace import (
                                        format_prefix as _fp2,
                                    )
                                    from apps.observability.pii import (
                                        mask_value as _mv,
                                    )

                                    logger.info(
                                        f"{_fp2(form_pass=pass_no, field_id=getattr(field, 'field_id', ''))} "
                                        f"RESOLVER_NO_MATCH CODE=RESOLVER_NO_MATCH "
                                        f"question={field.question!r} kind={field.kind.value!r} "
                                        f"required={field.required} reason={resolution.reason!r}"
                                    )
                                except Exception:
                                    pass
                                continue

                            # ------------------------------------------------
                            # Validate
                            # ------------------------------------------------

                            valid, reason = (
                                self.validator.validate(
                                    field,
                                    resolution.answer,
                                )
                            )

                            if not valid:

                                if field.required:
                                    self._record_unknown(
                                        field,
                                        reason,
                                    )

                                try:
                                    from apps.observability.field_trace import (
                                        format_prefix as _fp3,
                                    )

                                    logger.warning(
                                        f"{_fp3(form_pass=pass_no, field_id=getattr(field, 'field_id', ''))} "
                                        f"VALIDATION_FAIL CODE=RESOLVER_INVALID_ANSWER "
                                        f"question={field.question!r} reason={reason!r}"
                                    )
                                except Exception:
                                    pass
                                continue

                            attempted_fills += 1

                            # ------------------------------------------------
                            # Execute
                            # ------------------------------------------------

                            ok, reason = (
                                self.executor.fill(
                                    page,
                                    field,
                                    resolution.answer,
                                    timing_ctx=ctx,
                                )
                            )

                            if not ok:

                                if _should_log_performance():
                                    print(
                                        f"[form] fill failed "
                                        f"{field.question!r}: "
                                        f"{reason}"
                                    )

                                try:
                                    from apps.observability.field_trace import (
                                        format_prefix as _fp4,
                                    )

                                    logger.error(
                                        f"{_fp4(form_pass=pass_no, field_id=getattr(field, 'field_id', ''))} "
                                        f"EXECUTOR_FAIL question={field.question!r} "
                                        f"reason={reason!r}"
                                    )
                                except Exception:
                                    pass
                                continue

                            # ------------------------------------------------
                            # Give DOM a moment to settle
                            # ------------------------------------------------

                            page.wait_for_timeout(
                                150
                            )

                            # ------------------------------------------------
                            # Verify against LIVE DOM
                            # ------------------------------------------------

                            verified = (
                                self.verifier.verify(
                                    page,
                                    field,
                                    resolution.answer,
                                    timing_ctx=ctx,
                                )
                            )

                            if not verified:

                                if _should_log_performance():
                                    print(
                                        f"[form] verify failed "
                                        f"{field.question!r}"
                                    )

                                try:
                                    from apps.observability.field_trace import (
                                        format_prefix as _fp5,
                                    )

                                    logger.error(
                                        f"{_fp5(form_pass=pass_no, field_id=getattr(field, 'field_id', ''))} "
                                        f"VERIFY_FAIL CODE=VERIFY_VALUE_MISMATCH "
                                        f"question={field.question!r} result=fail"
                                    )
                                except Exception:
                                    pass
                                continue

                            # ------------------------------------------------
                            # SUCCESS
                            # ------------------------------------------------

                            successful_fills += 1

                            if field_key:
                                filled_field_ids.add(
                                    field_key
                                )

                            self._related_resolutions[
                                field.question
                            ] = resolution.answer

                            # ------------------------------------------------
                            # Save Ollama answers
                            # ------------------------------------------------

                            if (
                                resolution.source
                                == ResolutionSource.OLLAMA
                            ):
                                try:
                                    self.knowledge.save(
                                        field.question,
                                        resolution.answer,
                                        source=(
                                            ResolutionSource
                                            .OLLAMA
                                            .value
                                        ),
                                        confidence=(
                                            resolution
                                            .confidence
                                        ),
                                        metadata={
                                            "kind": (
                                                field.kind.value
                                            ),
                                            "options": [
                                                opt.label
                                                for opt in field.options
                                            ],
                                        },
                                    )

                                except Exception as exc:
                                    print(
                                        "[knowledge] save failed: "
                                        f"{type(exc).__name__}: "
                                        f"{exc}"
                                    )

                    # ==================================================
                    # POST-FILL RESCAN
                    # ==================================================

                    self._record_scan_reason(
                        f"pass_{pass_no}_post_fill"
                    )

                    fresh = self.scanner.scan(
                        page,
                        timing_ctx=ctx,
                        hints=effective_hints,
                    )
                    self._mark_verified_fields(
                        fresh.fields,
                        filled_field_ids,
                    )

                    final = fresh

                    remaining, _ = (
                        self.validator.unresolved(
                            fresh.fields
                        )
                    )

                    fresh_optional_candidates = (
                        self._optional_fill_candidates(
                            fresh.fields
                        )
                    )

                    if _should_log_performance():
                        print(
                            f"[form] after pass {pass_no}: "
                            f"successful_fills="
                            f"{successful_fills} "
                            f"unique_filled="
                            f"{len(filled_field_ids)} "
                            f"attempted="
                            f"{attempted_fills} "
                            f"remaining="
                            f"{len(remaining)}"
                        )

                    # ==================================================
                    # COMPLETE
                    # ==================================================

                    if (
                        not remaining
                        and not fresh_optional_candidates
                    ):
                        return FormRunResult(
                            fresh,
                            len(filled_field_ids),
                            [],
                            pass_no,
                            "form complete",
                        )

                    # ==================================================
                    # PROGRESS TRACKING
                    # ==================================================

                    if successful_fills > 0:
                        no_progress_passes = 0
                    else:
                        no_progress_passes += 1

                    # ==================================================
                    # REVIEW DETECTED
                    # ==================================================

                    if review_detected:
                        return FormRunResult(
                            fresh,
                            len(filled_field_ids),
                            remaining,
                            pass_no,
                            "review detected",
                        )

                    # ==================================================
                    # STOP AFTER REAL NO-PROGRESS
                    # ==================================================

                    if no_progress_passes >= 2:

                        if remaining:
                            return FormRunResult(
                                fresh,
                                len(filled_field_ids),
                                remaining,
                                pass_no,
                                "form stabilized with unresolved fields",
                            )

                        return FormRunResult(
                            fresh,
                            len(filled_field_ids),
                            [],
                            pass_no,
                            "form complete",
                        )

                # ====================================================
                # MAX PASSES
                # ====================================================

                self._record_scan_reason(
                    "max_passes_final"
                )

                final = self.scanner.scan(
                    page,
                    timing_ctx=ctx,
                    hints=effective_hints,
                )

                main_stage.record_field(
                    "total_passes",
                    self.max_passes,
                )

                main_stage.record_field(
                    "scan_reasons",
                    self._scan_reasons,
                )

                # Phase 2 (H8): unresolved() returns (list, breakdown).
                # Passing the tuple directly made FormRunResult.unresolved
                # hold (list, dict), so downstream `for field in ...`
                # iterated the wrong objects.
                _max_unresolved, _ = self.validator.unresolved(
                    final.fields
                )

                return FormRunResult(
                    final,
                    len(filled_field_ids),
                    _max_unresolved,
                    self.max_passes,
                    "maximum form passes reached",
                )

        except Exception as exc:

            logger.exception("Unexpected exception in DynamicFormRunner.run")

            if _should_log_performance():
                print(
                    f"[form] Exception in run: "
                    f"{type(exc).__name__}: {exc}"
                )

            empty_snapshot = FormSnapshot(
                fields=[],
                signature="",
                timestamp=time.monotonic(),
            )

            return FormRunResult(
                empty_snapshot,
                len(filled_field_ids),
                [],
                0,
                f"form engine error: "
                f"{type(exc).__name__}",
            )
        
        
def _signature(fields) -> str:
    """Structural form signature.

    Covers identity/kind/required/visibility/enabled/checked state and
    option shape — but NOT field values, so ordinary typing does not
    read as a structural DOM mutation (no fill -> rescan feedback loop).
    """
    import hashlib

    parts: list[str] = []

    for field in fields:
        options = ",".join(
            f"{option.value}:{option.label}:{int(bool(option.selected))}"
            for option in field.options[:30]
        )

        parts.append(
            "|".join(
                [
                    field.field_id,
                    field.kind.value,
                    field.canonical,
                    str(field.required),
                    str(field.checked),
                    str(field.visible),
                    str(field.enabled),
                    str(len(field.options)),
                    options,
                ]
            )
        )

    return hashlib.sha256(
        "||".join(parts).encode("utf-8")
    ).hexdigest()