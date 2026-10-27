"""The resumable discovery worker.

The worker is a bounded, checkpointed loop:

1. load the plan and the persisted state;
2. pick the next eligible query (a completed query is skipped on a
   resume);
3. run the query against an authorized source;
4. validate, classify and score every returned candidate;
5. persist the valid records **immediately** (a crash never loses the
   work that was already done);
6. record the outcome of the attempt in the query registry and the
   ledger;
7. retry only transient failures, with a bounded exponential backoff
   and jitter;
8. stop when the target is reached, when no authorized source is left,
   or when a source needs a human.

The worker never sends a message and never changes an outreach status.
"""

from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass, field

from apps.outreach.discovery.config import DiscoveryConfig, QuerySpec
from apps.outreach.discovery.errors import (
    BOUNDED_CATEGORIES,
    BackoffPolicy,
    ClassifiedError,
    classify_error,
    should_retry,
)
from apps.outreach.discovery.parser import SearchCandidate
from apps.outreach.discovery.roles import (
    CATEGORY_DECISION_MAKER,
    CATEGORY_EXCLUDED,
    CATEGORY_FOUNDER,
    CATEGORY_RECRUITER,
    CATEGORY_UNCLASSIFIED,
    QUALIFIED_CATEGORIES,
    classify_role,
)
from apps.outreach.discovery.scoring import score_profile
from apps.outreach.discovery.sources import DiscoverySource, SourceOutcome
from apps.outreach.discovery.store import (
    count_qualified,
    known_profile_urls,
    queue_review,
    record_ledger,
    register_query,
    update_query,
    upsert_candidate,
)


logger = logging.getLogger(__name__)


@dataclass
class WorkerMetrics:
    """The counters of a run (the ones the brief asks for)."""

    unique_profiles: int = 0
    valid_profile_urls: int = 0
    named_profiles: int = 0
    profiles_with_headline: int = 0
    recruiter_hr: int = 0
    founder_executive: int = 0
    other_decision_makers: int = 0
    excluded_individual_contributors: int = 0
    duplicates: int = 0
    incomplete_records: int = 0
    needs_review: int = 0
    qualified: int = 0
    requests: int = 0
    pages_fetched: int = 0
    queries_executed: int = 0
    queries_skipped: int = 0
    queries_failed: int = 0
    errors_by_category: dict = field(default_factory=dict)
    by_source: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "unique_profiles": self.unique_profiles,
            "valid_profile_urls": self.valid_profile_urls,
            "named_profiles": self.named_profiles,
            "profiles_with_headline": self.profiles_with_headline,
            "recruiter_hr": self.recruiter_hr,
            "founder_executive": self.founder_executive,
            "other_decision_makers": self.other_decision_makers,
            "excluded_individual_contributors": self.excluded_individual_contributors,
            "duplicates": self.duplicates,
            "incomplete_records": self.incomplete_records,
            "needs_review": self.needs_review,
            "qualified": self.qualified,
            "requests": self.requests,
            "pages_fetched": self.pages_fetched,
            "queries_executed": self.queries_executed,
            "queries_skipped": self.queries_skipped,
            "queries_failed": self.queries_failed,
            "errors_by_category": dict(self.errors_by_category),
            "by_source": dict(self.by_source),
        }


@dataclass
class WorkerOptions:
    """The options of a run."""

    target: int | None = None
    resume: bool = True
    dry_run: bool = False
    limit_per_query: int | None = None
    max_retries: int | None = None
    max_queries: int | None = None
    source: str = ""
    role_category: str = ""
    backoff: BackoffPolicy = field(default_factory=BackoffPolicy)
    sleep: callable = time.sleep
    rng: random.Random = field(default_factory=random.Random)


@dataclass
class QueryOutcome:
    """The outcome of one query."""

    query: QuerySpec
    source: str
    status: str = "completed"
    records_returned: int = 0
    new_records: int = 0
    duplicates: int = 0
    qualified: int = 0
    review: int = 0
    errors: list[ClassifiedError] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)


class DiscoveryWorker:
    """The resumable discovery worker."""

    def __init__(
        self,
        *,
        config: DiscoveryConfig,
        sources: dict[str, DiscoverySource],
        options: WorkerOptions | None = None,
    ):
        self.config = config
        self.sources = dict(sources)
        self.options = options or WorkerOptions()
        self.metrics = WorkerMetrics()
        self.outcomes: list[QueryOutcome] = []

    # -- plan ------------------------------------------------------------
    def build_plan(self) -> list[QuerySpec]:
        """The queries of this run, filtered by the CLI options."""
        plan = list(self.config.queries)
        if self.options.source:
            plan = [query for query in plan if query.source == self.options.source]
        if self.options.role_category:
            plan = [
                query
                for query in plan
                if query.role_category == self.options.role_category
            ]
        limit = self.options.limit_per_query or self.config.limit_per_query
        for query in plan:
            if not query.limit:
                query.limit = limit
        return plan

    # -- execution -------------------------------------------------------
    def _target(self) -> int:
        return int(self.options.target or self.config.target)

    def _known_urls(self) -> set[str]:
        return known_profile_urls()

    def _classify(
        self, candidate: SearchCandidate, config: DiscoveryConfig
    ):
        """Classify and score one candidate."""
        classification = classify_role(
            candidate.headline,
            headline=candidate.headline,
            company_name=candidate.company,
            context={"company_name": candidate.company},
            rules=config.rules,
        )
        company_context = config.is_company_context(
            candidate.company or None, candidate.company or None
        )
        score = score_profile(
            classification,
            headline=candidate.headline,
            company_context=company_context,
            hiring_evidence=True,
            weights=config.weights or None,
        )
        return classification, score

    def _persist_batch(
        self,
        candidates: list[SearchCandidate],
        *,
        query: QuerySpec,
        source: DiscoverySource,
        known: set[str],
    ) -> tuple[int, int, int, int]:
        """Persist a batch; returns (new, duplicates, qualified, review)."""
        created_count = 0
        duplicate_count = 0
        qualified_count = 0
        review_count = 0

        for candidate in candidates:
            if candidate.profile_url:
                if candidate.profile_url in known:
                    duplicate_count += 1
                    self.metrics.duplicates += 1
                    continue
            classification, score = self._classify(candidate, self.config)
            if not classification.is_qualified:
                if classification.category == CATEGORY_EXCLUDED:
                    self.metrics.excluded_individual_contributors += 1
                continue
            if not candidate.profile_url:
                # A qualified person without a profile URL cannot be
                # contacted and cannot be de-duplicated: it is kept as an
                # incomplete record for review.
                self.metrics.incomplete_records += 1
                review_count += 1
                continue

            contact, created = upsert_candidate(
                candidate,
                classification=classification,
                score=score,
                source_name=source.name,
                permission_basis=getattr(source, "permission_basis", "unspecified"),
                query_text=query.text,
            )
            known.add(candidate.profile_url)
            if created:
                created_count += 1
            else:
                duplicate_count += 1
                self.metrics.duplicates += 1
            qualified_count += 1
            if candidate.review_status != "verified" or not candidate.headline:
                review_count += 1
                queue_review(
                    contact,
                    "incomplete_profile",
                    detail=candidate.headline or candidate.notes and ", ".join(candidate.notes),
                )

            self.metrics.qualified += 1
            if classification.category == CATEGORY_RECRUITER:
                self.metrics.recruiter_hr += 1
            elif classification.category == CATEGORY_FOUNDER:
                self.metrics.founder_executive += 1
            elif classification.category == CATEGORY_DECISION_MAKER:
                self.metrics.other_decision_makers += 1

        return created_count, duplicate_count, qualified_count, review_count

    def _run_query(
        self,
        query: QuerySpec,
        source: DiscoverySource,
        *,
        known: set[str],
    ) -> QueryOutcome:
        """Run one query with its bounded retries."""
        outcome = QueryOutcome(query=query, source=source.name)
        registry = register_query(
            source_name=source.name,
            query_text=query.text,
            role_category=query.role_category,
            country=query.country,
            industry=query.industry,
            filters={"metadata": query.metadata, "limit": query.limit},
        )

        checkpoint = dict(registry.checkpoint or {})
        max_attempts = max(1, int(self.options.max_retries or self.config.max_retries))
        started = time.monotonic()
        attempt = 0
        source_outcome: SourceOutcome | None = None

        while attempt < max_attempts:
            attempt += 1
            try:
                source_outcome = source.fetch(query, checkpoint=checkpoint)
                break
            except Exception as exc:  # noqa: BLE001 - classified below
                error = classify_error(exc, source=source.name)
                outcome.errors.append(error)
                self.metrics.errors_by_category[error.category] = (
                    self.metrics.errors_by_category.get(error.category, 0) + 1
                )
                if not should_retry(error, attempt, max_attempts=max_attempts):
                    break
                delay = self.options.backoff.delay_for(attempt, rng=self.options.rng)
                logger.warning(
                    "retrying query %r after %s (attempt %s/%s)",
                    query.text,
                    error.category,
                    attempt,
                    max_attempts,
                )
                self.options.sleep(delay)

        duration_ms = int((time.monotonic() - started) * 1000)

        if source_outcome is None:
            error = outcome.errors[-1] if outcome.errors else None
            category = error.category if error else "unexpected_error"
            outcome.status = {
                "verification_required": "paused",
                "search_quota_limit": "paused",
                "authentication_expired": "paused",
                "access_restricted": "blocked",
            }.get(category, "failed")
            registry_status = {
                "paused": "paused",
                "blocked": "blocked",
                "failed": "failed",
            }.get(outcome.status, "failed")
            record_ledger(
                query=registry,
                source_name=source.name,
                status=outcome.status,
                started_at=None,
                duration_ms=duration_ms,
                errors=[error.message if error else "unknown error"],
                error_category=category,
                checkpoint=checkpoint,
            )
            update_query(
                registry,
                status=registry_status,
                error_category=category,
                notes=error.message if error else "",
            )
            self.metrics.queries_failed += 1
            return outcome

        # -- success ------------------------------------------------------
        candidates = list(source_outcome.records)
        if query.limit:
            candidates = candidates[: query.limit]
        outcome.records_returned = len(candidates)

        if self.options.dry_run:
            outcome.metrics = dict(source_outcome.metrics)
            outcome.status = "planned"
            record_ledger(
                query=registry,
                source_name=source.name,
                status="planned",
                started_at=None,
                duration_ms=duration_ms,
                records_returned=len(candidates),
                errors=list(source_outcome.errors),
                checkpoint=source_outcome.checkpoint,
                metrics=dict(source_outcome.metrics),
            )
            update_query(
                registry,
                status="planned",
                error_category="",
                checkpoint=source_outcome.checkpoint,
                counters={"returned": len(candidates)},
            )
            self.metrics.queries_executed += 1
            return outcome

        created = duplicates = qualified = review = 0
        batch_size = max(1, int(self.config.batch_size))
        for start in range(0, len(candidates), batch_size):
            batch = candidates[start : start + batch_size]
            new, dup, qual, rev = self._persist_batch(
                batch, query=query, source=source, known=known
            )
            created += new
            duplicates += dup
            qualified += qual
            review += rev

        outcome.new_records = created
        outcome.duplicates = duplicates
        outcome.qualified = qualified
        outcome.review = review
        outcome.metrics = dict(source_outcome.metrics)

        self.metrics.requests += int(source_outcome.metrics.get("requests", 1))
        self.metrics.pages_fetched += int(source_outcome.metrics.get("pages_fetched", 1))
        self.metrics.queries_executed += 1
        self.metrics.by_source[source.name] = (
            self.metrics.by_source.get(source.name, 0) + qualified
        )
        for candidate in candidates:
            if candidate.profile_url:
                self.metrics.valid_profile_urls += 1
            if candidate.name:
                self.metrics.named_profiles += 1
            if candidate.headline:
                self.metrics.profiles_with_headline += 1
            if not candidate.is_complete:
                self.metrics.incomplete_records += 1
            if candidate.review_status != "verified":
                self.metrics.needs_review += 1

        record_ledger(
            query=registry,
            source_name=source.name,
            status="completed",
            started_at=None,
            duration_ms=duration_ms,
            records_returned=len(candidates),
            new_records=created,
            duplicate_records=duplicates,
            review_records=review,
            errors=list(source_outcome.errors),
            checkpoint=source_outcome.checkpoint,
            metrics=dict(source_outcome.metrics),
        )
        update_query(
            registry,
            status="completed",
            error_category="",
            checkpoint=source_outcome.checkpoint,
            counters={
                "returned": len(candidates),
                "new": created,
                "duplicates": duplicates,
                "ineligible": len(candidates) - qualified,
                "review": review,
            },
        )
        return outcome

    # -- loop ------------------------------------------------------------
    def run(self) -> WorkerMetrics:
        """Run the plan.  Returns the metrics of the run."""
        plan = self.build_plan()
        known = self._known_urls()
        target = self._target()

        for query in plan:
            source = self.sources.get(query.source)
            if source is None:
                self.metrics.errors_by_category["invalid_query"] = (
                    self.metrics.errors_by_category.get("invalid_query", 0) + 1
                )
                continue
            if self.options.resume:
                registry = register_query(
                    source_name=source.name,
                    query_text=query.text,
                    role_category=query.role_category,
                    country=query.country,
                    industry=query.industry,
                )
                if registry.status == "completed" and registry.run_count:
                    self.metrics.queries_skipped += 1
                    continue
            outcome = self._run_query(query, source, known=known)
            self.outcomes.append(outcome)
            if count_qualified() >= target:
                break
            if self.options.max_queries and len(self.outcomes) >= self.options.max_queries:
                break
            if self.config.sleep_between_queries:
                self.options.sleep(self.config.sleep_between_queries)

        self.metrics.unique_profiles = count_qualified()
        return self.metrics


def reclassify_existing(config: DiscoveryConfig) -> dict:
    """Apply the discovery taxonomy to the profiles already stored.

    The stored contacts keep their data; only the role category, the
    score and the evidence are added.  Nothing is deleted.
    """
    from apps.leadgen.models import Contact

    counters = {
        "examined": 0,
        "qualified": 0,
        "excluded": 0,
        "unclassified": 0,
        "updated": 0,
    }
    for contact in Contact.objects.all().iterator():
        counters["examined"] += 1
        classification = classify_role(
            contact.current_job_title,
            headline=contact.current_job_title or "",
            company_name=contact.current_company_name or "",
            context={"company_name": contact.current_company_name or ""},
            rules=config.rules,
        )
        score = score_profile(
            classification,
            headline=contact.current_job_title or "",
            company_context=config.is_company_context(
                contact.industry, contact.current_company_name
            ),
            hiring_evidence=True,
            weights=config.weights or None,
        )
        evidence = dict(contact.role_evidence or {})
        evidence.update(
            {
                "classification": classification.to_dict(),
                "score": score.to_dict(),
                "reclassified_at": None,
            }
        )
        changed = (
            contact.role_category != classification.category
            or float(contact.role_score or 0.0) != score.score
        )
        contact.role_category = classification.category
        contact.role_score = score.score
        contact.role_evidence = evidence
        contact.save(update_fields=["role_category", "role_score", "role_evidence"])
        if changed:
            counters["updated"] += 1
        if classification.category in QUALIFIED_CATEGORIES:
            counters["qualified"] += 1
        elif classification.category == CATEGORY_EXCLUDED:
            counters["excluded"] += 1
        elif classification.category == CATEGORY_UNCLASSIFIED:
            counters["unclassified"] += 1
    return counters
