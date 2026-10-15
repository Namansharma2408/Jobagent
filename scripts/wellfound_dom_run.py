#!/usr/bin/env python3
"""Standalone Wellfound DOM bulk runner (same flags as ``main.py``).

Examples::

    python scripts/wellfound_dom_run.py --listings wellfound-page.html \
        --detail wellfound-job-page.html --mode dry_run --limit 20

    python scripts/wellfound_dom_run.py --listings wellfound-page.html \
        --mode review --allow-partial --batch-size 5

Safe defaults: ``dry_run`` mode and submission disabled. ``submit``
mode requires ``providers.wellfound.autonomousSubmissionAllowed: true``
in ``config/automation.yaml`` and ``--allow-submit``.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "jobagent_django.settings")

import django  # noqa: E402

django.setup()

from apps.wellfound_dom.orchestrator import WellfoundBulkRun  # noqa: E402
from apps.wellfound_dom.pipeline import (  # noqa: E402
    build_jobs_from_files,
    generate_answers_for_jobs,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--listings", required=True, help="Saved listings HTML.")
    parser.add_argument(
        "--detail",
        action="append",
        default=[],
        help="Saved job-detail HTML (repeatable; matched by job id).",
    )
    parser.add_argument(
        "--mode",
        choices=("dry_run", "review", "submit"),
        default="dry_run",
        help="Pipeline mode (default: dry_run; submit stays gated).",
    )
    parser.add_argument("--batch-size", type=int, default=10)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--min-score", type=float, default=35.0)
    parser.add_argument("--allow-partial", action="store_true")
    parser.add_argument("--allow-submit", action="store_true")
    parser.add_argument(
        "--answers",
        action="store_true",
        help="Generate grounded answers via Mistral (needs MISTRAL_API_KEY).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not Path(args.listings).exists():
        print(f"[wellfound-dom] listings file not found: {args.listings}")
        return 2

    missing_details = [p for p in args.detail if not Path(p).exists()]
    for path in missing_details:
        print(f"[wellfound-dom] WARNING: detail file not found (ignored): {path}")
    detail_paths = [p for p in args.detail if Path(p).exists()]

    jobs, parse_stats = build_jobs_from_files(
        listings_path=args.listings,
        detail_paths=detail_paths,
        limit=args.limit,
    )

    # --- eligibility pre-filter (answers are generated for eligible jobs
    # only; the bulk run still sees every job for filtered/deferred
    # accounting). Unmatched descriptions are reported explicitly. ---
    from apps.wellfound_dom.pipeline import partition_eligible as _partition

    eligible_jobs, unmatched_ids = _partition(jobs, allow_partial=args.allow_partial)
    if unmatched_ids:
        print(f"[wellfound-dom] {len(unmatched_ids)} job(s) without a matched detail description (snippet-only):")
        for jid in unmatched_ids[:20]:
            print(f"  - {jid}")
        if len(unmatched_ids) > 20:
            print(f"  ... and {len(unmatched_ids) - 20} more")
    print(f"[wellfound-dom] eligible for answers: {len(eligible_jobs)}/{len(jobs)}")

    provider = None
    if args.answers:
        try:
            from apps.llm.mistral import MistralProvider

            provider = MistralProvider.from_env()
        except Exception as exc:
            print(f"[wellfound-dom] answers disabled: {exc}")

    answer_stats: dict[str, int] = {}
    if provider is not None:
        try:
            answer_stats = generate_answers_for_jobs(eligible_jobs, llm_provider=provider)
        except Exception as exc:
            print(f"[wellfound-dom] answer generation failed: {exc}")

    try:
        run = WellfoundBulkRun(
            mode=args.mode,
            batch_size=args.batch_size,
            min_score=args.min_score,
            allow_partial=args.allow_partial,
            allow_submit=(args.mode == "submit" and args.allow_submit),
        )
    except RuntimeError as exc:
        print(f"[wellfound-dom] {exc}")
        return 2

    result = run.run(jobs)

    summary = dict(result.get("summary", {}))
    summary["listings"] = parse_stats.get("listings", 0)
    summary["unique"] = parse_stats.get("unique", 0)
    summary["descriptions_complete"] = parse_stats.get("detail_matched", 0)
    summary["answers_generated"] = answer_stats.get("answered", 0)
    summary["answers_unresolved"] = answer_stats.get("unresolved", 0)

    print(f"\nWellfound DOM run summary ({result['mode']})")
    for key in (
        "listings",
        "unique",
        "descriptions_complete",
        "eligible",
        "filtered",
        "deferred",
        "prepared",
        "awaiting_review",
        "answers_generated",
        "answers_unresolved",
        "submitted",
        "duplicates",
        "contacts_upserted",
        "failed",
        "unknown",
    ):
        print(f"  {key}: {summary.get(key, 0)}")
    for path in result.get("files_created", []):
        print(f"  report: {path}")

    return 1 if (summary.get("failed", 0) + summary.get("unknown", 0)) else 0


if __name__ == "__main__":
    raise SystemExit(main())
