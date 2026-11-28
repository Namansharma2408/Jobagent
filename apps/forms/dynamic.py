from __future__ import annotations

import logging
import re
import json
from dataclasses import dataclass, field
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
from apps.knowledge.resolution.ollama_v2 import StructuredLLMResolver
from .resolver import FormResolver
from .scanner import FormScanner
from .validator import FormValidator
from .verifier import FormVerifier
from apps.applications.easy_apply import find_review_button  # noqa: F401  (test seam)
from apps.applications.timing import TimingContext, create_timing_context
from .classifier import get_classifier
from .country_resolver import create_country_resolver
from .context_pack import ContextPackBuilder
import os
import time
import hashlib

def _should_log_performance() -> bool:
    """Check if performance logging is enabled."""
    return os.getenv("PERFORMANCE_DEBUG", "0") not in {"0", "false", "no", "off", ""}


# ------------------------------------------------------------------
# Unanswered-question collection
# ------------------------------------------------------------------
#
# Every question the agent cannot answer confidently is appended here so
# the user can answer them in one pass later. Deduplicated by question
# text (case/spacing insensitive) and capped at MAX_PENDING_RECORDS
# entries, keeping the file small and fast to append to. Rewriting the
# dedup index on every append would cost more than it saves at run
# speed, so it is rebuilt in memory on the first append of the process
# and maintained from there.

PENDING_QUESTIONS_PATH = os.getenv(
    "PENDING_QUESTIONS_FILE",
    "data/pending_questions.jsonl",
)

MAX_PENDING_RECORDS = 5000

_pending_seen: set[str] | None = None


def _pending_key(question: str) -> str:
    return " ".join(str(question or "").lower().split())


def _load_pending_seen() -> set[str]:
    global _pending_seen
    if _pending_seen is not None:
        return _pending_seen

    keys: set[str] = set()

    try:
        if os.path.isfile(PENDING_QUESTIONS_PATH):
            with open(
                PENDING_QUESTIONS_PATH,
                "r",
                encoding="utf-8",
            ) as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = json.loads(line)
                    except (ValueError, TypeError):
                        continue
                    key = _pending_key(record.get("question", ""))
                    if key:
                        keys.add(key)
    except Exception as exc:
        print(
            "[pending] index load failed: "
            f"{type(exc).__name__}: {exc}"
        )

    _pending_seen = keys
    return keys


def _append_pending_question(
    question: str,
    kind: str,
    reason: str,
    options: list[str] | None = None,
) -> None:
    """Append one unanswered question to the pending-questions file."""

    import json

    question = str(question or "").strip()
    if not question:
        return

    seen = _load_pending_seen()
    key = _pending_key(question)

    if key in seen:
        return

    if len(seen) >= MAX_PENDING_RECORDS:
        return

    directory = os.path.dirname(PENDING_QUESTIONS_PATH)
    if directory:
        os.makedirs(directory, exist_ok=True)

    with open(
        PENDING_QUESTIONS_PATH,
        "a",
        encoding="utf-8",
    ) as handle:
        handle.write(
            json.dumps(
                {
                    "question": question,
                    "kind": kind,
                    "reason": reason,
                    "options": options or [],
                    "first_seen": time.strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                },
                ensure_ascii=False,
            )
            + "\n"
        )
        handle.flush()

    seen.add(key)


@dataclass
class FormRunResult:
    snapshot: FormSnapshot
    filled: int
    unresolved: list[FormField]
    passes: int
    stopped_reason: str
    filled_ids: set[str] = field(default_factory=set)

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
    
def _is_middle_name_question(field) -> bool:
    """True for any middle-name/initial question.

    The applicant profile has no middle name, so these questions must
    never be answered — not from cache, not from deterministic aliases
    ("middle name" contains the word "name"), and never from the LLM.
    """
    try:
        text = f"{getattr(field, 'question', '') or ''} {getattr(field, 'context', '') or ''}".lower()
    except Exception:
        return False
    return bool(re.search(r"\bmiddle\b", text))


def _is_identity_question(field) -> bool:
    """True for first/last/full/middle name identity questions.

    Identity answers are single-source-of-truth profile facts. A stale
    cross-run cache must never outrank live deterministic resolution
    for these fields (a poisoned cache once returned Test/Applicant).
    """
    try:
        text = f"{getattr(field, 'question', '') or ''} {getattr(field, 'context', '') or ''}".lower()
    except Exception:
        return False
    if re.search(r"\bmiddle\b", text):
        return True
    return bool(re.search(
        r"\bfirst\b.*\bname\b|\blast\b.*\bname\b|\bfull\b.*\bname\b"
        r"|\bgiven\b.*\bname\b|\bfamily\b.*\bname\b|\bsurname\b"
        r"|\bforename\b|\bfirstname\b|\blastname\b"
        r"|\byour\b.*\bname\b|^name$",
        text,
    ))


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
        verified_cache_path: Any = None,
        enable_llm: bool = False,
    ) -> None:

        if not isinstance(profile, dict):
            raise TypeError("DynamicFormRunner.profile must be dict")

        # Database-first: canonical DB values overlay the passed-in dict so
        # stale file edits cannot affect runtime behavior.
        try:
            from apps.profile.adapter import overlay_canonical as _overlay

            profile = _overlay(profile)
        except Exception:
            pass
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
        self.llm_resolver.enabled = bool(enable_llm)
        self.context_builder = ContextPackBuilder(self.knowledge, profile, timing_ctx=None)

        self.max_passes = max(1, max_passes)

        # LLM response cache for this application run
        # Key: normalized question + field kind + options signature
        self._llm_cache: dict[str, Resolution] = {}
        # Cross-run verified-answer cache (Phase 8). All cache access
        # is exception-guarded: telemetry/cache failures must never
        # break application-state persistence.
        try:
            from apps.knowledge.resolution.answer_cache import (
                AnswerCache as _AnswerCache)
            if verified_cache_path is not None:
                from pathlib import Path as _Path
                self._verified_cache = _AnswerCache(path=_Path(verified_cache_path))
            else:
                self._verified_cache = _AnswerCache()
        except Exception:
            self._verified_cache = None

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

    # -- verified-answer cache (Phase 8) --------------------------------
    @staticmethod
    def _cache_options_sig(field: FormField) -> tuple:
        try:
            return tuple(sorted(
                str(o.label or o.value or "").strip()
                for o in (field.options or []))[:30])
        except Exception:
            return ()

    def _get_verified_answer(self, field: FormField) -> Resolution | None:
        """Cross-run cache lookup. Returns a Resolution preserving the
        original answer source (traceable provenance), or None."""
        try:
            cache = self._verified_cache
            if cache is None:
                return None
            entry = cache.get(
                field.question or "",
                kind=getattr(field.kind, "value", ""),
                options=self._cache_options_sig(field),
            )
            if not entry or entry.get("answer") is None:
                return None
            try:
                source = ResolutionSource(str(entry.get("provider", "")))
            except Exception:
                source = ResolutionSource.KNOWLEDGE
            return Resolution(
                answer=str(entry["answer"]),
                source=source,
                confidence=float(entry.get("confidence", 0.9)),
                reason=f"verified_cache_hit:{entry.get('provider', '?')}",
            )
        except Exception:
            return None

    def _store_verified_answer(self, field: FormField,
                               resolution: Resolution) -> None:
        """Persist a live-verified answer for future runs. Sensitive
        questions and low-confidence answers are refused by the cache."""
        try:
            cache = self._verified_cache
            if cache is None or resolution.answer is None:
                return
            # Never persist a middle-name answer: the profile has no
            # middle name, so any stored value is either the full name
            # misfire or an LLM invention. Persisting it re-poisons
            # every future run for the exact question wording.
            if _is_middle_name_question(field):
                return
            # Never persist an identity answer that contradicts live
            # deterministic truth (e.g. a test-harness fake profile
            # writing Test/Applicant into the production cache).
            if _is_identity_question(field):
                try:
                    truth = self.resolver.deterministic(field)
                except Exception:
                    truth = None
                if truth is not None and str(truth).strip() != str(resolution.answer).strip():
                    logger.warning(
                        "refusing to cache identity answer %r for %r "
                        "(deterministic truth is %r)",
                        resolution.answer, field.question, truth,
                    )
                    return
            cache.put(
                question=field.question or "",
                canonical=getattr(field, "canonical", None),
                answer=resolution.answer,
                confidence=float(resolution.confidence or 0.0),
                provider=getattr(resolution.source, "value",
                                 str(resolution.source)),
                kind=getattr(field.kind, "value", ""),
                options=self._cache_options_sig(field),
            )
        except Exception:
            pass

    # ================================================================
    # Phase 9: Enhanced Resolution Pipeline
    # ================================================================

    # -- fact-backed intent layer ---------------------------------------
    def _fact_lookup(self, key: str) -> Any:
        """Canonical DB fact first, then the (DB-overlaid) profile dict."""
        if not key:
            return None
        if key.startswith("job."):
            # Per-job context set by the application agent (board, country).
            return (getattr(self, "job_context", None) or {}).get(key[4:]) or None
        try:
            from apps.profile.services import get_value as _get_value

            value = _get_value("default", key)
            if value is not None:
                return value
        except Exception:
            pass
        node: Any = self.profile
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                return None
            node = node[part]
        return node

    def _field_option_labels(self, field: FormField) -> list[str]:
        labels: list[str] = []
        for option in field.options or []:
            label = str(getattr(option, "label", "") or getattr(option, "value", "") or "").strip()
            if label and not re.match(r"^(select|choose|--|please select)", label, re.I):
                labels.append(label)
        return labels

    def _resolve_by_intent(self, field: FormField) -> Resolution | None:
        try:
            from .intents import resolve as _resolve_intent

            hit = _resolve_intent(
                field.question or "",
                kind=getattr(field.kind, "value", ""),
                options=self._field_option_labels(field),
                lookup=self._fact_lookup,
            )
        except Exception as exc:
            logger.debug("intent layer failed: %s", type(exc).__name__)
            return None
        if hit is None:
            return None
        valid, reason = self.validator.validate(field, hit.answer)
        if not valid:
            logger.info(
                "RESOLVER_INTENT_REJECTED CODE=RESOLVER_INTENT_REJECTED question=%r intent=%s reason=%s",
                field.question, hit.intent.name, reason,
            )
            return None
        logger.info(
            "RESOLVER_SELECTED CODE=RESOLVER_INTENT_MATCH question=%r intent=%s slot=%r fact=%s",
            field.question, hit.intent.name, hit.intent.slot, hit.fact_key,
        )
        return Resolution(
            answer=hit.answer,
            source=ResolutionSource.PROFILE,
            confidence=0.97,
            reason=f"intent:{hit.intent.name}:{hit.fact_key} ({hit.reason})",
        )

    def _intent_precedence(self, field: FormField) -> Resolution | None:
        """Answer format-sensitive intents first; veto unanswerable qualifiers."""
        if field.kind == FieldKind.FILE or _is_identity_question(field):
            return None
        try:
            from .intents import FORMAT_SENSITIVE_INTENTS, classify, human_only_reason

            kind = getattr(field.kind, "value", "")
            veto = human_only_reason(field.question or "", kind)
            intent = classify(field.question or "", kind)
        except Exception:
            return None
        if veto is None and (intent is None or intent.name not in FORMAT_SENSITIVE_INTENTS):
            return None
        if veto is None:
            hit = self._resolve_by_intent(field)
            if hit is not None:
                return hit
            veto = f"{intent.name}: no usable stored value"
        logger.info(
            "RESOLVER_INTENT_VETO CODE=RESOLVER_INTENT_VETO question=%r reason=%s action=hitl",
            field.question, veto,
        )
        return Resolution(
            answer=None,
            source=ResolutionSource.NONE,
            confidence=0.0,
            reason=f"intent veto: {veto}",
        )

    def _key_picker(self):
        picker = getattr(self, "_llm_key_picker", None)
        if picker is None:
            try:
                from .llm_key_picker import LLMKeyPicker

                def _list_keys() -> list[str]:
                    from apps.profile.models import ApplicantFact

                    return list(
                        ApplicantFact.objects.filter(applicant_id="default", status="active")
                        .values_list("canonical_key", flat=True)
                    )

                picker = LLMKeyPicker(list_keys=_list_keys, lookup=self._fact_lookup)
            except Exception:
                picker = False
            self._llm_key_picker = picker
        return picker or None

    def _resolve_by_key_picker(self, field: FormField) -> Resolution | None:
        picker = self._key_picker()
        if picker is None or not picker.enabled:
            return None
        try:
            from apps.knowledge.resolution.answer_cache import is_sensitive
            from .intents import classify as _classify, human_only_reason as _human_only

            if is_sensitive(field.question or ""):
                return None
            kind_value = getattr(field.kind, "value", "")
            # A question the rules recognise but could not answer stays
            # unanswered: the model must not override them (live eval
            # 2026-11-29: "years with Linux" -> a prose fact).
            if _classify(field.question or "", kind_value) is not None or _human_only(field.question or "", kind_value):
                return None
            pick = picker.pick(
                field.question or "",
                kind=getattr(field.kind, "value", ""),
                options=self._field_option_labels(field),
            )
        except Exception:
            return None
        if pick is None:
            return None
        valid, _reason = self.validator.validate(field, pick.answer)
        if not valid:
            return None
        logger.info(
            "RESOLVER_SELECTED CODE=RESOLVER_KEY_PICKER question=%r fact=%s confidence=%.2f",
            field.question, pick.key, pick.confidence,
        )
        return Resolution(
            answer=pick.answer,
            source=ResolutionSource.PROFILE,
            confidence=min(0.9, pick.confidence),
            reason=pick.reason,
        )

    def _resolve_with_pipeline(
        self,
        field: FormField,
        timing_ctx: TimingContext | None = None,
        is_optional: bool = False,
    ) -> Resolution:
        """
        Enhanced resolution pipeline:

        LEVEL 1: Country/country-code deterministic
        LEVEL 2: Profile-direct deterministic
        LEVEL 3: Knowledge exact match
        LEVEL 4: Option-aware deterministic
        LEVEL 0: Verified/LLM cache (only when deterministic misses;
            never for identity questions where live truth exists)
        LEVEL 5: LLM fallback with structured pipeline (never for
            middle-name questions: the profile has no middle name)
        LEVEL 6: Strict validation
        """

        ctx = timing_ctx or create_timing_context()

        # Identity guard: middle-name questions are never answerable.
        # Short-circuit before classification, cache, deterministic, or
        # LLM so no layer can invent a value ("Naman Sharma" full-name
        # misfire or a hallucinated initial).
        if _is_middle_name_question(field):
            try:
                ctx.count("resolver.middle_name_refused", 1)
            except Exception:
                pass
            if field.required and not is_optional:
                return Resolution(
                    answer=None,
                    source=ResolutionSource.NONE,
                    confidence=0.0,
                    reason="middle name not in profile; left for applicant (HITL)",
                )
            return Resolution(
                answer=None,
                source=ResolutionSource.NONE,
                confidence=0.0,
                reason="optional field has no trusted answer",
            )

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

        # LEVEL 2-4: Use existing resolver (deterministic + knowledge).
        # Live profile/DB truth ALWAYS outranks the cross-run cache: a
        # poisoned cache entry (e.g. Test/Applicant written by a
        # test-harness fake profile) must never shadow Naman/Sharma.
        # LEVEL 1.8: intent precedence. Compensation answers need unit
        # handling the alias layer lacks, and qualified questions (EUR/USD/
        # hourly pay, "excluding internships", "fixed salary only") must not
        # be filled with an unqualified fact. A refusal here is final: the
        # field goes to HITL instead of the legacy alias layer guessing.
        first = self._intent_precedence(field)
        if first is not None:
            return first

        deterministic = self.resolver.resolve(field, ctx)

        if deterministic.answer is not None:
            valid, reason = self.validator.validate(field, deterministic.answer)
            if valid:
                return deterministic

            if _should_log_performance():
                print(f"[form] deterministic answer rejected for {field.question!r}: {reason}")

        # LEVEL 0a: Verified-answer cache (Phase 8). Consulted ONLY when
        # deterministic resolution misses. Identity questions are
        # excluded: if live truth exists deterministic already answered;
        # if it missed, no cached identity value is trustworthy.
        if not _is_identity_question(field):
            cached_entry = self._get_verified_answer(field)
            if cached_entry is not None:
                valid, _reason = self.validator.validate(
                    field, cached_entry.answer)
                if valid:
                    try:
                        ctx.count("resolver.verified_cache_hit", 1)
                    except Exception:
                        pass
                    if _should_log_performance():
                        print(f"[form] verified-cache hit for {field.question!r}")
                    return cached_entry
                try:
                    ctx.count("resolver.verified_cache_stale", 1)
                except Exception:
                    pass

        # LEVEL 2.5: multilingual intent → canonical fact (apps.forms.intents).
        # Fact-backed only: a missing fact returns None and the field goes on
        # to HITL. Identity questions are owned by the deterministic layer.
        if not _is_identity_question(field):
            intent_resolution = self._resolve_by_intent(field)
            if intent_resolution is not None:
                try:
                    ctx.count("resolver.intent_hit", 1)
                except Exception:
                    pass
                return intent_resolution

        # LEVEL 2.6: optional local-LLM key picker (opt-in, config-gated).
        # The model only names an existing fact key; the value is read from
        # the fact store and type-checked, never generated.
        if not _is_identity_question(field):
            picked = self._resolve_by_key_picker(field)
            if picked is not None:
                try:
                    ctx.count("resolver.key_picker_hit", 1)
                except Exception:
                    pass
                return picked

        # LEVEL 0b: Check LLM cache first (for required fields that previously used LLM)
        # Identity answers never come from the LLM cache.
        if field.required and not is_optional and not _is_identity_question(field):
            cached = self._get_cached_llm(field)
            if cached is not None:
                if _should_log_performance():
                    print(f"[form] LLM cache hit for {field.question!r}")
                return cached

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

        # Append unanswered questions to a flat file so they can be
        # answered in bulk later and the affected applications refilled.
        # Best-effort only: a write failure must never slow down or stop
        # a high-volume run, hence the isolated try/except.
        try:
            _append_pending_question(
                question=field.question,
                kind=field.kind.value,
                reason=reason,
                options=[option.label for option in field.options],
            )
        except Exception as exc:
            print(
                "[pending] append failed: "
                f"{type(exc).__name__}: {exc}"
            )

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

    # -- scope helpers (Phase 1: iframe-hosted ATS forms) -----------------
    @staticmethod
    def _is_frame_scope(work) -> bool:
        try:
            from playwright.sync_api import Frame as _Frame
            return isinstance(work, _Frame)
        except Exception:
            return not hasattr(work, "frames")

    def _scan_scope(self, page, work, ctx, hints, reason: str):
        """Scan the active scope: frame snapshot for frames, shared
        scanner (with dialog-blind fallback) for pages."""
        self._record_scan_reason(reason)
        if self._is_frame_scope(work):
            try:
                return self.scanner.scan_frame(work, timing_ctx=ctx)
            except AttributeError:
                from apps.forms.scanner import scan_frame as _scan_frame
                return _scan_frame(work, timing_ctx=ctx)
        return self.scanner.scan(page, timing_ctx=ctx, hints=hints)

    def _wait_for_form_ready(self, page, ctx) -> dict[str, int]:
        """Bounded, condition-based render wait (Phase 3: Ashby CSR).

        Polls for application content (form/inputs/mount signal) instead
        of sleeping fixed durations; performs a single scroll probe for
        lazy-mounted forms (scroll-triggered CSR), then rescans. Bounded:
        ~3 s content poll + one scroll probe. Returns durations for
        telemetry (navigation/render/reveal/scan stay separate).
        """
        import time as _time

        breakdown = {"render_wait_ms": 0, "scroll_probe_ms": 0,
                     "rescans": 0}
        t0 = _time.monotonic()
        try:
            page.wait_for_function(
                "document.querySelector('form, input, select, textarea,"
                " [role=\"form\"], [data-testid*=\"form\" i]') !== null",
                timeout=3000,
            )
        except Exception:
            pass
        breakdown["render_wait_ms"] = int((_time.monotonic() - t0) * 1000)
        # Single scroll probe for lazy-mounted forms (Ashby pattern).
        t1 = _time.monotonic()
        try:
            page.evaluate(
                "window.scrollTo(0, document.body.scrollHeight);")
            try:
                page.wait_for_timeout(400)
            except Exception:
                pass
            page.evaluate("window.scrollTo(0, 0);")
        except Exception:
            pass
        breakdown["scroll_probe_ms"] = int((_time.monotonic() - t1) * 1000)
        try:
            ctx.record("dynamic_runner.render_wait_ms",
                       breakdown["render_wait_ms"])
            ctx.record("dynamic_runner.scroll_probe_ms",
                       breakdown["scroll_probe_ms"])
        except Exception:
            pass
        return breakdown

    def run(
        self,
        page,
        timing_ctx: TimingContext | None = None,
        scanner_hints: Any = None,
        scope=None,
    ) -> FormRunResult:
        """Run scan→resolve→fill→verify. ``scope`` selects the DOM scope:
        pass a Playwright Frame for iframe-hosted forms (fields are
        located + verified inside the frame; waits stay on ``page``).
        When ``scope`` is None and the main page has no scannable form,
        the richest non-challenge frame is tried automatically."""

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
                        filled_ids=filled_field_ids,
                    )

                if initial_state == "review":
                    self._record_scan_reason(
                        "start_on_review"
                    )

                # ----------------------------------------------------
                # Phase 1: initial scan
                # ----------------------------------------------------

                work = scope if scope is not None else page
                in_frame = self._is_frame_scope(work)

                final = self._scan_scope(
                    page, work, ctx, effective_hints, "initial")
                self._mark_verified_fields(
                    final.fields,
                    filled_field_ids,
                )

                ctx.count(
                    "dynamic_runner.initial_scan"
                )

                if not final.fields:
                    # Any provider (Easy Apply dialog, Ashby CSR shell,
                    # lazy-mounted ATS form): bounded condition-based
                    # render wait + one scroll probe before declaring
                    # the page fieldless.
                    try:
                        dialog_open = is_easy_apply_dialog_open(page)
                    except Exception:
                        dialog_open = False
                    if dialog_open or not in_frame:
                        self._wait_for_form_ready(page, ctx)
                        final = self._scan_scope(
                            page, work, ctx, effective_hints,
                            "readiness")
                        self._mark_verified_fields(
                            final.fields,
                            filled_field_ids,
                        )
                        ctx.count("dynamic_runner.readiness_scan", 1)

                if not final.fields and not in_frame:
                    # No scannable form on the main page — try the
                    # richest non-challenge frame (Phase 1: Greenhouse
                    # iframe-hosted applications). Challenge/CAPTCHA
                    # frames are excluded by URL classification and are
                    # never selected here.
                    try:
                        from apps.forms.scanner import (
                            find_application_frame as _find_frame)
                        candidate = _find_frame(page)
                    except Exception:
                        candidate = None
                    if candidate is not None:
                        work = candidate
                        in_frame = True
                        try:
                            ctx.count("dynamic_runner.frame_scope_selected",
                                      1)
                        except Exception:
                            pass
                        final = self._scan_scope(
                            page, work, ctx, effective_hints,
                            "frame_initial")
                        self._mark_verified_fields(
                            final.fields,
                            filled_field_ids,
                        )

                if not final.fields:
                    return FormRunResult(
                        final,
                        0,
                        [],
                        0,
                        "no fields detected",
                        filled_ids=filled_field_ids,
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

                    current = self._scan_scope(
                        page, work, ctx, effective_hints,
                        f"pass_{pass_no}_start")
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
                            filled_ids=filled_field_ids,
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
                            filled_ids=filled_field_ids,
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
                                    scope=(work if in_frame else None),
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
                                    scope=(work if in_frame else None),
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

                            # Phase 8: persist the live-verified answer
                            # for future runs (sensitive/low-confidence
                            # refused inside the cache; never raises).
                            self._store_verified_answer(field, resolution)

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

                    fresh = self._scan_scope(
                        page, work, ctx, effective_hints,
                        f"pass_{pass_no}_post_fill")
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
                            filled_ids=filled_field_ids,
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
                            filled_ids=filled_field_ids,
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
                                filled_ids=filled_field_ids,
                            )

                        return FormRunResult(
                            fresh,
                            len(filled_field_ids),
                            [],
                            pass_no,
                            "form complete",
                            filled_ids=filled_field_ids,
                        )

                # ====================================================
                # MAX PASSES
                # ====================================================

                final = self._scan_scope(
                    page, work, ctx, effective_hints,
                    "max_passes_final")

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
                    filled_ids=filled_field_ids,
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
                filled_ids=filled_field_ids,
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
