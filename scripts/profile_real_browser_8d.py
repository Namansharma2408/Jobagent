"""Phase 8D — real-browser performance profiling (measurement only).

Uses the ACTUAL Playwright browser (persistent profile in
data/browser_profile), the EXISTING LinkedIn session, and REAL LinkedIn
Easy Apply pages. Dry-run safe: fills are performed by the existing
DynamicFormRunner (same as production dry-run) but Submit is NEVER
clicked. Review/Next may be clicked only with --allow-advance (never
Submit), mirroring the existing safe dry-run flow.

Observational only: no resolver/validation/submit/CAPTCHA behavior is
changed. All PII-safe: field question text, answers, prompts, and
responses are never logged or stored.

Output:
  logs/phase8d_real_browser_<run_id>.json   (machine-readable)
  logs/phase8d_real_browser_<run_id>.md     (human-readable)

Usage:
  venv/bin/python scripts/profile_real_browser_8d.py --limit 15
  venv/bin/python scripts/profile_real_browser_8d.py --limit 5 --headed --allow-advance
"""

from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("PERFORMANCE_DEBUG", "0")

from playwright.sync_api import sync_playwright  # noqa: E402

from apps.applications.timing import create_timing_context  # noqa: E402
from apps.forms.dynamic import DynamicFormRunner  # noqa: E402
from apps.forms import scanner as scanner_mod  # noqa: E402
from apps.forms.resolver import FormResolver  # noqa: E402
from apps.knowledge.store import KnowledgeStore  # noqa: E402


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------

def ms(sec: float) -> int:
    return int(sec * 1000)


def now() -> float:
    return time.perf_counter()


def stats_list(values: list[float]) -> dict:
    vals = sorted(float(v) for v in values)
    n = len(vals)
    if n == 0:
        return {"n": 0}
    out: dict = {
        "n": n,
        "mean": statistics.fmean(vals),
        "median": statistics.median(vals),
        "min": min(vals),
        "max": max(vals),
    }
    if n >= 2:
        out["stdev"] = statistics.pstdev(vals)
    if n >= 5:
        qs = statistics.quantiles(vals, n=100)
        out["p95"] = qs[94]
    return out


def form_size_bucket(n: int) -> str:
    if n <= 5:
        return "1-5"
    if n <= 10:
        return "6-10"
    if n <= 20:
        return "11-20"
    if n <= 50:
        return "21-50"
    return "50+"


class SleepTracker:
    """Count page.wait_for_timeout time without changing behavior."""

    def __init__(self) -> None:
        self.count = 0
        self.total_ms = 0
        self.events: list[dict] = []
        self._orig = None

    def install(self, page, ctx=None, label="app") -> None:
        orig = page.wait_for_timeout
        self._orig = orig
        tracker = self

        def wrapped(timeout_ms=None):
            t0 = now()
            try:
                return orig(timeout_ms)
            finally:
                spent = ms(now() - t0)
                tracker.count += 1
                tracker.total_ms += spent
                tracker.events.append(
                    {"label": label, "requested_ms": timeout_ms, "spent_ms": spent}
                )

        page.wait_for_timeout = wrapped  # type: ignore[method-assign]

    def uninstall(self, page) -> None:
        if self._orig is not None:
            try:
                page.wait_for_timeout = self._orig  # type: ignore[method-assign]
            except Exception:
                pass
            self._orig = None


def safe_body_len(page, timeout=3000) -> int:
    try:
        return len(page.locator("body").inner_text(timeout=timeout) or "")
    except Exception:
        return -1


def detect_security(page) -> tuple[bool, int]:
    from apps.applications.easy_apply import security_check

    t0 = now()
    try:
        hit = bool(security_check(page))
    except Exception:
        hit = False
    return hit, ms(now() - t0)


# ----------------------------------------------------------------------
# Per-application profiling
# ----------------------------------------------------------------------

def profile_application(page, job, profile, run_id, app_seq, args, sleep: SleepTracker) -> dict:
    from apps.applications.easy_apply import (
        detect_application_state,
        find_next_button,
        find_review_button,
        find_submit_button,
        get_open_dialog,
        open_easy_apply,
    )

    job_id = str(getattr(job, "job_id", ""))
    company = str(getattr(job, "company", "") or "")[:60]
    app_id = f"A{app_seq:03d}"
    ctx = create_timing_context(run_id=run_id, app_id=app_id, job_id=job_id, company=company)

    rec: dict = {
        "marker": "REAL_BROWSER",
        "run_id": run_id,
        "application_id": app_id,
        "job_id": job_id,
        "company": company,
        "title": str(getattr(job, "title", "") or "")[:80],
        "url": str(getattr(job, "url", "") or ""),
        "timeline": {},
        "stages": {},
        "counters": {},
        "form": {},
        "fields": [],
        "transitions": {},
        "confirmation": {},
        "sleeps": {},
        "browser_ops": {},
        "status": "started",
        "stop_reason": "",
    }
    sleep_base_count = sleep.count
    sleep_base_ms = sleep.total_ms
    t_app0 = now()

    def stage(name: str, t0: float, extra: dict | None = None) -> None:
        spent = ms(now() - t0)
        rec["timeline"][name] = spent
        if extra:
            rec["timeline"][name + "_detail"] = extra

    # ---- navigation -------------------------------------------------
    t0 = now()
    nav_detail: dict = {}
    try:
        g0 = now()
        page.goto(job.url, wait_until="commit", timeout=30_000)
        nav_detail["goto_ms"] = ms(now() - g0)
        w0 = now()
        page.wait_for_timeout(1500)
        nav_detail["post_wait_ms"] = ms(now() - w0)
        nav_detail["body_chars"] = safe_body_len(page)
        nav_detail["final_url_host"] = (page.url or "")[:120]
    except Exception as exc:
        stage("navigation", t0)
        rec["status"] = "failed"
        rec["stop_reason"] = f"navigation failure: {type(exc).__name__}"
        rec["timeline"]["application_total_ms"] = ms(now() - t_app0)
        return rec
    stage("navigation", t0, nav_detail)
    rec["stages"]["navigation_ms"] = rec["timeline"]["navigation"]

    # ---- security ---------------------------------------------------
    t0 = now()
    sec_hit, sec_ms = detect_security(page)
    stage("security_check", t0, {"hit": sec_hit, "check_ms": sec_ms})
    if sec_hit:
        rec["status"] = "checkpoint"
        rec["stop_reason"] = "security challenge detected; skipped safely"
        rec["timeline"]["application_total_ms"] = ms(now() - t_app0)
        return rec

    # ---- application open -------------------------------------------
    t0 = now()
    open_detail: dict = {}
    try:
        o0 = now()
        result = open_easy_apply(page)
        open_detail["open_easy_apply_ms"] = ms(now() - o0)
        open_detail["found"] = bool(result.found)
        open_detail["opened"] = bool(result.opened)
        open_detail["state"] = str(result.state)
    except Exception as exc:
        stage("application_open", t0)
        rec["status"] = "failed"
        rec["stop_reason"] = f"open error: {type(exc).__name__}"
        rec["timeline"]["application_total_ms"] = ms(now() - t_app0)
        return rec
    stage("application_open", t0, open_detail)
    rec["stages"]["application_open_ms"] = rec["timeline"]["application_open"]
    if not open_detail.get("opened"):
        rec["status"] = "skipped"
        rec["stop_reason"] = f"easy apply not opened: {open_detail.get('state')}"
        rec["timeline"]["application_total_ms"] = ms(now() - t_app0)
        _snapshot_counters(rec, ctx, sleep, sleep_base_count, sleep_base_ms)
        return rec

    # ---- form (runner with timing) -----------------------------------
    t0 = now()
    form_detail: dict = {}
    runner = DynamicFormRunner(
        profile=profile,
        knowledge_path="config/knowledge.json",
        ollama_model=os.getenv("OLLAMA_MODEL", "gpt-oss:20b"),
        max_passes=5,
    )
    try:
        run_result = runner.run(page, timing_ctx=ctx)
        form_detail["passes"] = run_result.passes
        form_detail["filled"] = run_result.filled
        form_detail["stopped_reason"] = run_result.stopped_reason
        form_detail["scan_reasons"] = list(getattr(runner, "_scan_reasons", []))
        snap = run_result.snapshot
        fields = list(snap.fields)
        form_detail["fields"] = len(fields)
        form_detail["required"] = sum(1 for f in fields if f.required)
        form_detail["optional"] = sum(1 for f in fields if not f.required)
        by_kind: dict[str, int] = {}
        for f in fields:
            by_kind[f.kind.value] = by_kind.get(f.kind.value, 0) + 1
        form_detail["by_kind"] = by_kind
        form_detail["size_bucket"] = form_size_bucket(len(fields))
        form_detail["unresolved"] = len(run_result.unresolved)
    except Exception as exc:
        stage("form", t0)
        rec["status"] = "failed"
        rec["stop_reason"] = f"form engine error: {type(exc).__name__}"
        rec["timeline"]["application_total_ms"] = ms(now() - t_app0)
        _snapshot_counters(rec, ctx, sleep, sleep_base_count, sleep_base_ms)
        return rec
    stage("form", t0)
    rec["stages"]["form_ms"] = rec["timeline"]["form"]
    rec["form"] = form_detail

    if not form_detail.get("fields"):
        rec["status"] = "needs_review"
        rec["stop_reason"] = "dialog open but no fields detected"
        rec["timeline"]["application_total_ms"] = ms(now() - t_app0)
        _snapshot_counters(rec, ctx, sleep, sleep_base_count, sleep_base_ms)
        return rec

    # ---- per-field resolution classification (post-hoc, real fields) --
    try:
        knowledge = KnowledgeStore("config/knowledge.json")
        resolver = FormResolver(profile=profile, knowledge=knowledge)
        for idx, f in enumerate(fields):
            r0 = now()
            try:
                resolution = resolver.resolve(f)
                source = resolution.source.value
            except Exception:
                source = "error"
            rec["fields"].append(
                {
                    "field_index": idx,
                    "field_kind": f.kind.value,
                    "required": bool(f.required),
                    "source": source,
                    "resolve_ms": ms(now() - r0),
                    "value_present": bool((f.value or "").strip()),
                    "value_length": len(f.value or ""),
                    "options": len(f.options),
                }
            )
    except Exception as exc:
        rec["fields_error"] = type(exc).__name__

    # ---- scanner overhead probe (first app with a form only) ----------
    if app_seq == 1 and args.overhead_probe:
        try:
            rec["overhead_probe"] = _overhead_probe(page)
        except Exception as exc:
            rec["overhead_probe"] = {"error": type(exc).__name__}

    # ---- transition + review/submit detection (never click submit) ----
    t0 = now()
    tr: dict = {}
    try:
        d0 = now()
        state = detect_application_state(page)
        tr["state_detect_ms"] = ms(now() - d0)
        tr["state"] = state
        for name, fn in (
            ("next", find_next_button),
            ("review", find_review_button),
            ("submit", find_submit_button),
        ):
            f0 = now()
            try:
                btn = fn(page)
                present = btn is not None
                try:
                    visible = bool(btn.is_visible()) if present else False
                except Exception:
                    visible = False
            except Exception:
                present, visible = False, False
            tr[f"{name}_detect_ms"] = ms(now() - f0)
            tr[f"{name}_present"] = present
            tr[f"{name}_visible"] = visible if present else False
    except Exception as exc:
        tr["error"] = type(exc).__name__
    stage("transition_detect", t0)
    rec["transitions"] = tr

    # ---- optional safe advance (Next/Review click, never Submit) ------
    adv: dict = {"attempted": False}
    if args.allow_advance and not form_detail.get("unresolved"):
        try:
            from apps.browser.detector import is_review_page, is_submitted

            target = None
            target_name = ""
            if tr.get("review_present"):
                target = find_review_button(page)
                target_name = "review"
            elif tr.get("next_present"):
                target = find_next_button(page)
                target_name = "next"
            if target is not None:
                adv["attempted"] = True
                adv["target"] = target_name
                a0 = now()
                try:
                    target.scroll_into_view_if_needed(timeout=3000)
                except Exception:
                    pass
                target.click(timeout=8000)
                adv["click_ms"] = ms(now() - a0)
                # Bounded transition poll: lightweight signatures + state.
                p0 = now()
                polls = 0
                sigs = 0
                state_checks = 0
                full_scans = 0
                last_sig = ""
                changes = 0
                deadline = now() + 15.0
                while now() < deadline:
                    page.wait_for_timeout(400)
                    polls += 1
                    try:
                        s = scanner_mod._lightweight_signature(page)
                        sigs += 1
                        if s and last_sig and s != last_sig:
                            changes += 1
                        last_sig = s or last_sig
                    except Exception:
                        pass
                    try:
                        state_checks += 1
                        if is_submitted(page) or is_review_page(page):
                            break
                    except Exception:
                        pass
                adv["polls"] = polls
                adv["signature_polls"] = sigs
                adv["signature_changes"] = changes
                adv["state_checks"] = state_checks
                adv["full_scans_during_transition"] = full_scans
                adv["transition_wait_ms"] = ms(now() - p0)
        except Exception as exc:
            adv["error"] = f"{type(exc).__name__}: {str(exc)[:120]}"
    rec["advance"] = adv

    # ---- confirmation detection (observational; no submit happened) ----
    t0 = now()
    conf: dict = {}
    try:
        from apps.browser.detector import is_submitted

        c0 = now()
        try:
            submitted = bool(is_submitted(page))
        except Exception:
            submitted = False
        conf["detect_ms"] = ms(now() - c0)
        conf["is_submitted"] = submitted
        # Expected: not submitted in dry-run; classify honestly.
        if submitted:
            conf["final_state"] = "confirmed"
        elif form_detail.get("unresolved"):
            conf["final_state"] = "unresolved"
        elif sec_hit:
            conf["final_state"] = "checkpoint"
        else:
            conf["final_state"] = "needs_review"
    except Exception as exc:
        conf["error"] = type(exc).__name__
        conf["final_state"] = "unknown"
    stage("confirmation", t0)
    rec["confirmation"] = conf
    rec["status"] = conf.get("final_state", "needs_review")
    rec["stop_reason"] = "dry-run: submit never clicked"

    # ---- cleanup (dismiss dialog) --------------------------------------
    t0 = now()
    cl: dict = {}
    try:
        dialog = get_open_dialog(page)
        cl["dialog_open"] = dialog is not None
        if dialog is not None:
            dismissed = False
            for name in ("Dismiss", "Close", "Cancel"):
                try:
                    btn = dialog.get_by_role("button", name=name, exact=True)
                    if btn.count() > 0 and btn.first.is_visible():
                        btn.first.click(timeout=3000)
                        dismissed = True
                        break
                except Exception:
                    continue
            cl["dismissed"] = dismissed
            page.wait_for_timeout(1000)
            try:
                for name in ("Discard", "Yes, discard", "Leave", "Yes"):
                    btn = page.get_by_role("button", name=name, exact=True)
                    if btn.count() > 0 and btn.first.is_visible():
                        btn.first.click(timeout=3000)
                        cl["discard_clicked"] = name
                        break
            except Exception:
                pass
            page.wait_for_timeout(1000)
            try:
                cl["dialog_still_open"] = get_open_dialog(page) is not None
            except Exception:
                cl["dialog_still_open"] = "unknown"
    except Exception as exc:
        cl["error"] = type(exc).__name__
    stage("cleanup", t0, cl)
    rec["stages"]["cleanup_ms"] = rec["timeline"]["cleanup"]

    rec["timeline"]["application_total_ms"] = ms(now() - t_app0)
    _snapshot_counters(rec, ctx, sleep, sleep_base_count, sleep_base_ms)
    return rec


def _snapshot_counters(rec: dict, ctx, sleep: SleepTracker, base_count: int, base_ms: int) -> None:
    try:
        summary = ctx.get_summary()
        rec["timings"] = summary.get("timings", {})
        rec["counters"] = summary.get("counters", {})
    except Exception:
        rec["timings"] = {}
        rec["counters"] = {}
    rec["sleeps"] = {
        "sleep_count": sleep.count - base_count,
        "sleep_total_ms": sleep.total_ms - base_ms,
    }
    # Exclusive/inclusive accounting helper.
    total = rec["timeline"].get("application_total_ms", 0)
    attributed = sum(
        rec["timeline"].get(k, 0)
        for k in ("navigation", "application_open", "form", "transition_detect", "confirmation", "cleanup")
    )
    rec["accounting"] = {
        "application_total_ms": total,
        "attributed_ms": attributed,
        "unattributed_ms": max(0, total - attributed),
    }


def _overhead_probe(page) -> dict:
    """Run A (no ctx) vs Run B (with ctx) scanner timing on live DOM."""
    a_times: list[int] = []
    b_times: list[int] = []
    for _ in range(2):
        t0 = now()
        scanner_mod.scan_page(page)
        a_times.append(ms(now() - t0))
    for _ in range(2):
        t0 = now()
        scanner_mod.scan_page(page, timing_ctx=create_timing_context())
        b_times.append(ms(now() - t0))
    a_med = statistics.median(a_times)
    b_med = statistics.median(b_times)
    return {
        "baseline_ms": a_med,
        "profiling_ms": b_med,
        "overhead_ms": b_med - a_med,
        "overhead_percent": round(100.0 * (b_med - a_med) / max(1, a_med), 2),
        "a_samples_ms": a_times,
        "b_samples_ms": b_times,
    }


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description="Phase 8D real-browser profiling")
    ap.add_argument("--limit", type=int, default=15)
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--allow-advance", action="store_true")
    ap.add_argument("--no-overhead-probe", dest="overhead_probe", action="store_false", default=True)
    ap.add_argument("--keywords", type=str, default="")
    ap.add_argument("--out", type=str, default="logs")
    args = ap.parse_args()

    run_id = f"R{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:4]}"
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    profile = json.loads(Path("config/profile.json").read_text(encoding="utf-8"))
    search_config = json.loads(Path("config/search_config.json").read_text(encoding="utf-8"))

    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()] or search_config.get("keywords", [])[:3]
    location = search_config.get("location", "India")

    pw = sync_playwright().start()
    ctx = pw.chromium.launch_persistent_context(
        user_data_dir="data/browser_profile",
        headless=not args.headed,
        viewport={"width": 1440, "height": 1000},
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    sleep = SleepTracker()
    sleep.install(page)

    # Environment fingerprint (no secrets).
    import playwright as _pw  # type: ignore

    env = {
        "marker": "REAL_BROWSER",
        "run_id": run_id,
        "browser": "chromium-persistent",
        "playwright": getattr(_pw, "__version__", "unknown"),
        "headless": not args.headed,
        "ollama_model": os.getenv("OLLAMA_MODEL", "gpt-oss:20b"),
        "profiling": "TimingContext+perf_counter",
        "submit_clicked": False,
        "dry_run": True,
    }

    applications: list[dict] = []
    discovery: dict = {"keywords": keywords, "location": location, "jobs": 0, "error": ""}

    try:
        from apps.jobboards.search import stream_jobs

        jobs = []
        for kw in keywords:
            try:
                for job in stream_jobs(
                    page=page,
                    keywords=[kw],
                    location=location,
                    job_types=[],
                    min_salary=0,
                    easy_apply_only=True,
                    max_pages_per_keyword=1,
                    experience_levels=None,
                    date_posted=search_config.get("date_posted"),
                    workplace_types=None,
                    industries=None,
                    max_jobs_per_company=2,
                    max_jobs_to_discover=30,
                ):
                    jobs.append(job)
                    if len(jobs) >= max(10, args.limit * 2):
                        break
            except Exception as exc:
                discovery["error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
            if len(jobs) >= max(10, args.limit * 2):
                break
        # De-duplicate, keep order.
        seen: set[str] = set()
        uniq = []
        for j in jobs:
            if j.job_id in seen:
                continue
            seen.add(j.job_id)
            uniq.append(j)
        discovery["jobs"] = len(uniq)
        targets = uniq[: args.limit]
        discovery["profiled_targets"] = len(targets)

        for i, job in enumerate(targets, start=1):
            print(f"[8D] ({i}/{len(targets)}) profiling job_id={job.job_id} company={str(job.company)[:40]}", flush=True)
            try:
                rec = profile_application(page, job, profile, run_id, i, args, sleep)
            except Exception as exc:
                rec = {
                    "marker": "REAL_BROWSER",
                    "run_id": run_id,
                    "application_id": f"A{i:03d}",
                    "job_id": str(getattr(job, "job_id", "")),
                    "status": "failed",
                    "stop_reason": f"harness error: {type(exc).__name__}: {str(exc)[:200]}",
                }
            applications.append(rec)
            print(
                f"[8D]   -> status={rec.get('status')} fields={rec.get('form', {}).get('fields', '?')} "
                f"total_ms={rec.get('timeline', {}).get('application_total_ms', '?')}",
                flush=True,
            )
            time.sleep(random.uniform(2.0, 5.0))
    finally:
        try:
            sleep.uninstall(page)
        except Exception:
            pass
        try:
            ctx.close()
        except Exception:
            pass
        try:
            pw.stop()
        except Exception:
            pass

    report = {
        "marker": "REAL_BROWSER",
        "run": env,
        "discovery": discovery,
        "applications": applications,
    }
    json_path = outdir / f"phase8d_real_browser_{run_id}.json"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[8D] wrote {json_path}")
    print(f"[8D] applications_profiled={len(applications)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
