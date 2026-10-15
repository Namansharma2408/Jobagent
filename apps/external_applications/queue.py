"""Durable queue operations for external applications."""

from __future__ import annotations

import json
import re
from datetime import timedelta
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.external_applications.models import ExternalApplication

_TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "fbclid",
    "gclid",
    "ref",
    "source",
}


def normalize_url(url: str) -> str:
    """Stable deduplication key for an application URL."""
    try:
        parsed = urlparse(url.strip())
    except (ValueError, AttributeError):
        return (url or "").strip().lower()

    scheme = parsed.scheme.lower() or "https"
    host = parsed.netloc.lower()
    path = re.sub(r"/+$", "", parsed.path or "")
    query_items = [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if key.lower() not in _TRACKING_PARAMS
    ]
    query_items.sort()
    return urlunparse(
        (
            scheme,
            host,
            path,
            "",
            urlencode(query_items),
            "",
        )
    )


def enqueue_external_application(
    *,
    application_id: int | None,
    application_url: str,
    provider: str,
) -> ExternalApplication | None:
    """Insert a queue item, or return None when already present.

    Deduplicates on the normalized URL; an item that was queued,
    processed, submitted, failed, or skipped is never re-queued.
    """
    normalized = normalize_url(application_url)
    if not normalized:
        return None

    try:
        with transaction.atomic():
            obj, created = ExternalApplication.objects.get_or_create(
                normalized_url=normalized,
                defaults={
                    "application_id": application_id,
                    "application_url": application_url.strip(),
                    "provider": provider,
                    "status": ExternalApplication.Status.PENDING,
                },
            )
    except Exception:
        # A competing worker may hold the row; re-read and skip.
        obj = (
            ExternalApplication.objects.filter(
                normalized_url=normalized
            )
            .order_by("id")
            .first()
        )
        return None

    return obj if created else None


def claim_pending(
    provider: str,
    *,
    limit: int = 1,
) -> list[ExternalApplication]:
    """Atomically claim up to ``limit`` pending items for a provider.

    Increments attempts and records started_at on every claim.
    """
    now = timezone.now()
    claimable = ExternalApplication.objects.filter(
        status=ExternalApplication.Status.PENDING,
        provider=provider,
    ).filter(Q(next_retry_at__isnull=True) | Q(next_retry_at__lte=now))

    claimed: list[ExternalApplication] = []
    for candidate in claimable.order_by("created_at")[:limit]:
        updated = ExternalApplication.objects.filter(
            id=candidate.id,
            status=ExternalApplication.Status.PENDING,
        ).update(
            status=ExternalApplication.Status.PROCESSING,
            attempts=candidate.attempts + 1,
            started_at=now,
            updated_at=now,
        )
        if updated:
            candidate.refresh_from_db()
            claimed.append(candidate)

    return claimed


def mark_submitted(
    item: ExternalApplication,
    *,
    confirmation: str = "",
    extra: dict | None = None,
) -> None:
    metadata = _loads(item.metadata_json)
    metadata["confirmation"] = confirmation
    if extra:
        metadata.update(extra)
    item.metadata_json = json.dumps(metadata)
    item.status = ExternalApplication.Status.SUBMITTED
    item.error = None
    item.completed_at = timezone.now()
    item.save(
        update_fields=[
            "status",
            "error",
            "metadata_json",
            "completed_at",
            "updated_at",
        ]
    )


def mark_failed(
    item: ExternalApplication,
    *,
    error: str,
    retryable: bool,
    max_attempts: int,
    extra: dict | None = None,
) -> None:
    """Record a failure; requeue with exponential backoff while retries remain."""
    metadata = _loads(item.metadata_json)
    if extra:
        metadata.update(extra)
    item.metadata_json = json.dumps(metadata)
    item.error = error[:2000]

    if retryable and item.attempts < max_attempts:
        backoff = timedelta(seconds=min(2 ** item.attempts, 300))
        item.status = ExternalApplication.Status.PENDING
        item.next_retry_at = timezone.now() + backoff
    else:
        item.status = ExternalApplication.Status.FAILED
        item.next_retry_at = None
        item.completed_at = timezone.now()

    item.save(
        update_fields=[
            "status",
            "error",
            "metadata_json",
            "next_retry_at",
            "completed_at",
            "updated_at",
        ]
    )


def mark_skipped(item: ExternalApplication, *, reason: str) -> None:
    item.status = ExternalApplication.Status.SKIPPED
    item.error = reason[:2000]
    item.completed_at = timezone.now()
    item.save(
        update_fields=[
            "status",
            "error",
            "completed_at",
            "updated_at",
        ]
    )


def _loads(value: str | None) -> dict:
    if not value:
        return {}
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return {}
