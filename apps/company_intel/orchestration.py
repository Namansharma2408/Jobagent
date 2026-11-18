"""Company targeting orchestrator.

Receives discovered companies and walks them through enrichment →
qualification → people → opportunities → matching → outreach proposals,
persisting every step. Failures are contained: one company or one step
never blocks the rest, and a re-run resumes from the persisted state.

The orchestrator **never applies to jobs and never sends outreach**.
It prepares DiscoveredJob scores (via the existing scoring function) and
proposed, draft-only outreach associations for the operator's existing
workflows.
"""

from __future__ import annotations

import logging
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.company_intel.async_boundary import run_orm_safely
from apps.company_intel.enrichment import enrich_company
from apps.company_intel.models import (
    CompanyJobOpportunity,
    CompanyTargetingEvent,
    CompanyTargetingRun,
    JobSourceReference,
    OutreachCompanyAssociation,
)
from apps.company_intel.people import (
    associate_founders,
    candidates_from_people_store,
    promote_candidates,
)
from apps.company_intel.qualification import _keywords, qualify_company
from apps.discovery.models import DiscoveredJob
from apps.discovery.providers.base import NormalizedJob
from apps.discovery.scoring import score_job
from apps.leadgen.models import Company, Contact

logger = logging.getLogger(__name__)

TERMINAL_STATES = {
    CompanyTargetingRun.State.TARGET_READY,
    CompanyTargetingRun.State.ENGAGEMENT_IN_PROGRESS,
    CompanyTargetingRun.State.MONITORING,
    CompanyTargetingRun.State.REJECTED,
    CompanyTargetingRun.State.SOURCE_BLOCKED,
    CompanyTargetingRun.State.STALE,
}

_STRATEGY_BY_ROLE = {
    "founder": OutreachCompanyAssociation.Strategy.FOUNDER,
    "engineer": OutreachCompanyAssociation.Strategy.RELEVANT_ENGINEER,
    "recruiter": OutreachCompanyAssociation.Strategy.RECRUITER,
}


def start_or_resume(company: Company) -> CompanyTargetingRun:
    run, created = CompanyTargetingRun.objects.get_or_create(
        company=company,
        defaults={
            "state": CompanyTargetingRun.State.DISCOVERED,
            "status": CompanyTargetingRun.Status.PENDING,
            "started_at": timezone.now(),
        },
    )
    if created:
        _event(run, "", run.state, "start", {})
    return run


def _event(
    run: CompanyTargetingRun,
    from_state: str,
    to_state: str,
    step: str,
    detail: dict[str, Any],
    *,
    level: str = "info",
) -> None:
    CompanyTargetingEvent.objects.create(
        run=run,
        from_state=from_state,
        to_state=to_state,
        step=step,
        level=level,
        detail=detail,
    )


def _transition(
    run: CompanyTargetingRun,
    *,
    to_state: str,
    step: str,
    detail: dict[str, Any] | None = None,
    status: str | None = None,
    level: str = "info",
) -> CompanyTargetingRun:
    previous = run.state
    run.state = to_state
    if status is not None:
        run.status = status
    run.current_step = step
    run.error = None
    run.save(update_fields=["state", "status", "current_step", "error", "updated_at"])
    _event(run, previous, to_state, step, detail or {}, level=level)
    return run


def _blocked(
    run: CompanyTargetingRun, *, step: str, error: str, to_state: str | None = None
) -> CompanyTargetingRun:
    previous = run.state
    run.state = to_state or CompanyTargetingRun.State.MANUAL_REVIEW
    run.status = CompanyTargetingRun.Status.BLOCKED
    run.current_step = step
    run.error = error
    run.save(update_fields=["state", "status", "current_step", "error", "updated_at"])
    _event(run, previous, run.state, step, {"error": error}, level="error")
    return run


# ----------------------------------------------------------------------
# Steps (all idempotent)
# ----------------------------------------------------------------------


def _step_enrich(run: CompanyTargetingRun, *, dry_run: bool) -> CompanyTargetingRun:
    if run.state in {CompanyTargetingRun.State.ENRICHING, CompanyTargetingRun.State.DISCOVERED,
                     CompanyTargetingRun.State.ENRICHMENT_PENDING}:
        _transition(run, to_state=CompanyTargetingRun.State.ENRICHING,
                    step="enrich", status=CompanyTargetingRun.Status.RUNNING)
    if dry_run:
        return _transition(run, to_state=CompanyTargetingRun.State.ENRICHED,
                           step="enrich", status=CompanyTargetingRun.Status.RUNNING,
                           detail={"dry_run": True, "note": "enrichment skipped in dry-run"})
    enrichment = enrich_company(run.company)
    detail = {
        "status": enrichment.status,
        "careers_url": enrichment.careers_url,
        "ats_provider": enrichment.ats_provider,
        "ats_identifier": enrichment.ats_identifier,
        "ats_supported": enrichment.ats_supported,
    }
    if enrichment.status == "failed":
        return _blocked(run, step="enrich", error=enrichment.error or "enrichment_failed",
                        to_state=CompanyTargetingRun.State.ENRICHMENT_FAILED)
    return _transition(run, to_state=CompanyTargetingRun.State.ENRICHED,
                       step="enrich", detail=detail)


def _step_qualify(run: CompanyTargetingRun, *, dry_run: bool) -> CompanyTargetingRun:
    _transition(run, to_state=CompanyTargetingRun.State.QUALIFICATION_PENDING,
                step="qualify")
    result = qualify_company(run.company, trigger="targeting", dry_run=dry_run)
    detail = {
        "status": result.status,
        "score": result.score,
        "rejection_reasons": result.rejection_reasons,
    }
    if result.status == "rejected":
        return _transition(run, to_state=CompanyTargetingRun.State.REJECTED,
                           step="qualify", status=CompanyTargetingRun.Status.SUCCEEDED,
                           detail=detail, level="warn")
    return _transition(run, to_state=CompanyTargetingRun.State.QUALIFIED,
                       step="qualify", detail=detail)


def _step_people(run: CompanyTargetingRun, *, dry_run: bool) -> CompanyTargetingRun:
    company = run.company
    _transition(run, to_state=CompanyTargetingRun.State.PEOPLE_DISCOVERY_PENDING,
                step="people")
    founders = associate_founders(company, dry_run=dry_run)
    detail: dict[str, Any] = {"founders": founders.to_dict()}
    if not dry_run:
        from apps.outreach.people_store import PeopleCandidateStore

        candidates = candidates_from_people_store(PeopleCandidateStore(), company.name)
        promoted = promote_candidates(company, candidates, dry_run=False)
        detail["promoted_from_store"] = promoted.to_dict()
    return _transition(run, to_state=CompanyTargetingRun.State.PEOPLE_ENRICHED,
                       step="people", detail=detail)


def _step_opportunities(run: CompanyTargetingRun, *, dry_run: bool) -> CompanyTargetingRun:
    active = CompanyJobOpportunity.objects.filter(
        company=run.company, status=CompanyJobOpportunity.Status.ACTIVE
    ).count()
    detail = {"active_opportunities": active}
    if active == 0:
        return _blocked(
            run,
            step="opportunities",
            error="no_active_opportunities",
            to_state=CompanyTargetingRun.State.MANUAL_REVIEW,
        )
    return _transition(run, to_state=CompanyTargetingRun.State.MATCHING_PENDING,
                       step="opportunities", detail=detail)


@transaction.atomic
def _step_matching(run: CompanyTargetingRun, *, dry_run: bool) -> CompanyTargetingRun:
    keywords = tuple(_keywords())
    references = (
        JobSourceReference.objects.filter(
            opportunity__company=run.company,
            opportunity__status=CompanyJobOpportunity.Status.ACTIVE,
        )
        .select_related("opportunity", "discovered_job")
        .prefetch_related("opportunity__references")
    )
    scored = 0
    total = 0
    for reference in references:
        job = reference.discovered_job
        if job is None:
            continue
        total += 1
        normalized = NormalizedJob(
            provider=job.provider,
            canonical_url=job.canonical_url,
            title=job.title,
            company=job.company,
            external_job_id=job.external_job_id,
            description=job.description,
            location=job.location,
            remote=job.remote,
            employment_type=job.employment_type,
            salary_min=job.salary_min,
            salary_max=job.salary_max,
            currency=job.currency,
            skills=job.skills or [],
            application_url=job.application_url,
            application_provider=job.application_provider,
        )
        job_score = score_job(normalized, keywords=keywords)
        if not dry_run:
            DiscoveredJob.objects.filter(pk=job.pk).update(score=job_score.total)
        scored += 1
    detail = {"scored_jobs": scored, "referenced_jobs": total, "keywords": keywords}
    return _transition(run, to_state=CompanyTargetingRun.State.TARGET_READY,
                       step="matching",
                       status=CompanyTargetingRun.Status.SUCCEEDED,
                       detail=detail)


def _step_outreach(run: CompanyTargetingRun, *, dry_run: bool) -> None:
    """Propose (never send) outreach associations for top contacts."""
    company = run.company
    active = list(
        CompanyJobOpportunity.objects.filter(
            company=company, status=CompanyJobOpportunity.Status.ACTIVE
        ).order_by("-last_seen_at")[:3]
    )
    if not active:
        return
    contacts = (
        Contact.objects.filter(
            employments__company=company,
            employments__is_current=True,
            opt_out=False,
            do_not_contact=False,
        )
        .distinct()
        .order_by("-role_score", "-confidence_score")[:5]
    )
    for contact in contacts:
        strategy = _STRATEGY_BY_ROLE.get(contact.role_category)
        if strategy is None:
            continue
        for opportunity in active:
            if dry_run:
                continue
            OutreachCompanyAssociation.objects.get_or_create(
                contact=contact,
                company=company,
                opportunity=opportunity,
                strategy=strategy,
                defaults={
                    "channel": "linkedin",
                    "status": OutreachCompanyAssociation.Status.PROPOSED,
                    "rationale": {
                        "company": company.name,
                        "product": (company.industry or ""),
                        "opportunity": opportunity.title,
                        "contact_role": contact.role_category,
                        "lead_score": contact.lead_score,
                    },
                },
            )


def advance(company: Company, *, dry_run: bool = False) -> CompanyTargetingRun:
    """Advance a company through every remaining step. Idempotent.

    In ``dry_run`` mode the whole pass executes inside one transaction that
    is rolled back at the end — nothing is persisted (no run row, no events,
    no scores, no contacts). Enrichment never hits the network in dry-run.

    Marker-aware: a loop-marked calling thread (e.g. after Playwright sync
    calls) is re-dispatched to a dedicated worker thread; the dry-run
    transaction then rolls back inside that worker.
    """
    return run_orm_safely(lambda: _advance_entry(company, dry_run=dry_run))


def _advance_entry(company: Company, *, dry_run: bool) -> CompanyTargetingRun:
    if dry_run:
        with transaction.atomic():
            run = _advance(company, dry_run=True)
            transaction.set_rollback(True)
        return run
    return _advance(company, dry_run=False)


def _advance(company: Company, *, dry_run: bool = False) -> CompanyTargetingRun:
    run = start_or_resume(company)
    if run.state in TERMINAL_STATES:
        return run
    if run.finished_at and run.status == CompanyTargetingRun.Status.SUCCEEDED:
        return run

    try:
        if run.state in {
            CompanyTargetingRun.State.DISCOVERED,
            CompanyTargetingRun.State.ENRICHMENT_PENDING,
            CompanyTargetingRun.State.ENRICHING,
            CompanyTargetingRun.State.ENRICHMENT_FAILED,
        }:
            _step_enrich(run, dry_run=dry_run)
            if run.state == CompanyTargetingRun.State.ENRICHMENT_FAILED:
                return run
        if run.state == CompanyTargetingRun.State.ENRICHED:
            _step_qualify(run, dry_run=dry_run)
            if run.state == CompanyTargetingRun.State.REJECTED:
                run.finished_at = timezone.now()
                run.save(update_fields=["finished_at", "updated_at"])
                return run
        if run.state == CompanyTargetingRun.State.QUALIFIED:
            _step_people(run, dry_run=dry_run)
        if run.state == CompanyTargetingRun.State.PEOPLE_ENRICHED:
            _step_opportunities(run, dry_run=dry_run)
            if run.state == CompanyTargetingRun.State.MANUAL_REVIEW:
                return run
        if run.state == CompanyTargetingRun.State.MATCHING_PENDING:
            _step_matching(run, dry_run=dry_run)
        if run.state == CompanyTargetingRun.State.TARGET_READY:
            _step_outreach(run, dry_run=dry_run)
            run.finished_at = timezone.now()
            run.save(update_fields=["finished_at", "updated_at"])
        return run
    except Exception as exc:
        logger.exception("[company_intel] targeting run failed for %s", company.name)
        return _blocked(run, step=run.current_step or "unknown", error=str(exc))


def run_summary(run: CompanyTargetingRun) -> dict[str, Any]:
    return {
        "company": run.company.name,
        "company_id": str(run.company_id),
        "state": run.state,
        "status": run.status,
        "current_step": run.current_step,
        "error": run.error,
        "events": run.events.count(),
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
    }
