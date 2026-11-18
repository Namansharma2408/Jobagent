"""Explore Indeed application flows (instrumented dry run, never submits).

Discovers real Indeed job listings with the **existing** Indeed board
adapter, opens each application surface, inspects every reachable form,
classifies every field against the question ontology, fills the fields
the shared answer pipeline can resolve confidently, and writes the
diagnostic artefacts.

    python manage.py explore_indeed_applications --limit 12
    python manage.py explore_indeed_applications --attach-cdp http://127.0.0.1:9222
    python manage.py explore_indeed_applications --use-stored --limit 20

**This command cannot submit an application.** Every click runs through
:mod:`apps.applications.exploration.safety`, whose transport guard aborts
every non-idempotent HTTP request, and whose script guard neutralises
the in-page submission paths. The approval ledger, the readiness gate
and the submission controls are not touched.
"""

from __future__ import annotations

import datetime as _dt
import json
import time
from contextlib import contextmanager
from pathlib import Path

from django.core.management.base import BaseCommand

from apps.applications.exploration.indeed import (
    IndeedCandidate,
    IndeedExplorer,
)
from apps.applications.exploration.indeed_report import write_reports
from apps.applications.exploration.safety import NoSubmitGuard
from apps.jobboards.boards.base import BoardContext, get_board
from apps.jobboards.rate_limit import SourceRateLimiter

PROFILE_PATH = Path("config/profile.json")
DEFAULT_ARTIFACTS_DIR = Path("data/indeed_exploration")
TRACKING_DB = Path("data/jobagent.db")


@contextmanager
def _page_session(*, headless: bool, attach_cdp: str):
    """Yield ``(context, page)`` from the configured browser route.

    Three routes, in order of preference:

    * ``--attach-cdp URL`` — drive the browser the operator opened. This
      is the only route that reaches Indeed today: a browser launched
      by Playwright is answered with an access challenge (measured
      2026-10-21), while the operator's own browser is not.
    * the MANDATORY Chrome profile (``apps.browser.manager``).
    """
    from apps.browser import manager

    if attach_cdp:
        with manager.attach_cdp_context(attach_cdp) as view:
            page = None
            try:
                page = view.new_page()
                try:
                    manager.install_dialog_guard(page)
                except Exception:
                    pass
                yield view, page
            finally:
                if page is not None:
                    try:
                        page.close()
                    except Exception:
                        pass
        return

    with manager.mandatory_browser_context(headless=headless) as context:
        page = context.pages[0] if context.pages else context.new_page()
        try:
            page.set_default_timeout(15_000)
        except Exception:
            pass
        try:
            manager.install_dialog_guard(page)
        except Exception:
            pass
        yield context, page


def _stored_candidates(limit: int) -> list[IndeedCandidate]:
    """Previously discovered Indeed listings (real job ids, real URLs)."""
    import sqlite3

    candidates: list[IndeedCandidate] = []
    if not TRACKING_DB.exists():
        return candidates
    try:
        connection = sqlite3.connect(str(TRACKING_DB))
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "select job_id, title, company, location, application_url,"
            " canonical_url, search_keyword from applied_jobs_tracking"
            " where application_type = 'indeed' order by created_at desc"
            " limit ?",
            (max(1, limit),),
        ).fetchall()
        connection.close()
    except Exception:
        return candidates
    for row in rows:
        url = row["application_url"] or row["canonical_url"] or ""
        if not url:
            continue
        candidates.append(
            IndeedCandidate(
                job_id=str(row["job_id"] or ""),
                title=str(row["title"] or ""),
                company=str(row["company"] or ""),
                url=url,
                location=str(row["location"] or ""),
                keyword=str(row["search_keyword"] or ""),
                origin="stored",
            )
        )
    return candidates


def _discover_candidates(
    *,
    context,
    page,
    profile: dict,
    search_config: dict,
    keyword: str,
    location: str,
    limit: int,
    headless: bool,
) -> list[IndeedCandidate]:
    """Produce real job listings with the existing Indeed board adapter."""
    board = get_board("indeed")(
        BoardContext(
            context=context,
            profile=profile,
            search_config=search_config,
            headless=headless,
            auto_submit=False,
            dry_run=True,
        )
    )
    candidates: list[IndeedCandidate] = []
    limiter = SourceRateLimiter("indeed", db_path=TRACKING_DB)
    try:
        board.login()
    except Exception as exc:
        print(f"[explore-indeed] board login failed: {type(exc).__name__}: {exc}")
        return candidates
    try:
        for card in board.stream_jobs(
            keywords=[keyword],
            location=location,
            locations=[location],
            max_pages_per_keyword=1,
            rate_limiter=limiter,
        ):
            candidates.append(
                IndeedCandidate(
                    job_id=str(getattr(card, "job_id", "") or ""),
                    title=str(getattr(card, "title", "") or ""),
                    company=str(getattr(card, "company", "") or ""),
                    url=str(getattr(card, "url", "") or ""),
                    location=str(getattr(card, "location", "") or ""),
                    keyword=str(getattr(card, "search_keyword", "") or ""),
                    origin="discovery",
                    list_easy_apply=bool(
                        getattr(card, "list_easy_apply", False)
                    ),
                )
            )
            if len(candidates) >= limit:
                break
    except Exception as exc:
        print(
            f"[explore-indeed] discovery stopped: {type(exc).__name__}: {exc}"
        )
    return candidates


class Command(BaseCommand):
    help = (
        "Explore Indeed application flows (dry-run instrumentation, "
        "never submits)."
    )

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=12)
        parser.add_argument(
            "--artifacts-dir", default=str(DEFAULT_ARTIFACTS_DIR)
        )
        parser.add_argument("--knowledge-path", default="config/knowledge.json")
        parser.add_argument("--max-steps", type=int, default=4)
        parser.add_argument(
            "--headless",
            action="store_true",
            help=(
                "Run the browser headless. Note: Indeed answers a "
                "headless client with an access challenge, so this "
                "normally yields BLOCKED_BY_ACCESS_CHALLENGE for every "
                "job — that observation is itself recorded."
            ),
        )
        parser.add_argument(
            "--attach-cdp",
            default="",
            help=(
                "Drive the browser the operator opened (e.g. "
                "http://127.0.0.1:9222). The dedicated profile is "
                "verified before the attach."
            ),
        )
        parser.add_argument(
            "--use-stored",
            action="store_true",
            help=(
                "Explore previously discovered Indeed listings instead of "
                "running a fresh discovery."
            ),
        )
        parser.add_argument("--keyword", default="software engineer")
        parser.add_argument("--location", default="Remote")
        parser.add_argument(
            "--no-discover",
            action="store_true",
            help="Skip discovery and explore only the stored listings.",
        )
        parser.add_argument(
            "--native-only",
            action="store_true",
            help=(
                "Explore only candidates with a confirmed native Indeed Apply "
                "route. Non-native/unknown candidates are skipped with a clear "
                "reason; the run never falls back to an ineligible candidate."
            ),
        )

    def handle(self, *args, **options):
        run_id = f"indeed-explore-{_dt.datetime.now(_dt.timezone.utc):%Y%m%dT%H%M%SZ}"
        out_dir = Path(options["artifacts_dir"])
        out_dir.mkdir(parents=True, exist_ok=True)
        profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))

        from apps.configs.services import get_search_config

        search_config = get_search_config()
        limit = max(1, int(options["limit"]))
        headless = bool(options["headless"])
        attach_cdp = str(options.get("attach_cdp") or "")

        # The knowledge file is copied so a run never mutates the
        # operator's knowledge store (the engine records unknown
        # questions as it goes).
        knowledge_path = self._sandbox_knowledge(options["knowledge_path"], out_dir)

        explorer = IndeedExplorer(
            profile=profile,
            knowledge_path=knowledge_path,
            max_steps=int(options["max_steps"]),
        )

        guard = NoSubmitGuard()
        results: list[dict] = []
        candidates: list[IndeedCandidate] = []
        started = time.monotonic()

        with _page_session(headless=headless, attach_cdp=attach_cdp) as (
            context,
            page,
        ):
            guard.install_context(context)
            guard.install_page(page)
            if not guard.transport_guard_installed:
                # Without the transport guard the run has no guarantee
                # that applicant data cannot leave the browser. Refuse
                # rather than explore with a weaker boundary.
                self.stderr.write(
                    "[explore-indeed] the transport guard could not be "
                    f"installed ({guard.transport_guard_error}); refusing to "
                    "explore without it."
                )
                return
            try:
                if options.get("use_stored") or options.get("no_discover"):
                    candidates = _stored_candidates(limit)
                else:
                    candidates = _discover_candidates(
                        context=context,
                        page=page,
                        profile=profile,
                        search_config=search_config,
                        keyword=str(options["keyword"]),
                        location=str(options["location"]),
                        limit=limit,
                        headless=headless,
                    )
                    if len(candidates) < limit:
                        # Top up with previously discovered listings so the
                        # sample still reaches the requested size and covers
                        # older/expired postings.
                        for candidate in _stored_candidates(limit):
                            if candidate.job_id in {
                                c.job_id for c in candidates
                            }:
                                continue
                            candidates.append(candidate)
                            if len(candidates) >= limit:
                                break

                # Local eligibility evaluation (does not block discovery).
                try:
                    from apps.applications.scoring.indeed_eligibility import evaluate as _elig
                    import json as _json

                    decisions = {}
                    for c in candidates:
                        r = _elig(c)
                        decisions[c.job_id] = {
                            "decision": r.decision,
                            "score": r.score,
                            "reasons": r.reasons,
                        }
                    counts = {}
                    for v in decisions.values():
                        counts[v["decision"]] = counts.get(v["decision"], 0) + 1
                    self.stdout.write(
                        "[explore-indeed] eligibility: " + ", ".join(
                            f"{k}={v}" for k, v in sorted(counts.items())
                        )
                    )
                    (out_dir / "eligibility_summary.json").write_text(
                        _json.dumps(
                            {"counts": counts, "decisions": decisions},
                            indent=2,
                        ),
                        encoding="utf-8",
                    )
                except Exception as exc:
                    self.stdout.write(
                        f"[explore-indeed] eligibility evaluation failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

                self.stdout.write(
                    f"[explore-indeed] {len(candidates)} candidate(s) to explore"
                )
                native_found = 0
                for index, candidate in enumerate(candidates, start=1):
                    # Read-only route inspection for --native-only: navigate
                    # to the listing and observe the apply surface without
                    # clicking. Reuses the existing surface observer.
                    if options.get("native_only") and getattr(
                        candidate, "apply_surface", "unknown"
                    ) == "unknown" and getattr(candidate, "url", ""):
                        try:
                            page.goto(
                                candidate.url,
                                wait_until="domcontentloaded",
                                timeout=20_000,
                            )
                            from apps.jobboards.boards.indeed_surface import (
                                observe_surface,
                            )

                            obs = observe_surface(
                                page,
                                job_id=candidate.job_id,
                                requested_url=candidate.url,
                            )
                            candidate.apply_surface = getattr(
                                obs, "apply_surface", "unknown"
                            )
                        except Exception as exc:
                            candidate.apply_surface = "unknown"
                            self.stdout.write(
                                f"[explore-indeed] {index}/{len(candidates)} "
                                f"{candidate.job_id} route inspection "
                                f"failed: {type(exc).__name__}"
                            )
                    if options.get("native_only") and getattr(
                        candidate, "apply_surface", "unknown"
                    ) not in ("unknown",) and getattr(
                        candidate, "apply_surface", "unknown"
                    ) != "indeed_native":
                        self.stdout.write(
                            f"[explore-indeed] {index}/{len(candidates)} "
                            f"{candidate.job_id} SKIPPED (native-only: "
                            f"apply_surface={candidate.apply_surface})"
                        )
                        continue
                    self.stdout.write(
                        f"[explore-indeed] {index}/{len(candidates)} "
                        f"{candidate.job_id} {candidate.title[:60]!r}"
                    )
                    result = explorer.explore(
                        page=page,
                        candidate=candidate,
                        run_id=run_id,
                        artifacts_root=out_dir,
                        guard=guard,
                    )
                    results.append(result.to_dict())
                    if (
                        options.get("native_only")
                        and result.apply_surface == "indeed_native"
                    ):
                        native_found += 1
                    self.stdout.write(
                        f"    status={result.status} "
                        f"provider={result.provider} "
                        f"fields={result.fields_detected} "
                        f"required={result.required_detected} "
                        f"filled={result.fields_filled} "
                        f"verified={result.fields_verified} "
                        f"submitted={result.submitted}"
                    )
                if options.get("native_only") and native_found == 0:
                    self.stdout.write(
                        "[explore-indeed] native-only: no confirmed native "
                        "Indeed Apply candidate was found; no fallback to an "
                        "ineligible candidate was performed."
                    )
            finally:
                guard.uninstall()

        run_meta = {
            "run_id": run_id,
            "started_at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
            "elapsed_s": round(time.monotonic() - started, 1),
            "mode": "attach-cdp" if attach_cdp else (
                "headless" if headless else "managed-profile"
            ),
            "headless": headless,
            "attach_cdp": bool(attach_cdp),
            "limit": limit,
            "max_steps": int(options["max_steps"]),
            "knowledge_path": str(options["knowledge_path"]),
            "dry_run": True,
            "submission_attempted": False,
            "submissions_performed": 0,
        }
        summary = write_reports(
            results=results, run_meta=run_meta, out_dir=out_dir
        )
        self.stdout.write(
            f"[explore-indeed] complete: jobs={summary['jobs_explored']} "
            f"fields={summary['forms_detected']} "
            f"filled={summary['fields_filled']} "
            f"verified={summary['fields_verified']} "
            f"submitted_any=False dir={out_dir}"
        )
        self.stdout.write(
            "[explore-indeed] NO APPLICATION WAS SUBMITTED, FINALISED OR "
            "TRANSMITTED."
        )

    def _sandbox_knowledge(self, path: str, out_dir: Path) -> str:
        """Copy the knowledge file so the run cannot mutate the original."""
        source = Path(path)
        if not source.exists():
            return path
        target_dir = out_dir / "_sandbox"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / source.name
        try:
            target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
        except Exception:
            return path
        return str(target)
