#!/usr/bin/env python3
"""Live Wellfound REAL application submitter (sends applications).

Real-submit contract (fail-closed):
  - Requires --confirm-submit AND (interactive ENTER confirmation showing
    the exact job + exact answers, unless --no-pause is also given with
    the flag — the flag alone is the explicit human authorization).
  - Submits ONLY when: job eligible live, form is Wellfound-hosted AND
    dialog-scoped, every REQUIRED field filled + read-back verified,
    LLM provider available for open-ended fields, no login/challenge wall.
  - Anything ambiguous -> abort WITHOUT clicking submit.
  - No LinkedIn outreach, no other sites. Max --max-jobs (default 1).
  - Every submission attempt is logged with request evidence and a
    screenshot; state persisted to applied_jobs_tracking + DiscoveredJob.

Usage:
    python scripts/wellfound_live_apply.py --auto-pick --llm mistral --confirm-submit
    python scripts/wellfound_live_apply.py --job-url https://wellfound.com/jobs/... --confirm-submit
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "jobagent_django.settings")

import django  # noqa: E402

django.setup()

from dotenv import load_dotenv  # noqa: E402

load_dotenv()

from apps.wellfound_dom.company_linkedin import (
    discover_company_linkedin,
    CompanyLinkedinRegistry,
)


def _load_dryrun():
    path = ROOT / "scripts" / "wellfound_live_dryrun.py"
    spec = importlib.util.spec_from_file_location("wellfound_live_dryrun", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["wellfound_live_dryrun"] = mod
    spec.loader.exec_module(mod)
    return mod


DR = _load_dryrun()


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--job-url", default=None)
    p.add_argument("--job-id", default=None)
    p.add_argument("--auto-pick", action="store_true")
    p.add_argument("--visible", action="store_true", default=True)
    p.add_argument("--headless", action="store_true")
    p.add_argument("--model", default=None)
    p.add_argument(
        "--llm",
        choices=("auto", "mistral", "openrouter", "opencode"),
        default="mistral",
    )
    p.add_argument("--openrouter-model", default=None)
    p.add_argument("--opencode-model", default=None)
    p.add_argument("--no-pause", action="store_true")
    p.add_argument("--keep-open", action="store_true", default=True)
    # MANDATORY: --profile-dir is removed. All browser operations use the
    # mandatory Chrome profile configured via JOBAGENT_BROWSER_USER_DATA_DIR
    # and JOBAGENT_BROWSER_PROFILE_DIRECTORY.
    p.add_argument(
        "--max-jobs",
        type=int,
        default=1,
        help="Cap on real submission attempts/clicks this run (default 1). "
        "Independent of --limit: selection may shortlist more candidates, "
        "but at most --max-jobs submissions are ever clicked.",
    )
    p.add_argument(
        "--limit",
        type=int,
        default=12,
        help="How many eligible DB candidates to shortlist (selection only, "
        "default 12). The DB scope is paginated so --limit 300 reaches up "
        "to 300 suitable jobs when they exist; --max-jobs still caps clicks.",
    )
    p.add_argument(
        "--confirm-submit",
        action="store_true",
        help="REQUIRED explicit authorization to click submit.",
    )
    return p.parse_args()


SUCCESS_TEXTS = (
    "application sent",
    "application has been sent",
    "application submitted",
    "successfully applied",
    "you've applied",
    "you applied",
    "applied successfully",
    "we'll be in touch",
    "thank you for applying",
)


def _form_success_visible(page) -> str | None:
    try:
        body = (page.locator("body").inner_text(timeout=4000) or "").lower()
    except Exception:
        return None
    for text in SUCCESS_TEXTS:
        if text in body:
            return text
    return None


def _dialog_open(page) -> bool:
    try:
        dlg = page.locator("[role='dialog']").first
        return bool(dlg.count() and dlg.is_visible())
    except Exception:
        return False


def decide_submission_outcome(
    clicked: bool, success_text: str | None, dialog_open: bool
) -> tuple[str, str, bool]:
    """Map click + confirmation evidence to (status, outcome, verified).

    - A click is NOT proof; a network request is NOT proof.
    - ``confirmed`` (status ``applied``) requires visible success text.
    - ``unknown`` (``submit_unknown``) = clicked, no confirmation yet.
    - ``failed`` (``submit_failed``) = click itself did not happen.
    """
    if success_text:
        return "applied", "confirmed", True
    if clicked:
        return "submit_unknown", "unknown", False
    return "submit_failed", "failed", False


try:  # Playwright is optional for unit-test imports of this module.
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
except Exception:  # pragma: no cover - fallback twins preserve isinstance logic

    class PlaywrightError(Exception):
        """Fallback when Playwright is unavailable (unit-test imports)."""

    class PlaywrightTimeoutError(PlaywrightError):
        """Fallback timeout twin (mirrors playwright's subclassing)."""


#: Per-candidate navigation retry budget for transient timeout failures
#: (e.g. DNS blips). Identity mismatches, disabled buttons, and unexpected
#: errors are never retried.
MAX_NAV_RETRIES = 1

#: Consecutive unexpected (non-Playwright) failures before the whole batch
#: aborts. That pattern indicates a global code/DB/driver problem, not one
#: bad page; expected Playwright errors never count toward it.
MAX_CONSECUTIVE_UNEXPECTED = 3


def classify_candidate_error(exc: BaseException) -> tuple[str, bool, bool]:
    """Map a per-candidate exception to (reason_code, retryable, unexpected).

    - Playwright timeouts are expected + transient -> retryable once.
    - Other Playwright errors are expected but deterministic -> skip.
    - Anything else is unexpected -> traceback-logged, abort-policy counted.
    """
    if isinstance(exc, PlaywrightTimeoutError):
        return ("navigation_timeout", True, False)
    if isinstance(exc, PlaywrightError):
        return ("playwright_error", False, False)
    return (f"unexpected_{type(exc).__name__}", False, True)


def should_abort_batch(consecutive_unexpected: int) -> bool:
    """True when unexpected failures indicate a global integrity problem."""
    return consecutive_unexpected >= MAX_CONSECUTIVE_UNEXPECTED


def save_candidate_diagnostics(
    page, outdir: Path, tag: str, extra: dict | None = None
) -> dict:
    """Best-effort screenshot + URL snapshot for a skipped candidate.

    Never raises. ``extra`` carries sanitized reason/identity context only
    (no secrets; job pages are public).
    """
    out: dict = {"screenshot": "", "snapshot": "", "url": ""}
    safe_tag = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(tag))[:60] or "candidate"
    try:
        out["url"] = getattr(page, "url", "") or ""
    except Exception:
        pass
    try:
        shot = outdir / f"live_apply_{safe_tag}.png"
        page.screenshot(path=str(shot))
        out["screenshot"] = str(shot)
    except Exception:
        pass
    try:
        snap = outdir / f"live_apply_{safe_tag}.json"
        snap.write_text(
            json.dumps(
                {
                    "tag": safe_tag,
                    "url": out["url"],
                    "extra": extra or {},
                    "saved_at": datetime.now(timezone.utc).isoformat(),
                },
                indent=2,
            )[:20000],
            encoding="utf-8",
        )
        out["snapshot"] = str(snap)
    except Exception:
        pass
    return out


def summarize_batch(results: list[dict], *, shortlisted: int = 0) -> dict:
    """Aggregate independent selection/submission counters for the run log.

    Every count is derived, never fabricated: identity/context exclusions
    come from recorded per-candidate reasons, submission outcomes from the
    verified click+confirmation evidence.
    """
    def _has(reason: str, *needles: str) -> bool:
        r = str(reason or "")
        return any(n in r for n in needles)

    summary = {
        "shortlisted": shortlisted if shortlisted else len(results),
        "visited": 0,
        "forms_discovered": 0,
        "blocked_by_answer_validation": 0,
        "submission_attempts": 0,
        "confirmed": 0,
        "unknown": 0,
        "failures": 0,
        "excluded_identity_or_context": 0,
        "exclusion_reasons": {},
    }
    for r in results:
        reason = str(r.get("reason") or "")
        if r.get("submitted") or r.get("outcome") in (
            "confirmed",
            "unknown",
            "failed",
        ):
            summary["visited"] += 1
        elif reason and not _has(reason, "navigation", "playwright_error"):
            # Navigation-level skips never reached the page; everything
            # else was visited and then excluded for a recorded reason.
            summary["visited"] += 1
        if _has(reason, "identity_mismatch", "context_rejected"):
            summary["excluded_identity_or_context"] += 1
        if _has(reason, "gate_blocked", "required_unresolved",
                 "final_validation_failed", "llm_unavailable_for_open_ended"):
            summary["blocked_by_answer_validation"] += 1
        if r.get("outcome") == "confirmed":
            summary["confirmed"] += 1
            summary["submission_attempts"] += 1
        elif r.get("outcome") == "unknown":
            summary["unknown"] += 1
            summary["submission_attempts"] += 1
        elif r.get("outcome") == "failed":
            summary["failures"] += 1
            summary["submission_attempts"] += 1
        elif r.get("submitted"):
            summary["submission_attempts"] += 1
        if r.get("answers"):
            summary["forms_discovered"] += 1
        if reason:
            bucket = summary["exclusion_reasons"]
            bucket[reason[:120]] = bucket.get(reason[:120], 0) + 1
    return summary


def log_batch_summary(summary: dict, selection_stats: dict | None = None) -> None:
    """Print the independent run counters (selection vs submission)."""
    sel = selection_stats or {}
    print("\n[live-apply] === run counts (selection vs submission) ===")
    if sel:
        print(
            "  selection: total_in_scope=%(total_in_scope)s fetched=%(fetched_from_db)s "
            "excluded_applied_or_duplicate=%(excluded_applied_or_duplicate)s "
            "excluded_by_filter=%(excluded_by_filter)s shortlisted=%(shortlisted)s" % {
                k: sel.get(k, "?") for k in (
                    "total_in_scope", "fetched_from_db",
                    "excluded_applied_or_duplicate", "excluded_by_filter",
                    "shortlisted",
                )
            }
        )
        reasons = sel.get("filter_reasons") or {}
        for reason, count in sorted(reasons.items(), key=lambda kv: -kv[1])[:10]:
            print(f"    - {count:4d}x {str(reason)[:140]}")
    print(
        f"  batch: shortlisted={summary.get('shortlisted')} "
        f"visited={summary.get('visited')} "
        f"forms_discovered={summary.get('forms_discovered')} "
        f"blocked_by_answer_validation={summary.get('blocked_by_answer_validation')} "
        f"excluded_identity_or_context={summary.get('excluded_identity_or_context')}"
    )
    print(
        f"  submissions: attempts={summary.get('submission_attempts')} "
        f"confirmed={summary.get('confirmed')} "
        f"unknown={summary.get('unknown')} failures={summary.get('failures')}"
    )


def submit_application(page, outdir: Path, net: dict) -> dict:
    """Click the submit control once. Never retries the click."""
    for label in (
        "Send application",
        "Send Application",
        "Submit Application",
        "Submit",
    ):
        try:
            el = page.locator(f"button:has-text('{label}')").first
            if el.count() and el.is_visible():
                print(f"[live-apply] clicking '{label}' ONCE (real submission)...")
                net["submit_click_at"] = datetime.now(timezone.utc).isoformat()
                el.click(timeout=8000)
                page.wait_for_timeout(4000)
                try:
                    page.screenshot(path=str(outdir / "live_apply_after_submit.png"))
                except Exception:
                    pass
                return {"clicked": True, "label": label}
        except Exception as exc:
            return {
                "clicked": False,
                "label": label,
                "error": f"{type(exc).__name__}: {exc}",
            }
    return {"clicked": False, "label": "", "error": "no submit control visible"}


def main() -> int:
    args = parse_args()
    if not args.confirm_submit:
        print("[live-apply] REFUSED: --confirm-submit is required for real submission.")
        print("  Re-run with --confirm-submit to authorize clicking submit.")
        return 2

    headed = args.visible and not args.headless
    if headed and not os.environ.get("DISPLAY"):
        print(
            "[live-apply] no DISPLAY; running headless (real pages, screenshots kept)."
        )
        headed = False

    print("=== 1. LLM connectivity (mistral only, production) ===")
    llm, llm_name = DR.select_llm(args)
    provider = llm.get("provider")
    print(f"  provider={llm_name} ok={llm.get('ok')} model={llm.get('model')}")
    if llm_name != "mistral":
        print(
            f"[live-apply] REFUSED: production path requires Mistral; "
            f"resolved provider={llm_name}. Re-run with --llm mistral."
        )
        return 2
    if not llm.get("ok") or provider is None:
        print("[live-apply] REFUSED: Mistral unavailable; no fallback permitted.")
        return 2
    try:
        from apps.wellfound_dom.llm_policy import require_mistral_provider

        require_mistral_provider(provider)
    except Exception as exc:
        print(f"[live-apply] REFUSED: {exc}")
        return 2

    print("\n=== 2. Job selection ===")
    print(f"  (--limit={args.limit} selection cap; --max-jobs={args.max_jobs} submit-click cap)")
    selection_stats: dict = {}
    if args.job_url or args.job_id:
        candidates = [DR.pick_job(args.job_url, args.job_id)]
    else:
        try:
            picked = DR.list_candidate_jobs(
                limit=args.limit, return_stats=True
            )
            if isinstance(picked, tuple):
                candidates, selection_stats = picked
            else:
                candidates = picked
        except TypeError:
            # Back-compat with monkeypatched fakes in tests.
            candidates = DR.list_candidate_jobs(limit=args.limit)
    print(f"  shortlisted {len(candidates)} candidate(s)")

    print(
        "\n=== 3. Launch browser (REAL SUBMIT ARMED, max_jobs=%d) ===" % args.max_jobs
    )
    print(f"  headed={headed} (session reused, never wiped; MANDATORY Chrome profile)")
    # Use mandatory browser context
    context_manager = DR.mandatory_browser_context(headless=not headed)
    context = context_manager.__enter__()
    page = context.pages[0] if context.pages else context.new_page()
    # Passive observer: records traffic, NEVER aborts (submission must go through).
    net: dict = {"seen": 0, "posts": [], "submit_click_at": ""}

    def _observer(route):
        try:
            req = route.request
            net["seen"] += 1
            if req.method.upper() in ("POST", "PUT", "PATCH"):
                url = (req.url or "").lower()
                if any(
                    h in url for h in ("wellfound.com", "greenhouse", "lever", "ashby")
                ):
                    entry = f"{req.method} {req.url[:200]}"
                    if len(net["posts"]) < 50:
                        net["posts"].append(entry)
            route.continue_()
        except Exception:
            try:
                route.continue_()
            except Exception:
                pass

    if not DR.install_submission_guard(context, _observer):
        print("[live-apply] ABORT: network observer could not be installed.")
        return 5
    print("[live-apply] network observer installed (passive: records, never blocks).")

    from apps.wellfound_dom.guardrails import evaluate_job_fit
    from apps.wellfound_dom.answer_generator import (
        classify_question,
        generate_answer,
        validate_answer_gate,
        build_answer_request,
    )
    from apps.wellfound_dom.job_context import (
        build_job_context,
        check_context_quality,
    )

    outdir = Path("data/wellfound_runs")
    outdir.mkdir(parents=True, exist_ok=True)
    submitted = 0
    results: list[dict] = []

    try:
        consecutive_unexpected = 0
        for i, cand in enumerate(candidates):
            if submitted >= args.max_jobs:
                break
            if should_abort_batch(consecutive_unexpected):
                print(
                    "[live-apply] ABORT batch: "
                    f"{consecutive_unexpected} consecutive unexpected errors "
                    "(global safety/integrity failure suspected)."
                )
                break
            print(
                f"\n--- candidate {i + 1}/{len(candidates)}: "
                f"{cand.get('title')!r} @ {cand.get('company')!r} ---"
            )
            # --- navigation + live verification: expected Playwright errors
            # --- are per-candidate skips (one retry for timeouts); unexpected
            # --- errors are traceback-logged and abort-policy counted.
            job = None
            marker = None
            nav_attempt = 0
            while True:
                try:
                    job, marker = DR.visit_and_verify(page, dict(cand))
                    break
                except Exception as exc:
                    reason, retryable, unexpected = classify_candidate_error(exc)
                    if unexpected:
                        print(
                            "[live-apply] UNEXPECTED navigation error for "
                            f"{cand.get('canonical_url')}:"
                        )
                        print(traceback.format_exc(limit=5))
                    else:
                        print(
                            "[live-apply] navigation skipped "
                            f"({reason}) for {cand.get('canonical_url')}: "
                            f"{type(exc).__name__}: {exc}"
                        )
                    if retryable and nav_attempt < MAX_NAV_RETRIES:
                        nav_attempt += 1
                        print(
                            "[live-apply] retrying navigation "
                            f"(attempt {nav_attempt + 1})..."
                        )
                        continue
                    save_candidate_diagnostics(
                        page,
                        outdir,
                        f"nav_{i}",
                        {"reason": reason, "candidate_url": cand.get("canonical_url")},
                    )
                    results.append(
                        {
                            "url": cand.get("canonical_url"),
                            "submitted": False,
                            "reason": reason,
                        }
                    )
                    job = None
                    if unexpected:
                        consecutive_unexpected += 1
                    else:
                        consecutive_unexpected = 0
                    break
            if job is None:
                continue
            # --- job-identity integrity: stale record / wrong URL / wrong
            # --- role must never reach eligibility, form fill, or submission.
            ident = job.get("_identity") if isinstance(job, dict) else None
            if not isinstance(ident, dict) or not ident.get("ok", False):
                ident_reason = (
                    ident.get("reason", "identity_unverified")
                    if isinstance(ident, dict)
                    else "identity_unverified"
                )
                print(
                    f"[live-apply] ABORT candidate: identity_mismatch:"
                    f"{ident_reason}; no submit."
                )
                save_candidate_diagnostics(
                    page,
                    outdir,
                    f"identity_{i}",
                    {
                        "reason": f"identity_mismatch:{ident_reason}",
                        "identity": ident if isinstance(ident, dict) else {},
                    },
                )
                results.append(
                    {
                        "url": cand.get("canonical_url"),
                        "submitted": False,
                        "reason": f"identity_mismatch:{ident_reason}",
                        "identity": ident if isinstance(ident, dict) else {},
                    }
                )
                consecutive_unexpected = 0
                continue
            if marker:
                print(f"[live-apply] ABORT candidate: wall ({marker}); no submit.")
                results.append(
                    {
                        "url": cand.get("canonical_url"),
                        "submitted": False,
                        "reason": f"wall:{marker}",
                    }
                )
                consecutive_unexpected = 0
                continue
            # Canonical context: JD section only, with quality diagnostics.
            # Uncertain contexts never auto-submit (upstream-cause fix).
            ctx = build_job_context(
                canonical_url=job.get("canonical_url", ""),
                job_id=str(job.get("external_job_id") or job.get("db_id") or ""),
                title=job.get("title", ""),
                company=job.get("company", ""),
                jd_text=job.get("description", ""),
                location=job.get("location", ""),
                extraction_scope=f"live:{(job.get('_identity') or {}).get('jd_scope', 'unknown')}",
            )
            verdict, diags = check_context_quality(ctx)
            for d in diags:
                print(f"  context {d['severity']}:{d['code']}:{d['detail'][:160]}")
            if verdict == "REJECT":
                print(
                    "[live-apply] ABORT candidate: contaminated/uncertain "
                    "job context; no submit."
                )
                results.append(
                    {
                        "url": job.get("canonical_url"),
                        "submitted": False,
                        "reason": f"context_rejected:{[d['code'] for d in diags]}",
                    }
                )
                consecutive_unexpected = 0
                continue
            job["_context"] = ctx
            job["description"] = ctx.description  # canonical JD, not page text
            dec = evaluate_job_fit(job, ctx.description, allow_partial=True)
            print(
                f"  fit: eligible={dec.eligible} score={dec.score_total} reasons={dec.reasons}"
            )
            DR._log_fit_evidence(dec)
            if not dec.eligible:
                results.append(
                    {
                        "url": job.get("canonical_url"),
                        "submitted": False,
                        "reason": f"ineligible:{dec.reasons}",
                    }
                )
                consecutive_unexpected = 0
                continue

            # --- application-form discovery: expected Playwright errors skip
            # --- the candidate; a disabled Apply button is recorded (never
            # --- force-clicked); unexpected errors follow the abort policy.
            try:
                form = DR.open_application_form(page, outdir)
            except Exception as exc:
                reason, _retryable, unexpected = classify_candidate_error(exc)
                if unexpected:
                    print(
                        "[live-apply] UNEXPECTED form-discovery error for "
                        f"{job.get('canonical_url')}:"
                    )
                    print(traceback.format_exc(limit=5))
                else:
                    print(
                        "[live-apply] form discovery skipped "
                        f"({reason}) for {job.get('canonical_url')}: "
                        f"{type(exc).__name__}: {exc}"
                    )
                save_candidate_diagnostics(
                    page,
                    outdir,
                    f"form_{i}",
                    {
                        "reason": f"form_error:{reason}",
                        "candidate_url": job.get("canonical_url"),
                    },
                )
                results.append(
                    {
                        "url": job.get("canonical_url"),
                        "submitted": False,
                        "reason": f"form_error:{reason}",
                    }
                )
                if unexpected:
                    consecutive_unexpected += 1
                else:
                    consecutive_unexpected = 0
                continue
            print(f"  form outcome: {form['kind']} — {form['note']}")
            # --- record company LinkedIn discovery at first form fill ---
            # Collect from Wellfound company-profile links and the job URL.
            # Do not block application flow; discover best-effort and persist.
            registry = CompanyLinkedinRegistry()
            discovery = discover_company_linkedin(
                company_name=job.get("company") or "",
                wellfound_html="",
                wellfound_company_url=job.get("canonical_url") or "",
                search_fn=None,
            )
            # Persist initial record regardless of outcome.
            if discovery["linkedin_company_url"] or (
                discovery["linkedin_discovery_status"] == "not_found"
            ):
                registry.record_form_filled(
                    company_name=job.get("company") or "",
                    job_title=job.get("title") or "",
                    job_id=f"wellfound:{job.get('external_job_id') or job.get('db_id') or ''}",
                    wellfound_company_url=job.get("canonical_url") or "",
                )
                # Upgrade if found.
                registry.set_linkedin(
                    company_name=job.get("company") or "",
                    linkedin_url=discovery["linkedin_company_url"],
                    source_url=discovery["linkedin_source_url"],
                    confidence=discovery["linkedin_confidence"],
                    notes=discovery["discovery_notes"],
                    discovery_status=discovery["linkedin_discovery_status"],
                )
            print(
                f"  LinkedIn discovery: {discovery['linkedin_discovery_status']} "
                f"(confidence={discovery['linkedin_confidence']})"
            )
            if form["kind"] == "disabled":
                save_candidate_diagnostics(
                    page,
                    outdir,
                    f"disabled_{i}",
                    {
                        "reason": "apply_button_disabled",
                        "candidate_url": job.get("canonical_url"),
                        "note": form.get("note", ""),
                    },
                )
                results.append(
                    {
                        "url": job.get("canonical_url"),
                        "submitted": False,
                        "reason": "apply_button_disabled",
                        "note": form.get("note", ""),
                    }
                )
                consecutive_unexpected = 0
                continue
            if (
                form["kind"] != "form"
                or not form.get("fields")
                or not form.get("form_scoped")
            ):
                results.append(
                    {
                        "url": job.get("canonical_url"),
                        "submitted": False,
                        "reason": f"no_fillable_dialog_form:{form['kind']}:{form['note']}",
                    }
                )
                consecutive_unexpected = 0
                continue

            profile = json.loads(
                Path("config/profile.json").read_text(encoding="utf-8")
            )
            resume_path = Path(profile.get("resume_path") or "config/resume.pdf")
            fields = form["fields"]
            filled, unresolved, answers_log = [], [], []
            gate_stats = {"pass": 0, "review": 0, "reject": 0}
            for f in fields:
                q = f["question"]
                cat = classify_question(q)
                try:
                    res = generate_answer(
                        q,
                        job,
                        char_limit=1000,
                        llm_provider=provider,
                        mistral_only=True,
                    )
                except Exception as exc:
                    print(
                        f"    ! generator error for {q!r}: {type(exc).__name__}: {exc}"
                    )
                    res = None
                answer = (getattr(res, "answer", "") or "").strip()
                source = getattr(res, "source", "unresolved")
                gate = getattr(res, "gate", "") or (
                    res.validation.get("gate")
                    if res is not None
                    and isinstance(getattr(res, "validation", None), dict)
                    else ""
                )
                gate_codes = (
                    res.validation.get("gate_codes", [])
                    if res is not None
                    and isinstance(getattr(res, "validation", None), dict)
                    else []
                )
                generator = getattr(res, "generator", "") or (
                    res.validation.get("generator")
                    if res is not None
                    and isinstance(getattr(res, "validation", None), dict)
                    else ""
                )
                if gate == "PASS":
                    gate_stats["pass"] += 1
                elif gate == "REVIEW_REQUIRED":
                    gate_stats["review"] += 1
                else:
                    gate_stats["reject"] += 1
                if not answer or gate != "PASS":
                    reason = (
                        "no grounded evidence"
                        if not answer
                        else f"gate_{gate}:{gate_codes}"
                    )
                    unresolved.append(
                        {"question": q, "category": cat, "reason": reason}
                    )
                    answers_log.append(
                        {
                            "question": q,
                            "category": cat,
                            "answer": "",
                            "source": "unresolved",
                            "gate": gate or "REJECT",
                            "gate_codes": gate_codes,
                            "generator": generator,
                        }
                    )
                    print(
                        f"    ! blocked (gate={gate or 'REJECT'}): {q[:80]!r} {gate_codes}"
                    )
                    continue
                # Independent re-validation immediately before filling.
                req = build_answer_request(q, job, 1000)
                gv, gcodes = validate_answer_gate(answer, req)
                if gv != "PASS":
                    unresolved.append(
                        {
                            "question": q,
                            "category": cat,
                            "reason": f"prefill_gate_{gv}:{gcodes}",
                        }
                    )
                    answers_log.append(
                        {
                            "question": q,
                            "category": cat,
                            "answer": "",
                            "source": "unresolved",
                            "gate": gv,
                            "gate_codes": gcodes,
                            "generator": generator,
                        }
                    )
                    print(f"    ! blocked prefill (gate={gv}): {q[:80]!r} {gcodes}")
                    continue
                answers_log.append(
                    {
                        "question": q,
                        "category": cat,
                        "answer": answer,
                        "source": source,
                        "gate": gate,
                        "gate_codes": gate_codes,
                        "generator": generator,
                        "provider": getattr(res, "provider", "mistral"),
                        "model": getattr(res, "model", ""),
                    }
                )
                ok_fill, read_back = False, ""
                try:
                    loc = None
                    if f.get("name"):
                        loc = page.locator(f"{f['tag']}[name='{f['name']}']").first
                    elif f.get("id"):
                        loc = page.locator(f"#{f['id']}").first
                    if loc is not None and loc.count() and loc.is_visible():
                        if f["tag"] == "select":
                            try:
                                loc.select_option(label=answer)
                            except Exception as exc:
                                print(f"    ! select mismatch for {q!r}: {exc}")
                                ok_fill, read_back = False, ""
                                unresolved.append(
                                    {
                                        "question": q,
                                        "category": cat,
                                        "reason": "select_option_mismatch",
                                    }
                                )
                                continue
                        elif f["type"] in ("checkbox", "radio"):
                            # Never auto-toggle: ambiguous by design.
                            print(f"    ! checkbox/radio requires review: {q[:80]!r}")
                            unresolved.append(
                                {
                                    "question": q,
                                    "category": cat,
                                    "reason": "checkbox_radio_requires_review",
                                }
                            )
                            continue
                        else:
                            loc.fill(answer[:1000])
                        page.wait_for_timeout(300)
                        try:
                            read_back = (loc.input_value(timeout=2000) or "").strip()
                        except Exception:
                            read_back = ""
                        # Strict read-back: filled value must contain the
                        # answer (not merely be non-empty / a default).
                        ok_fill = bool(read_back) and (
                            answer[:40] in read_back or read_back[:40] in answer
                        )
                        if read_back and not ok_fill:
                            print(
                                f"    ! read-back mismatch for {q[:60]!r}: "
                                f"answer={answer[:60]!r} field={read_back[:60]!r}"
                            )
                except Exception as exc:
                    print(f"    ! fill failed for {q!r}: {type(exc).__name__}")
                if f["type"] == "file":
                    try:
                        loc = page.locator("input[type='file']").first
                        if loc.count() and resume_path.exists():
                            loc.set_input_files(str(resume_path))
                            ok_fill, read_back = True, resume_path.name
                    except Exception:
                        ok_fill = False
                if ok_fill:
                    filled.append(
                        {
                            "question": q,
                            "answer": answer[:500],
                            "read_back": read_back[:200],
                        }
                    )
                    print(f"  [filled+verified] {q[:80]!r}")
                else:
                    unresolved.append(
                        {
                            "question": q,
                            "category": cat,
                            "reason": "fill_unverified_or_unsupported_type",
                        }
                    )

            required_bad = [
                u
                for u in unresolved
                if any(
                    ff.get("question") == u["question"] and ff.get("required")
                    for ff in fields
                )
            ]
            # Open-ended fields with no LLM provider cannot be grounded.
            open_ended_unresolved = [
                u
                for u in unresolved
                if u["category"] in ("company_interest", "experience", "skills")
            ]
            if required_bad:
                print(
                    f"[live-apply] ABORT candidate: {len(required_bad)} required "
                    f"field(s) unresolved; no submit."
                )
                results.append(
                    {
                        "url": job.get("canonical_url"),
                        "submitted": False,
                        "reason": f"required_unresolved:{required_bad}",
                    }
                )
                consecutive_unexpected = 0
                continue
            if gate_stats["reject"] or gate_stats["review"]:
                print(
                    f"[live-apply] ABORT candidate: validation gate "
                    f"{gate_stats}; only PASS answers may submit."
                )
                results.append(
                    {
                        "url": job.get("canonical_url"),
                        "submitted": False,
                        "reason": f"gate_blocked:{gate_stats}",
                    }
                )
                consecutive_unexpected = 0
                continue
            if provider is None and open_ended_unresolved:
                print(
                    "[live-apply] ABORT candidate: LLM unavailable for open-ended "
                    "fields; no submit."
                )
                results.append(
                    {
                        "url": job.get("canonical_url"),
                        "submitted": False,
                        "reason": "llm_unavailable_for_open_ended",
                    }
                )
                consecutive_unexpected = 0
                continue
            # Final application-level validation: every logged answer present
            # must carry gate PASS (defense in depth before the click).
            if any(a.get("answer") and a.get("gate") != "PASS" for a in answers_log):
                bad = [
                    a["question"][:60]
                    for a in answers_log
                    if a.get("answer") and a.get("gate") != "PASS"
                ]
                print(f"[live-apply] ABORT candidate: final validation failed: {bad}.")
                results.append(
                    {
                        "url": job.get("canonical_url"),
                        "submitted": False,
                        "reason": "final_validation_failed",
                    }
                )
                consecutive_unexpected = 0
                continue

            print("\n=== CONFIRMATION (exact submission payload) ===")
            print(f"  Job: {job['title']} @ {job['company']} ({job['canonical_url']})")
            for a in answers_log:
                print(f"  Q: {a['question'][:100]}")
                print(f"  A: {a['answer'][:500]}")
            if not args.no_pause:
                try:
                    resp = input(
                        "  Type SUBMIT to click submit, anything else aborts: "
                    )
                except EOFError:
                    resp = ""
                if resp.strip() != "SUBMIT":
                    print("[live-apply] aborted by operator; no submit.")
                    results.append(
                        {
                            "url": job.get("canonical_url"),
                            "submitted": False,
                            "reason": "operator_aborted",
                        }
                    )
                    consecutive_unexpected = 0
                    continue

            outcome = submit_application(page, outdir, net)
            print(f"  submit click: {outcome}")
            page.wait_for_timeout(6000)
            success_text = _form_success_visible(page)
            dialog_still_open = _dialog_open(page)
            try:
                page.screenshot(path=str(outdir / "live_apply_result.png"))
            except Exception:
                pass
            submission_posts = [
                e
                for e in net["posts"]
                if any(p in e.lower() for p in ("apply", "application"))
            ]
            # Accurate outcome semantics:
            # - click is NOT proof; request is NOT proof.
            # - confirmed = success text present.
            # - unknown = clicked but no confirmation (timeout/nav/close).
            # - failed = click itself failed.
            clicked = bool(outcome.get("clicked"))
            record_status, outcome_label, verified = decide_submission_outcome(
                clicked, success_text, dialog_still_open
            )
            print(
                f"  success_text={success_text!r} dialog_open={dialog_still_open} "
                f"submission_posts={len(submission_posts)} outcome={outcome_label}"
            )
            for e in submission_posts[:10]:
                print(f"    POST: {e}")

            job_id = f"wellfound:{job.get('external_job_id') or job.get('db_id') or job['canonical_url']}"
            try:
                from apps.applications.sqlite_logger import SQLiteAppliedJobsLogger

                SQLiteAppliedJobsLogger().record(
                    job_id=job_id,
                    title=job.get("title") or "",
                    company=job.get("company") or "",
                    status=record_status,
                    note=json.dumps(
                        {
                            "answers": answers_log,
                            "submit": outcome,
                            "outcome": outcome_label,
                            "success_text": success_text,
                        }
                    )[:4000],
                    application_type="wellfound",
                    application_url=job.get("canonical_url") or "",
                    location=job.get("location") or "",
                    remote=True,
                )
                print(f"  applied_jobs_tracking: {job_id} -> {record_status}")
            except Exception as exc:
                print(f"  applied-log warning: {type(exc).__name__}: {exc}")
            if job.get("db_id"):
                try:
                    import sqlite3 as _sq

                    conn = _sq.connect("data/jobagent.db", timeout=20)
                    try:
                        cur = conn.execute(
                            "SELECT source_metadata FROM discovered_jobs WHERE id = ?",
                            (job["db_id"],),
                        )
                        prow = cur.fetchone()
                        base = {}
                        if prow and prow[0]:
                            try:
                                base = json.loads(prow[0])
                            except Exception:
                                base = {}
                        base.update(
                            {
                                "live_apply": True,
                                "apply_status": record_status,
                                "apply_success_text": success_text,
                                "apply_executed_at": datetime.now(
                                    timezone.utc
                                ).isoformat(),
                            }
                        )
                        conn.execute(
                            "UPDATE discovered_jobs SET source_metadata = ? WHERE id = ?",
                            (json.dumps(base), job["db_id"]),
                        )
                        conn.commit()
                    finally:
                        conn.close()
                    print(f"  discovered_jobs[{job['db_id']}] metadata updated.")
                except Exception as exc:
                    print(f"  db metadata warning: {type(exc).__name__}: {exc}")
            results.append(
                {
                    "url": job.get("canonical_url"),
                    "submitted": outcome["clicked"],
                    "verified": verified,
                    "status": record_status,
                    "outcome": outcome_label,
                    "success_text": success_text,
                    "submit": outcome,
                    "submission_posts": submission_posts[:10],
                    "answers": answers_log,
                    "context": {
                        "scope": ctx.extraction_scope,
                        "confidence": ctx.confidence,
                        "completeness": ctx.completeness,
                        "warnings": ctx.warnings,
                    },
                }
            )
            if outcome["clicked"]:
                submitted += 1
            consecutive_unexpected = 0

        confirmed = sum(1 for r in results if r.get("outcome") == "confirmed")
        unknown = sum(1 for r in results if r.get("outcome") == "unknown")
        failed = sum(1 for r in results if r.get("outcome") == "failed")
        batch_summary = summarize_batch(results, shortlisted=len(candidates))
        log_batch_summary(batch_summary, selection_stats)
        import uuid as _uuid

        run_id = f"live-apply-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{_uuid.uuid4().hex[:6]}"
        rpath = (
            outdir
            / f"live_apply_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.json"
        )
        rpath.write_text(
            json.dumps(
                {
                    "run_id": run_id,
                    "mode": "live_submit",
                    "results": results,
                    "llm": llm_name,
                    "llm_model": llm.get("model"),
                    "submitted": submitted,
                    "confirmed": confirmed,
                    "unknown": unknown,
                    "failed": failed,
                    "selection": selection_stats,
                    "batch": batch_summary,
                    "limits": {"limit": args.limit, "max_jobs": args.max_jobs},
                    "executed_at": datetime.now(timezone.utc).isoformat(),
                },
                indent=2,
            )[:200000],
            encoding="utf-8",
        )
        print(f"\n[live-apply] report: {rpath}")
        print(f"[live-apply] real submissions clicked: {submitted}")
        return 0
    finally:
        if args.keep_open and args.no_pause:
            print("[live-apply] browser left open (close manually).")
        else:
            try:
                context_manager.__exit__(None, None, None)
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
