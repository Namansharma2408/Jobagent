from __future__ import annotations

from dataclasses import dataclass

from .executor import FormExecutor
from apps.knowledge.store import KnowledgeStore
from .models import (
    FieldKind,
    FormField,
    FormSnapshot,
    Resolution,
    ResolutionSource,
)
from apps.knowledge.resolution.ollama import OllamaQuestionResolver
from .resolver import FormResolver
from .scanner import FormScanner
from .validator import FormValidator
from .verifier import FormVerifier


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
        - May use Ollama fallback.
        - Block completion if unresolved.

    Optional fields:
        - Are filled when a trusted profile/knowledge answer exists.
        - Never use Ollama to invent an answer.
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
        ollama_model: str = "gpt-oss:20b",
        max_passes: int = 5,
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

        self.ollama = OllamaQuestionResolver(
            model=ollama_model
        )

        self.max_passes = max(
            1,
            max_passes,
        )

    # ================================================================
    # Ollama fallback
    # ================================================================

    def _ollama_fallback(
        self,
        field: FormField,
    ) -> Resolution:

        try:

            resolution = self.ollama.resolve(
                field,
                self.profile,
            )

            # --------------------------------------------------------
            # Current implementation already returns Resolution.
            # Keep tuple compatibility for older implementations.
            # --------------------------------------------------------

            if isinstance(
                resolution,
                Resolution,
            ):
                return resolution

            if isinstance(
                resolution,
                tuple,
            ):

                answer = (
                    resolution[0]
                    if len(resolution) > 0
                    else None
                )

                confidence = float(
                    resolution[1]
                    if (
                        len(resolution) > 1
                        and resolution[1] is not None
                    )
                    else 0.0
                )

                reason = (
                    str(
                        resolution[2]
                    )
                    if len(resolution) > 2
                    else "Ollama fallback"
                )

                return Resolution(
                    answer=(
                        str(answer).strip()
                        if answer is not None
                        else None
                    ),
                    source=ResolutionSource.OLLAMA,
                    confidence=confidence,
                    reason=reason,
                )

        except Exception as exc:

            print(
                "[form] Ollama fallback failed: "
                f"{type(exc).__name__}: {exc}"
            )

        return Resolution(
            answer=None,
            source=ResolutionSource.NONE,
            confidence=0.0,
            reason=(
                "Ollama could not provide "
                "a safe answer."
            ),
        )

    # ================================================================
    # Required-field resolver
    # ================================================================

    def _resolve(
        self,
        field: FormField,
    ) -> Resolution:

        deterministic = self.resolver.resolve(
            field
        )

        # ------------------------------------------------------------
        # No trusted answer.
        #
        # Required fields are allowed to use Ollama.
        # ------------------------------------------------------------

        if deterministic.answer is None:

            return self._ollama_fallback(
                field
            )

        # ------------------------------------------------------------
        # Validate deterministic answer.
        #
        # If invalid for THIS field, try Ollama.
        # ------------------------------------------------------------

        valid, reason = (
            self.validator.validate(
                field,
                deterministic.answer,
            )
        )

        if valid:
            return deterministic

        print(
            f"[form] deterministic answer rejected "
            f"for {field.question!r}: {reason}"
        )

        fallback = self._ollama_fallback(
            field
        )

        if fallback.answer is None:

            return Resolution(
                answer=None,
                source=ResolutionSource.NONE,
                confidence=0.0,
                reason=(
                    "Deterministic answer invalid: "
                    f"{reason}; "
                    "Ollama fallback unavailable."
                ),
            )

        valid, fallback_reason = (
            self.validator.validate(
                field,
                fallback.answer,
            )
        )

        if not valid:

            return Resolution(
                answer=None,
                source=ResolutionSource.NONE,
                confidence=0.0,
                reason=(
                    "Both deterministic and Ollama "
                    "answers failed validation: "
                    f"{fallback_reason}"
                ),
            )

        return fallback

    # ================================================================
    # Optional fields
    # ================================================================

    def _optional_fill_candidates(
        self,
        fields: list[FormField],
    ) -> list[FormField]:
        """
        Return optional fields that are currently empty and can safely
        be filled using trusted profile/knowledge data.

        IMPORTANT:

        Optional fields do NOT use Ollama.

        This prevents the system from inventing answers for arbitrary
        optional questions such as:

            "What is your favorite programming language?"

        when the user has never provided an answer.

        Examples that can still be filled:

            LinkedIn profile
            GitHub profile
            City
            Country
            Website
            Portfolio
            Preferred language

        provided a trusted answer exists.
        """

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

            # Required fields are handled separately.
            if field.required:
                continue

            # Do not attempt unknown or unsupported controls.
            if field.kind not in fillable_kinds:
                continue

            # IMPORTANT:
            # FormValidator.satisfied() intentionally treats optional
            # fields as satisfied because optional fields must never block
            # completion. That makes it unsuitable for deciding whether
            # an optional field is EMPTY and should receive trusted data.
            #
            # Inspect the actual live field state instead.
            if field.kind in {
                FieldKind.RADIO,
                FieldKind.CHECKBOX,
            }:
                if field.checked:
                    continue

            elif field.kind == FieldKind.FILE:
                if field.value.strip():
                    continue

            else:
                if field.value.strip():
                    continue

            candidates.append(
                field
            )

        return candidates

    def _resolve_optional(
        self,
        field: FormField,
    ) -> Resolution:
        """
        Resolve an optional field using trusted sources only.

        No Ollama fallback is used here.
        """

        resolution = self.resolver.resolve(
            field
        )

        if resolution.answer is None:

            return Resolution(
                answer=None,
                source=ResolutionSource.NONE,
                confidence=0.0,
                reason=(
                    "optional field has no "
                    "trusted answer"
                ),
            )

        valid, reason = (
            self.validator.validate(
                field,
                resolution.answer,
            )
        )

        if not valid:

            print(
                "[form] optional deterministic "
                f"answer rejected for "
                f"{field.question!r}: {reason}"
            )

            return Resolution(
                answer=None,
                source=ResolutionSource.NONE,
                confidence=0.0,
                reason=(
                    "optional trusted answer "
                    f"failed validation: {reason}"
                ),
            )

        return resolution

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
                    "options": [
                        option.label
                        for option in field.options
                    ],
                },
            )

        except Exception as exc:

            print(
                "[knowledge] record_unknown failed: "
                f"{type(exc).__name__}: {exc}"
            )

    # ================================================================
    # Main runner
    # ================================================================

    def run(
        self,
        page,
    ) -> FormRunResult:

        total_filled = 0

        previous_signature = ""

        seen_signatures: set[str] = set()

        final = self.scanner.scan(
            page
        )

        for pass_no in range(
            1,
            self.max_passes + 1,
        ):

            # --------------------------------------------------------
            # ALWAYS scan the live DOM at the beginning of a pass.
            # --------------------------------------------------------

            current = self.scanner.scan(
                page
            )

            final = current

            print(
                f"[form] pass {pass_no}/"
                f"{self.max_passes}: "
                f"{len(current.fields)} field(s)"
            )

            # --------------------------------------------------------
            # Nothing detected.
            # --------------------------------------------------------

            if not current.fields:

                return FormRunResult(
                    current,
                    total_filled,
                    [],
                    pass_no,
                    "no fields detected",
                )

            # --------------------------------------------------------
            # REQUIRED FIELDS
            # --------------------------------------------------------

            unresolved = (
                self.validator.unresolved(
                    current.fields
                )
            )

            # --------------------------------------------------------
            # OPTIONAL FIELDS
            #
            # These are not blockers.
            # They are merely opportunities to fill trusted data.
            # --------------------------------------------------------

            optional_candidates = (
                self._optional_fill_candidates(
                    current.fields
                )
            )

            # --------------------------------------------------------
            # If nothing remains to do, we're complete.
            # --------------------------------------------------------

            if (
                not unresolved
                and not optional_candidates
            ):

                empty = [
                    field.question
                    for field in current.fields
                    if (
                        not field.value.strip()
                        and field.kind
                        not in {
                            FieldKind.RADIO,
                            FieldKind.CHECKBOX,
                        }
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

            # --------------------------------------------------------
            # State signature.
            # --------------------------------------------------------

            state_signature = (
                current.signature
            )

            if (
                state_signature
                in seen_signatures
            ):

                return FormRunResult(
                    current,
                    total_filled,
                    unresolved,
                    pass_no,
                    "repeated form state detected",
                )

            seen_signatures.add(
                state_signature
            )

            successful_fills = 0

            attempted_fills = 0

            # ========================================================
            # RESOLVE + EXECUTE
            # ========================================================

            fields_to_process = (
                unresolved
                + optional_candidates
            )

            for field in fields_to_process:

                # ----------------------------------------------------
                # Required fields:
                #
                # trusted resolver -> Ollama fallback
                # ----------------------------------------------------

                if field.required:

                    resolution = self._resolve(
                        field
                    )

                # ----------------------------------------------------
                # Optional fields:
                #
                # trusted resolver ONLY.
                #
                # Never invent an optional answer.
                # ----------------------------------------------------

                else:

                    resolution = (
                        self._resolve_optional(
                            field
                        )
                    )

                # ----------------------------------------------------
                # No answer.
                # ----------------------------------------------------

                if resolution.answer is None:

                    print(
                        f"[form] unresolved "
                        f"{field.question!r}: "
                        f"{resolution.reason}"
                    )

                    # Only record unresolved required fields as
                    # blockers/unknown questions.
                    #
                    # Optional unknown questions should not pollute
                    # the unresolved knowledge state.
                    if field.required:

                        self._record_unknown(
                            field,
                            resolution.reason,
                        )

                    continue

                # ----------------------------------------------------
                # Final validation immediately before execution.
                # ----------------------------------------------------

                valid, reason = (
                    self.validator.validate(
                        field,
                        resolution.answer,
                    )
                )

                if not valid:

                    print(
                        f"[form] rejected "
                        f"{field.question!r}: "
                        f"{reason}"
                    )

                    if field.required:

                        self._record_unknown(
                            field,
                            reason,
                        )

                    continue

                attempted_fills += 1

                # ----------------------------------------------------
                # Execute against LIVE DOM.
                # ----------------------------------------------------

                ok, reason = (
                    self.executor.fill(
                        page,
                        field,
                        resolution.answer,
                    )
                )

                print(
                    f"[form] fill "
                    f"{field.question!r}: "
                    f"ok={ok} "
                    f"reason={reason} "
                    f"source="
                    f"{resolution.source.value}"
                )

                if not ok:
                    continue

                # ----------------------------------------------------
                # Immediately verify against LIVE DOM.
                # ----------------------------------------------------

                verified = (
                    self.verifier.verify(
                        page,
                        field,
                        resolution.answer,
                    )
                )

                print(
                    f"[form] verify "
                    f"{field.question!r}: "
                    f"{verified}"
                )

                if not verified:
                    continue

                successful_fills += 1

                # ----------------------------------------------------
                # Store successful Ollama answers.
                #
                # This only applies to required fields because optional
                # fields intentionally never use Ollama.
                # ----------------------------------------------------

                if (
                    resolution.source
                    == ResolutionSource.OLLAMA
                ):

                    try:

                        self.knowledge.save(
                            field.question,
                            resolution.answer,
                            source=(
                                ResolutionSource.OLLAMA.value
                            ),
                            confidence=(
                                resolution.confidence
                            ),
                            metadata={
                                "kind": field.kind.value,
                                "options": [
                                    option.label
                                    for option
                                    in field.options
                                ],
                            },
                        )

                    except Exception as exc:

                        print(
                            "[knowledge] save failed: "
                            f"{type(exc).__name__}: {exc}"
                        )

            # --------------------------------------------------------
            # Give browser events a moment to settle.
            # --------------------------------------------------------

            page.wait_for_timeout(
                200
            )

            # ========================================================
            # FRESH LIVE DOM
            # ========================================================

            fresh = self.scanner.scan(
                page
            )

            final = fresh

            remaining = (
                self.validator.unresolved(
                    fresh.fields
                )
            )

            print(
                f"[form] after pass {pass_no}: "
                f"successful_fills="
                f"{successful_fills} "
                f"attempted="
                f"{attempted_fills} "
                f"remaining="
                f"{len(remaining)}"
            )

            # --------------------------------------------------------
            # REQUIRED fields are now complete.
            #
            # Optional fields are best-effort. However, if trusted
            # optional fields are still empty, give the runner another
            # pass so they can be filled. Unknown optional fields still
            # never block completion.
            # --------------------------------------------------------

            fresh_optional_candidates = (
                self._optional_fill_candidates(
                    fresh.fields
                )
            )

            if not remaining and not fresh_optional_candidates:

                total_filled += (
                    successful_fills
                )

                return FormRunResult(
                    fresh,
                    total_filled,
                    [],
                    pass_no,
                    "form complete",
                )

            total_filled += (
                successful_fills
            )

            # --------------------------------------------------------
            # Successful fill but signature did not change.
            #
            # This indicates disagreement between:
            #
            # executor -> verifier -> scanner
            #
            # Do not blindly loop.
            # --------------------------------------------------------

            if (
                successful_fills > 0
                and fresh.signature
                == state_signature
            ):

                return FormRunResult(
                    fresh,
                    total_filled,
                    remaining,
                    pass_no,
                    (
                        "fill reported success "
                        "but live form state "
                        "did not change"
                    ),
                )

            # --------------------------------------------------------
            # No successful fill and no state change.
            #
            # Required fields are genuinely blocked.
            # --------------------------------------------------------

            if (
                successful_fills == 0
                and fresh.signature
                == state_signature
            ):

                # If required fields are complete, unresolved optional
                # fields are not blockers. Only report stabilization as
                # unresolved when an actual required field remains.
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
                    (
                        "form stabilized with "
                        "unresolved fields"
                    ),
                )

            previous_signature = (
                fresh.signature
            )

        # ============================================================
        # MAX PASSES
        # ============================================================

        final = self.scanner.scan(
            page
        )

        return FormRunResult(
            final,
            total_filled,
            self.validator.unresolved(
                final.fields
            ),
            self.max_passes,
            "maximum form passes reached",
        )