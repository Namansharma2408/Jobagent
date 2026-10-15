"""Discovery pipeline: search -> fetch -> normalize -> dedup -> filter ->
score -> persist. Never applies to jobs."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from django.db import IntegrityError, transaction

from apps.core.config import settings
from apps.discovery.filtering import FilterConfig, evaluate_filters
from apps.discovery.identity import canonicalize_url, content_hash
from apps.discovery.models import (
    DiscoveredJob,
    DiscoveryRun,
    JobDiscoverySource,
    JobSnapshot,
)
from apps.pacing.state_machine import ApplicationState
from apps.discovery.scoring import score_job

logger = logging.getLogger(__name__)


def run_discovery(
    *,
    plan,
    providers: dict,
    filter_config: FilterConfig | None = None,
    threshold: float | None = None,
) -> DiscoveryRun:
    filter_config = filter_config or FilterConfig()
    threshold = settings.ready_score_threshold if threshold is None else threshold
    run = DiscoveryRun.objects.create(run_id=uuid.uuid4().hex[:12])

    for query in plan:
        provider = providers.get(query.provider)
        if provider is None:
            run.failures += 1
            run.save(update_fields=["failures"])
            logger.warning("Unknown provider %s in search plan", query.provider)
            continue

        run.query = " | ".join(query.keywords) or run.query
        run.provider = query.provider
        run.searches_attempted += 1
        run.save(update_fields=["searches_attempted", "query", "provider"])

        try:
            candidates = provider.search(query)
        except Exception as exc:
            run.failures += 1
            run.save(update_fields=["failures"])
            logger.warning("discovery search failed for %s: %s", query.provider, exc)
            continue

        for candidate in candidates:
            run.candidates += 1
            canonical = canonicalize_url(candidate.url)

            # Cheap duplicate check by provider+url before fetching.
            existing = DiscoveredJob.objects.filter(
                provider=query.provider, canonical_url=canonical
            ).first()
            if existing is not None:
                run.duplicates += 1
                run.save(update_fields=["duplicates", "candidates"])
                JobDiscoverySource.objects.get_or_create(
                    job=existing,
                    run_id=run.run_id,
                    provider=query.provider,
                    query=",".join(query.keywords),
                )
                continue

            try:
                raw = provider.fetch_job(candidate)
            except Exception as exc:
                run.failures += 1
                run.save(update_fields=["failures", "candidates"])
                logger.warning("fetch failed for %s: %s", canonical, exc)
                continue

            normalized = provider.normalize(raw)
            normalized.canonical_url = canonicalize_url(normalized.canonical_url)

            try:
                with transaction.atomic():
                    job, created = DiscoveredJob.objects.get_or_create(
                        provider=query.provider,
                        canonical_url=normalized.canonical_url,
                        defaults=dict(
                            external_job_id=normalized.external_job_id,
                            title=normalized.title,
                            company=normalized.company,
                            description=normalized.description,
                            location=normalized.location,
                            remote=normalized.remote,
                            employment_type=normalized.employment_type,
                            salary_min=normalized.salary_min,
                            salary_max=normalized.salary_max,
                            currency=normalized.currency,
                            skills=normalized.skills or [],
                            application_url=normalized.application_url,
                            application_provider=normalized.application_provider,
                            source_metadata=normalized.source_metadata or {},
                            content_hash=content_hash(normalized.description),
                            parser_version=normalized.parser_version,
                            status=ApplicationState.DISCOVERED.value,
                        ),
                    )
                    if not created:
                        job.last_seen_at = datetime.now(timezone.utc)
                        job.content_hash = content_hash(normalized.description)
                        job.save(update_fields=["last_seen_at", "content_hash"])
                        run.duplicates += 1
                    else:
                        run.unique_jobs += 1

                    JobSnapshot.objects.create(
                        job=job,
                        raw_title=raw.title,
                        raw_company=raw.company,
                        raw_description=raw.description,
                        raw_location=raw.location,
                        raw_url=raw.url,
                        raw_metadata=raw.metadata or {},
                        source_timestamp=datetime.now(timezone.utc),
                        parser_version=normalized.parser_version,
                    )
                    JobDiscoverySource.objects.create(
                        job=job,
                        run_id=run.run_id,
                        provider=query.provider,
                        query=",".join(query.keywords),
                    )
            except IntegrityError:
                run.failures += 1
                run.save(update_fields=["failures"])
                continue

            if run.duplicates:
                run.save(update_fields=["duplicates"])

            filter_result = evaluate_filters(normalized, filter_config)
            if not filter_result.accepted:
                DiscoveredJob.objects.filter(pk=job.pk).update(
                    status=ApplicationState.FILTERED.value
                )
                run.filtered += 1
                run.save(update_fields=["filtered"])
                continue

            scored = score_job(
                normalized, keywords=query.keywords, threshold=threshold
            )
            new_status = (
                ApplicationState.QUEUED.value
                if scored.meets_threshold
                else ApplicationState.DISCOVERED.value
            )
            DiscoveredJob.objects.filter(pk=job.pk).update(
                score=scored.total, status=new_status
            )
            if scored.meets_threshold:
                run.ready += 1
                run.save(update_fields=["ready"])

    run.status = "COMPLETED"
    run.finished_at = datetime.now(timezone.utc)
    run.save()
    return run
