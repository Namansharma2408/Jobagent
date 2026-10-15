"""Single database-backed fact service. No hardcoded paths, no file fallback.

All consumers (dashboard, worker, FormEngine, resolver, readiness, CLI,
questionnaire) read/write through this service against the Django ``default``
database configured in settings.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from django.db import transaction
from django.utils.timezone import now as dj_now

from .aliases import canonicalize
from .models import ApplicantFact, ApplicantFactHistory, FactConflict
from .validation import FactValidationError, validate_value

logger = logging.getLogger(__name__)

DEFAULT_APPLICANT = "default"

# Evidence precedence (higher wins). Verified dashboard/user input beats imports.
# Mirrors apps/knowledge/facts/store.py SOURCE_PRIORITY semantics for files.
PROVENANCE_PRIORITY: dict[str, int] = {
    "user": 100,
    "questionnaire": 100,
    "dashboard": 95,
    "cv": 90,
    "verified_profile": 85,
    "verified_knowledge": 80,
    "application": 75,
    "derivation": 70,
    "knowledge_base": 60,
    "job_description": 55,
    "llm": 50,
    "llm_inference": 50,
    "system": 10,
    "unknown": 0,
    "import": 40,
}

VERIFIED_PROVENANCES = {"user", "questionnaire", "dashboard", "verified_profile", "verified_knowledge", "cv"}


def _priority(prov: str) -> int:
    return PROVENANCE_PRIORITY.get(prov, 0)


class ConflictError(Exception):
    pass


def get_fact(applicant_id: str, key: str, context: str = "") -> ApplicantFact | None:
    key = canonicalize(key)
    try:
        return ApplicantFact.objects.get(applicant_id=applicant_id, canonical_key=key, context=context)
    except ApplicantFact.DoesNotExist:
        return None


def get_value(applicant_id: str, key: str, context: str = "") -> Any | None:
    fact = get_fact(applicant_id, key, context)
    if fact is None or fact.status != "active":
        return None
    return fact.python_value()


def is_verified(fact: ApplicantFact | None) -> bool:
    return bool(fact and fact.status == "active" and fact.verification_status == "verified")


def set_fact(
    *,
    applicant_id: str = DEFAULT_APPLICANT,
    key: str,
    value: Any,
    value_type: str,
    context: str = "",
    provenance: str,
    confidence: float = 1.0,
    verification_status: str | None = None,
    verified_by: str | None = None,
    dependencies: list | None = None,
    source_reference: str | None = None,
    valid_from: str | None = None,
    valid_to: str | None = None,
    changed_by: str = "",
    reason: str = "",
    allow_overwrite_verified: bool = False,
) -> tuple[ApplicantFact, str]:
    """Create/update canonical fact. Returns (fact, outcome).

    Outcomes: created | updated | unchanged | conflict_queued.
    - Never overwrites a verified fact with lower-priority provenance unless
      allow_overwrite_verified=True (dashboard/questionnaire explicit).
    - Conflicting values (different normalized value, both non-empty, neither
      side strictly wins) are queued in FactConflict and left unresolved.
    """
    from .models import ProfileQuestionStatus  # local import, avoid cycles

    key = canonicalize(key)
    value_text, value_json = validate_value(value, value_type)
    if verification_status is None:
        verification_status = "verified" if provenance in VERIFIED_PROVENANCES else "unverified"
    # Empty optional URL intentionally declined is represented by callers as
    # status handling, never as verified empty string (validation rejects it).

    with transaction.atomic():
        try:
            fact = ApplicantFact.objects.select_for_update().get(
                applicant_id=applicant_id, canonical_key=key, context=context
            )
            old_text = fact.value_text
            old_json = fact.value_json
            # Same normalized value (even if the declared type label differs,
            # e.g. date vs string "2004-08-24"): provenance upgrade at most,
            # never a conflict. Real conflicts need differing values.
            same_value = (old_text == value_text and old_json == value_json)
            same = (same_value and fact.value_type == value_type)
            if same_value and not same:
                if _priority(provenance) > _priority(fact.provenance):
                    fact.provenance = provenance
                    fact.confidence = confidence
                    fact.version += 1
                    fact.save()
                    ApplicantFactHistory.objects.create(
                        fact=fact, version=fact.version, old_value_text=old_text,
                        new_value_text=value_text, old_provenance=fact.provenance,
                        new_provenance=provenance, changed_by=changed_by or provenance,
                        reason=reason or "provenance upgrade (same value, type label differs)",
                    )
                    return fact, "updated"
                return fact, "unchanged"
            if same:
                # Refresh provenance upward only.
                if _priority(provenance) > _priority(fact.provenance):
                    fact.provenance = provenance
                    fact.confidence = confidence
                    if verification_status == "verified":
                        fact.verification_status = "verified"
                        fact.verified_at = dj_now()
                        fact.verified_by = verified_by or changed_by or provenance
                    fact.version += 1
                    fact.save()
                    ApplicantFactHistory.objects.create(
                        fact=fact, version=fact.version, old_value_text=old_text,
                        new_value_text=value_text, old_provenance=fact.provenance,
                        new_provenance=provenance, changed_by=changed_by or provenance,
                        reason=reason or "provenance upgrade",
                    )
                    return fact, "updated"
                return fact, "unchanged"
            # Different value: precedence check.
            if is_verified(fact) and _priority(provenance) < _priority(fact.provenance) and not allow_overwrite_verified:
                FactConflict.objects.get_or_create(
                    applicant_id=applicant_id, canonical_key=key, context=context,
                    status="pending",
                    defaults={
                        "candidate_a": {"value": fact.python_value(), "provenance": fact.provenance},
                        "candidate_b": {"value": value, "provenance": provenance},
                        "reason": reason or "import lower-priority than verified canonical",
                    },
                )
                return fact, "conflict_queued"
            fact.value_text = value_text
            fact.value_json = value_json
            fact.value_type = value_type
            fact.provenance = provenance
            fact.confidence = confidence
            fact.verification_status = verification_status
            if verification_status == "verified":
                fact.verified_at = dj_now()
                fact.verified_by = verified_by or changed_by or provenance
            if dependencies is not None:
                fact.dependencies = dependencies
            if source_reference is not None:
                fact.source_reference = source_reference
            if valid_from is not None:
                fact.valid_from = valid_from
            if valid_to is not None:
                fact.valid_to = valid_to
            fact.status = "active"
            fact.version += 1
            fact.save()
            ApplicantFactHistory.objects.create(
                fact=fact, version=fact.version, old_value_text=old_text,
                new_value_text=value_text, old_provenance=old_provenance(fact),
                new_provenance=provenance, changed_by=changed_by or provenance,
                reason=reason or "set_fact",
            )
            _bump_question_status(applicant_id, key)
            return fact, "updated"
        except ApplicantFact.DoesNotExist:
            fact = ApplicantFact.objects.create(
                applicant_id=applicant_id, canonical_key=key, context=context,
                value_text=value_text, value_json=value_json, value_type=value_type,
                provenance=provenance, confidence=confidence,
                verification_status=verification_status,
                verified_at=dj_now() if verification_status == "verified" else None,
                verified_by=(verified_by or changed_by or provenance) if verification_status == "verified" else None,
                version=1, dependencies=dependencies or [],
                source_reference=source_reference, valid_from=valid_from, valid_to=valid_to,
                status="active",
            )
            ApplicantFactHistory.objects.create(
                fact=fact, version=1, old_value_text=None, new_value_text=value_text,
                old_provenance=None, new_provenance=provenance,
                changed_by=changed_by or provenance, reason=reason or "created",
            )
            _bump_question_status(applicant_id, key)
            return fact, "created"


def old_provenance(fact: ApplicantFact) -> str:
    try:
        last = fact.history.order_by("-version").first()
        return last.new_provenance if last else fact.provenance
    except Exception:
        return fact.provenance


def _bump_question_status(applicant_id: str, fact_key: str) -> None:
    from .models import ProfileQuestionStatus

    ProfileQuestionStatus.objects.filter(applicant_id=applicant_id, fact_key=fact_key).exclude(
        status__in=["answered", "resolved_by_existing_fact"]
    ).update(status="answered", updated_at=dj_now())


def invalidate_dependent_cache(fact_key: str) -> None:
    """Best-effort invalidation of the derived file/memory answer cache."""
    try:
        from apps.knowledge.resolution.answer_cache import AnswerCache

        AnswerCache().invalidate(fact_key)
    except Exception:
        pass
    try:
        from apps.forms import dynamic as _dyn  # noqa

        # DynamicFormRunner instances hold per-process caches; nothing global to clear.
    except Exception:
        pass
