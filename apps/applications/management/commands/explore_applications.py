"""Explore live ATS application flows (instrumented dry-run, never submits).

Claims QUEUED jobs one at a time, explores the application page with
:class:`ApplicationExplorer`, releases the claim back to QUEUED, and
continues past per-flow failures::

    python manage.py explore_applications --provider greenhouse --limit 10
    python manage.py explore_applications --limit 10  # all providers

Discovery filter experiments (dry-run only)::

    python manage.py explore_applications --filter-experiments
"""

from __future__ import annotations

import datetime as _dt
import json
import time
from pathlib import Path

from django.core.management.base import BaseCommand

from apps.applications.exploration.aggregate import (
    control_gaps,
    load_fields,
    load_questions,
    load_results,
    ontology_gaps,
    provider_comparison,
)
from apps.applications.exploration.artifacts import write_json
from apps.applications.exploration.runner import ApplicationExplorer
from apps.applications.exploration.selection import select_diverse
from apps.applications.worker import build_worker_id
from apps.discovery import queue as discovery_queue
from apps.discovery.models import DiscoveredJob
from apps.pacing.state_machine import ApplicationState

PROFILE_PATH = Path("config/profile.json")
BROWSER_PROFILE_DIR = "data/browser_profile"

FILTER_EXPERIMENTS = [
    {"name": "keyword_engineer", "query": "software engineer"},
    {"name": "keyword_engineer_remote", "query": "software engineer", "remote": True},
    {"name": "keyword_engineer_onsite", "query": "software engineer", "remote": False},
    {"name": "location_usa", "query": "engineer", "locations": ["United States"]},
    {"name": "country_uk", "query": "engineer", "countries": ["United Kingdom"]},
    {"name": "employment_fulltime", "query": "engineer",
     "employment_types": ["FullTime"]},
    {"name": "department_eng", "query": "", "departments": ["Engineering"]},
    {"name": "max_results_25", "query": "engineer", "max_results": 25},
]


def _main_profile_page_factory(*, headless: bool = True):
    from contextlib import contextmanager

    from playwright.sync_api import sync_playwright

    @contextmanager
    def _session():
        pw = sync_playwright().start()
        try:
            ctx = pw.chromium.launch_persistent_context(
                user_data_dir=BROWSER_PROFILE_DIR,
                headless=headless,
                viewport={"width": 1440, "height": 1000},
            )
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            try:
                page.set_default_timeout(15000)
            except Exception:
                pass
            yield page
            try:
                page.close()
            except Exception:
                pass
            ctx.close()
        finally:
            pw.stop()

    return _session


class Command(BaseCommand):
    help = "Explore ATS application flows (dry-run instrumentation, never submits)."

    def add_arguments(self, parser):
        parser.add_argument("--provider", default=None)
        parser.add_argument("--limit", type=int, default=10)
        parser.add_argument("--job-ids", default="",
                            help="Comma-separated job ids to explore "
                            "(overrides --limit selection; useful for resume).")
        parser.add_argument("--max-steps", type=int, default=3)
        parser.add_argument("--artifacts-dir", default="data/application_exploration")
        parser.add_argument("--headless", action="store_true", default=True)
        parser.add_argument("--filter-experiments", action="store_true")
        parser.add_argument("--knowledge-path", default="config/knowledge.json")

    def handle(self, *args, **options):
        self._job_ids = options.get("job_ids", "")
        root = Path(options["artifacts_dir"])
        stamp = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        run_root = root / stamp
        run_root.mkdir(parents=True, exist_ok=True)
        run_id = f"explore-{stamp}"

        if options["filter_experiments"]:
            self._run_filter_experiments(run_root)
            return

        providers = ([options["provider"]] if options["provider"]
                     else ["greenhouse", "lever", "ashby"])
        profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
        all_results: list[dict] = []
        for provider in providers:
            results = self._explore_provider(
                provider, limit=options["limit"], run_id=run_id,
                run_root=run_root, profile=profile,
                knowledge_path=options["knowledge_path"],
                max_steps=options["max_steps"], headless=options["headless"])
            all_results.extend(results)

        summary = {
            "run_id": run_id,
            "providers": providers,
            "flows": len(all_results),
            "comparison": provider_comparison(all_results),
            "submitted_any": any(r.get("submitted") for r in all_results),
        }
        write_json(run_root / "summary.json", summary)
        self.stdout.write(
            f"exploration complete: flows={len(all_results)} "
            f"dir={run_root} submitted_any={summary['submitted_any']}")

    # -- filter experiments -----------------------------------------
    def _run_filter_experiments(self, run_root: Path) -> None:
        from apps.discovery.sources.engine import DiscoveryEngine
        from apps.discovery.sources.search import SearchRequest

        engine = DiscoveryEngine()
        rows: list[dict] = []
        for provider in ("greenhouse", "lever", "ashby"):
            for spec in FILTER_EXPERIMENTS:
                search = SearchRequest(
                    query=spec.get("query", ""),
                    locations=tuple(spec.get("locations", ())),
                    countries=tuple(spec.get("countries", ())),
                    remote=spec.get("remote"),
                    employment_types=tuple(spec.get("employment_types", ())),
                    departments=tuple(spec.get("departments", ())),
                    max_results=spec.get("max_results"),
                )
                started = time.monotonic()
                try:
                    _run, report = engine.execute(search, provider=provider,
                                                  dry_run=True)
                    sources = report.get("sources", [])
                    rows.append({
                        "provider": provider, "experiment": spec["name"],
                        "request": spec,
                        "sources": len(sources),
                        "found": sum(o.get("jobs_found", 0) for o in sources),
                        "matched": sum(o.get("jobs_matched", 0) for o in sources),
                        "would_persist": sum(
                            o.get("jobs_would_persist", 0) for o in sources),
                        "errors": [o.get("error", "")[:200] for o in sources
                                   if o.get("status") == "failed"],
                        "elapsed_s": round(time.monotonic() - started, 1),
                    })
                except Exception as exc:
                    rows.append({"provider": provider,
                                 "experiment": spec["name"], "request": spec,
                                 "error": f"{type(exc).__name__}: {exc}"[:300]})
        write_json(run_root / "filter_experiments.json", rows)
        for row in rows:
            self.stdout.write(
                f"[{row['provider']}] {row['experiment']}: "
                f"found={row.get('found')} matched={row.get('matched')} "
                f"would_persist={row.get('would_persist')} "
                f"errors={len(row.get('errors', []))}")

    # -- provider exploration ----------------------------------------
    def _explore_provider(self, provider: str, *, limit: int, run_id: str,
                          run_root: Path, profile: dict, knowledge_path: str,
                          max_steps: int, headless: bool) -> list[dict]:
        jobs = list(DiscoveredJob.objects.filter(
            provider=provider,
            status=ApplicationState.QUEUED.value,
        ).exclude(application_url__isnull=True).exclude(application_url=""))
        if not jobs:
            jobs = list(DiscoveredJob.objects.filter(
                provider=provider,
                status=ApplicationState.QUEUED.value)[:0])
        job_ids_opt = getattr(self, "_job_ids", "")
        if job_ids_opt:
            wanted = [int(p) for p in str(job_ids_opt).split(",") if p.strip().isdigit()]
            by_id = {j.pk: j for j in jobs}
            selected = [by_id[i] for i in wanted if i in by_id]
        else:
            selected = select_diverse(jobs, limit=limit)
        (run_root / provider).mkdir(parents=True, exist_ok=True)
        write_json(run_root / provider / "selection.json", [
            {"job_id": j.pk, "company": j.company, "title": j.title,
             "application_url": (j.application_url or j.canonical_url)[:500],
             "score": j.score} for j in selected])
        self.stdout.write(
            f"[{provider}] selected {len(selected)}/{len(jobs)} QUEUED jobs")

        explorer = ApplicationExplorer(
            profile=profile, knowledge_path=knowledge_path,
            max_passes=2, max_steps=max_steps)
        worker_id = build_worker_id()
        results: list[dict] = []
        for job in selected:
            claimed = discovery_queue.claim_specific(job.pk, worker_id)
            if claimed is None:
                results.append({"provider": provider, "job_id": job.pk,
                                "failure": "CLAIM_FAILED", "submitted": False})
                continue
            try:
                flow = explorer.explore(
                    job=claimed, run_id=run_id, artifacts_root=run_root,
                    page_factory=_main_profile_page_factory(headless=headless))
            except Exception as exc:  # belt-and-braces: never stop the run
                flow = None
                self.stdout.write(
                    f"[{provider}] job={job.pk} explorer crashed: "
                    f"{type(exc).__name__}: {exc}")
            finally:
                try:
                    discovery_queue.release(
                        job.pk, status=ApplicationState.QUEUED.value,
                        claimed_by=worker_id)
                except Exception as exc:
                    self.stdout.write(
                        f"[{provider}] job={job.pk} release failed: {exc}")
            if flow is not None:
                results.append(flow.to_dict())
                self.stdout.write(
                    f"[{provider}] job={job.pk} failure={flow.failure} "
                    f"fields={flow.fields_detected} filled={flow.fields_filled} "
                    f"stage={flow.stage} submitted={flow.submitted}")
        write_json(run_root / provider / "run.json", results)

        # Per-provider comparison + question/field rollups (evidence-backed).
        questions = load_questions(run_root / provider)
        fields = load_fields(run_root / provider)
        write_json(run_root / provider / "summary.json", {
            "provider": provider,
            "flows": len(results),
            "comparison": provider_comparison(results),
            "ontology_gaps": ontology_gaps(questions),
            "control_gaps": control_gaps(fields),
        })
        all_q = load_questions(run_root)
        all_f = load_fields(run_root)
        write_json(run_root / "summary.json", {
            "run_id": run_id, "flows": len(load_results(run_root)),
        })
        return results
