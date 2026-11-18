"""Canonical job opportunities: dedupe Waas/ATS/other sightings into one row.

Identity: ``sha256(company_id | normalized_title | normalized_location)``.
Different sources with the same company + title + location are the same
opportunity; each keeps its own :class:`JobSourceReference` provenance.
Cross-provider external ids never merge opportunities by themselves.

Waas jobs enter ``discovered_jobs`` through the existing
``apps.discovery.ats.worker.upsert_job`` so provider-level dedup, content
hashes, snapshots, and the application queue all work unchanged.
"""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass, field
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.company_intel.async_boundary import run_orm_safely
from apps.company_intel.models import (
    CompanyJobOpportunity,
    CompanySignal,
    CompanySource,
    JobSourceReference,
)
from apps.company_intel.sources.base import JobSighting
from apps.discovery.ats.types import ATSCompany
from apps.discovery.ats.worker import upsert_job
from apps.discovery.providers.base import NormalizedJob
from apps.leadgen.models import Company

logger = logging.getLogger(__name__)

_WS_RE = re.compile(r"\s+")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9 ]+")


def normalize_title(title: str | None) -> str:
    text = (title or "").casefold()
    text = _NON_ALNUM_RE.sub(" ", text)
    return _WS_RE.sub(" ", text).strip()


def normalize_location(location: str | None) -> str:
    text = (location or "").casefold()
    text = _NON_ALNUM_RE.sub(" ", text)
    return _WS_RE.sub(" ", text).strip()


def opportunity_fingerprint(
    company_id: Any,
    title: str | None,
    location: str | None,
) -> str:
    body = (
        f"{company_id}|{normalize_title(title)}|"
        f"{normalize_location(location)}"
    )
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


@dataclass
class IngestStats:
    jobs_seen: int = 0
    jobs_created: int = 0
    jobs_updated: int = 0
    opportunities_created: int = 0
    opportunities_updated: int = 0
    references_written: int = 0
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


def _resolved_location(sighting: JobSighting) -> str | None:
    """Return one canonical location value for both identity and storage."""
    return sighting.location or (
        ", ".join(sighting.locations) if sighting.locations else None
    )


def _sighting_to_normalized(
    sighting: JobSighting,
    company: Company,
) -> NormalizedJob:
    remote = None
    if sighting.remote == "yes":
        remote = True
    elif sighting.remote == "no":
        remote = False

    return NormalizedJob(
        provider="workatastartup",
        canonical_url=sighting.url,
        title=sighting.title,
        company=company.name,
        external_job_id=sighting.source_job_id,
        description=sighting.description,
        location=_resolved_location(sighting),
        remote=remote,
        employment_type=sighting.employment_type,
        salary_min=sighting.salary_min,
        salary_max=sighting.salary_max,
        currency=None,
        skills=list(sighting.skills),
        application_url=sighting.url,
        application_provider="workatastartup",
        source_metadata={
            "waas_job_id": sighting.source_job_id,
            "waas_state": sighting.state,
            "min_experience": sighting.min_experience,
            "visa": sighting.visa,
            "updated_at": sighting.updated_at,
            "hiring_manager_name": sighting.hiring_manager_name,
        },
        parser_version="waas-v1",
    )


def _upsert_opportunity(
    company: Company,
    sighting: JobSighting,
) -> tuple[CompanyJobOpportunity, bool]:
    location = _resolved_location(sighting)
    normalized_title = normalize_title(sighting.title)

    # Use exactly the same resolved location for the identity and DB row.
    fingerprint = opportunity_fingerprint(
        company.pk,
        sighting.title,
        location,
    )

    remote = (
        True if sighting.remote == "yes"
        else False if sighting.remote == "no"
        else None
    )

    opportunity, created = CompanyJobOpportunity.objects.get_or_create(
        fingerprint=fingerprint,
        defaults={
            "company": company,
            "title": sighting.title[:255],
            "normalized_title": normalized_title[:255],
            "location": (location or "")[:255] or None,
            "remote": remote,
            "employment_type": sighting.employment_type or None,
            "salary_min": sighting.salary_min,
            "salary_max": sighting.salary_max,
            "status": (
                CompanyJobOpportunity.Status.ACTIVE
                if (sighting.state or "visible") == "visible"
                else CompanyJobOpportunity.Status.UNKNOWN
            ),
        },
    )

    if not created:
        opportunity.last_seen_at = timezone.now()

        if (
            opportunity.status != CompanyJobOpportunity.Status.ACTIVE
            and (sighting.state or "visible") == "visible"
        ):
            opportunity.status = CompanyJobOpportunity.Status.ACTIVE
            opportunity.expired_at = None

        opportunity.save(
            update_fields=["last_seen_at", "status", "expired_at"]
        )

    return opportunity, created


def ingest_waas_jobs(
    jobs: list[JobSighting],
    *,
    company: Company,
    source: CompanySource | None = None,
    run_id: str = "",
) -> IngestStats:
    """Persist Waas job sightings: DiscoveredJob + opportunity + provenance.

    Marker-aware: when the calling thread carries a running-loop marker
    (e.g. after Playwright sync calls) the whole unit runs in a dedicated
    worker thread. In a plain synchronous thread it runs inline.
    """
    return run_orm_safely(
        lambda: _ingest_waas_jobs(
            jobs,
            company=company,
            source=source,
            run_id=run_id,
        )
    )


@transaction.atomic
def _ingest_waas_jobs(
    jobs: list[JobSighting],
    *,
    company: Company,
    source: CompanySource | None,
    run_id: str,
) -> IngestStats:
    stats = IngestStats()

    source_record = (
        company.source_records.first()
        if hasattr(company, "source_records")
        else None
    )

    ats_company = ATSCompany(
        name=company.name,
        ats_provider="workatastartup",
        ats_identifier=(
            source_record.source_record_id
            if source_record
            else str(company.pk)
        ),
        careers_url=sighting_careers_url(company),
        enabled=True,
    )

    for sighting in jobs:
        stats.jobs_seen += 1

        if (sighting.state or "visible") != "visible":
            stats.errors.append(
                f"skip:{sighting.source_job_id}:state={sighting.state}"
            )
            continue

        try:
            # A savepoint isolates each job. A DB error rolls back this job
            # without leaving the outer batch transaction in a broken state.
            with transaction.atomic():
                normalized = _sighting_to_normalized(sighting, company)
                discovered, job_created = upsert_job(
                    normalized,
                    ats_company,
                    run_id=run_id,
                )

                opportunity, opportunity_created = _upsert_opportunity(
                    company,
                    sighting,
                )

                reference = None
                if sighting.source_job_id:
                    reference = JobSourceReference.objects.filter(
                        opportunity=opportunity,
                        provider="workatastartup",
                        external_job_id=sighting.source_job_id,
                    ).first()

                if reference is None:
                    JobSourceReference.objects.update_or_create(
                        opportunity=opportunity,
                        provider="workatastartup",
                        url=sighting.url,
                        defaults={
                            "discovered_job": discovered,
                            "external_job_id": sighting.source_job_id,
                        },
                    )
                else:
                    reference.url = sighting.url
                    reference.discovered_job = discovered
                    reference.save(
                        update_fields=["url", "discovered_job", "seen_at"]
                    )

            # Count only after the per-job savepoint commits successfully.
            stats.jobs_created += int(job_created)
            stats.jobs_updated += int(not job_created)
            stats.opportunities_created += int(opportunity_created)
            stats.opportunities_updated += int(not opportunity_created)
            stats.references_written += 1

        except Exception as exc:  # one bad job must not stop the batch
            logger.exception(
                "[company_intel] failed to ingest job %s",
                sighting.source_job_id,
            )
            stats.errors.append(
                f"ingest:{sighting.source_job_id}:{exc}"
            )

    if source is not None and stats.jobs_seen:
        CompanySignal.objects.create(
            company=company,
            source=source,
            kind="visible_jobs",
            value={"count": stats.jobs_seen},
            confidence="reported",
        )

    return stats


def sighting_careers_url(company: Company) -> str:
    """Return the YC source profile URL used by the current ATS adapter.

    Note: this is the existing source-record URL behaviour. It should only be
    changed after confirming what the ATSCompany.careers_url consumer expects.
    """
    record = (
        company.source_records.first()
        if hasattr(company, "source_records")
        else None
    )
    return record.profile_url if record else ""


def mark_stale_opportunities(
    *,
    company: Company,
    seen_fingerprints: set[str],
) -> int:
    """Expire active opportunities absent from a *complete* refresh.

    The caller is responsible for invoking this only after a complete,
    successful refresh. In particular, never pass an empty set merely because
    discovery failed or returned a partial result.
    """
    return run_orm_safely(
        lambda: _mark_stale_opportunities(
            company=company,
            seen_fingerprints=seen_fingerprints,
        )
    )


def _mark_stale_opportunities(
    *,
    company: Company,
    seen_fingerprints: set[str],
) -> int:
    stale = CompanyJobOpportunity.objects.filter(
        company=company,
        status=CompanyJobOpportunity.Status.ACTIVE,
    ).exclude(fingerprint__in=seen_fingerprints)

    return stale.update(
        status=CompanyJobOpportunity.Status.EXPIRED,
        expired_at=timezone.now(),
    )
