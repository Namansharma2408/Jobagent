#!/usr/bin/env python3
"""Live Wellfound application dry-run with visible browser + Mistral.

Dry-run contract (fail-closed):
  - Mode is always dry_run. --allow-submit does not exist here.
  - The final submit button is NEVER clicked by automation.
  - No application-submission HTTP API request is issued.
  - No LinkedIn messages / connection requests are sent.
  - The browser is left OPEN on the filled form for human inspection,
    then the script pauses at an interactive review checkpoint.

Usage:
    python scripts/wellfound_live_dryrun.py --job-url https://wellfound.com/jobs/... [--visible] [--model mistral-small-latest]
    python scripts/wellfound_live_dryrun.py --auto-pick [--visible]

--visible opens a headed browser (default: headed unless --headless given).
Requires DISPLAY on servers; falls back to headless with a clear warning
when no display is available (still a real page + real form, screenshots kept).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "jobagent_django.settings")

import django  # noqa: E402

django.setup()

from dotenv import load_dotenv  # noqa: E402

load_dotenv()

DRY_RUN = True  # hard-coded: submission path disabled in this script.
SUBMIT_BLOCK_PATTERNS = (
    "apply",
    "application",
    "submit-application",
    "greenhouse.io/applications",
    "lever.co/submit",
    "ashby",
)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--job-url", default=None, help="Canonical Wellfound job URL.")
    p.add_argument(
        "--job-id", default=None, help="DiscoveredJob id or external_job_id."
    )
    p.add_argument(
        "--auto-pick",
        action="store_true",
        help="Pick top eligible Wellfound job from DB.",
    )
    p.add_argument(
        "--visible",
        action="store_true",
        default=True,
        help="Headed browser (default on).",
    )
    p.add_argument(
        "--headless", action="store_true", help="Force headless (CI / no display)."
    )
    p.add_argument(
        "--model",
        default=None,
        help="Mistral model override (default: $MISTRAL_MODEL).",
    )
    p.add_argument(
        "--llm",
        choices=("auto", "mistral", "openrouter", "opencode"),
        default="auto",
        help="auto: Mistral, then OpenRouter, then OpenCode CLI fallback (default).",
    )
    p.add_argument(
        "--openrouter-model",
        default=None,
        help="OpenRouter model override (default: $OPENROUTER_MODEL or a free model).",
    )
    p.add_argument(
        "--opencode-model",
        default=None,
        help="OpenCode model override (default: $OPENCODE_MODEL).",
    )
    p.add_argument(
        "--no-pause", action="store_true", help="Skip interactive review pause (tests)."
    )
    p.add_argument(
        "--keep-open",
        action="store_true",
        default=True,
        help="Leave browser open (default).",
    )
    p.add_argument(
        "--profile-dir",
        default="data/browser_profile",
        help="Persistent Chromium profile (reused, never wiped).",
    )
    p.add_argument(
        "--limit",
        type=int,
        default=12,
        help="How many eligible DB candidates to shortlist (selection only).",
    )
    p.add_argument(
        "--max-jobs",
        type=int,
        default=4,
        help="Cap on application-form open attempts this run (submission "
        "cap, independent of --limit).",
    )
    return p.parse_args()


# ---------------------------------------------------------------- LLM checks


def check_mistral(model_override: str | None = None) -> dict:
    """Single small test request. Returns status dict; never raises."""
    from apps.llm.mistral import MistralProvider

    t0 = time.monotonic()
    try:
        provider = (
            MistralProvider.from_env()
            if not model_override
            else MistralProvider(model=model_override)
        )
    except RuntimeError as exc:
        return {
            "ok": False,
            "model": model_override or os.environ.get("MISTRAL_MODEL", ""),
            "kind": "missing_key",
            "note": str(exc)[:300],
            "latency_ms": 0,
        }
    model = provider.model
    try:
        out = provider.generate_text("Reply with exactly: OK")
        latency = int((time.monotonic() - t0) * 1000)
        valid = bool(out and "OK" in out.upper())
        return {
            "ok": valid,
            "model": model,
            "kind": "ok" if valid else "malformed",
            "note": "accessible" if valid else f"unexpected reply: {out[:120]!r}",
            "latency_ms": latency,
            "provider": provider,
        }
    except Exception as exc:  # MistralError carries .kind / .status_code
        latency = int((time.monotonic() - t0) * 1000)
        return {
            "ok": False,
            "model": model,
            "kind": getattr(exc, "kind", type(exc).__name__),
            "status_code": getattr(exc, "status_code", None),
            "note": str(exc)[:300],
            "latency_ms": latency,
            "provider": None,
        }


#: Default free-tier model used when the user authorizes the OpenRouter fallback.
OPENROUTER_FREE_DEFAULT = "meta-llama/llama-3.1-8b-instruct:free"


def check_openrouter(model_override: str | None = None) -> dict:
    """Single small test request against OpenRouter. Never raises."""
    from apps.llm.openrouter import OpenRouterProvider

    model = (
        model_override or os.environ.get("OPENROUTER_MODEL", "").strip()
    ) or OPENROUTER_FREE_DEFAULT
    t0 = time.monotonic()
    try:
        provider = OpenRouterProvider(model=model, timeout_s=30, max_tokens=10)
    except RuntimeError as exc:
        return {
            "ok": False,
            "model": model,
            "kind": "missing_key",
            "note": str(exc)[:300],
            "latency_ms": 0,
        }
    try:
        out = provider.generate_text("Reply with exactly: OK")
        latency = int((time.monotonic() - t0) * 1000)
        valid = bool(out and "OK" in out.upper())
        return {
            "ok": valid,
            "model": model,
            "kind": "ok" if valid else "malformed",
            "note": "accessible" if valid else f"unexpected reply: {out[:120]!r}",
            "latency_ms": latency,
            "provider": provider,
        }
    except Exception as exc:
        latency = int((time.monotonic() - t0) * 1000)
        return {
            "ok": False,
            "model": model,
            "kind": getattr(exc, "kind", type(exc).__name__),
            "status_code": getattr(exc, "status_code", None),
            "note": str(exc)[:300],
            "latency_ms": latency,
            "provider": None,
        }


def select_llm(args) -> tuple[dict, str]:
    """Return (status_dict, provider_name). Fallbacks are explicit and logged,
    never silent: Mistral -> OpenRouter -> OpenCode CLI."""
    if args.llm in ("mistral", "auto"):
        mistral = check_mistral(args.model)
        print(
            f"  mistral: model={mistral.get('model')} ok={mistral.get('ok')} kind={mistral.get('kind')} latency_ms={mistral.get('latency_ms')}"
        )
        if mistral.get("status_code"):
            print(f"  mistral status={mistral.get('status_code')}")
        print(f"  mistral note={mistral.get('note')}")
        if mistral["ok"]:
            return mistral, "mistral"
        if args.llm == "mistral":
            print(
                "[live-dryrun] Mistral unavailable and --llm=mistral: no fallback; answers will be unresolved, never faked."
            )
            return mistral, "mistral"
        print(
            "[live-dryrun] Mistral unavailable; trying explicit OpenRouter fallback..."
        )
    if args.llm in ("openrouter", "auto"):
        orq = check_openrouter(args.openrouter_model)
        print(
            f"  openrouter: model={orq.get('model')} ok={orq.get('ok')} kind={orq.get('kind')} latency_ms={orq.get('latency_ms')}"
        )
        print(f"  openrouter note={orq.get('note')}")
        if orq["ok"]:
            print(
                "[live-dryrun] Using OpenRouter fallback for answer generation (explicit, logged)."
            )
            return orq, "openrouter"
        if args.llm == "openrouter":
            print(
                "[live-dryrun] OpenRouter unavailable and --llm=openrouter: no further fallback."
            )
            return orq, "openrouter"
        print(
            "[live-dryrun] OpenRouter unavailable; trying explicit OpenCode CLI fallback..."
        )
    ocp = check_opencode(getattr(args, "opencode_model", None))
    print(
        f"  opencode: model={ocp.get('model')} ok={ocp.get('ok')} kind={ocp.get('kind')} latency_ms={ocp.get('latency_ms')}"
    )
    print(f"  opencode note={ocp.get('note')}")
    if ocp["ok"]:
        print(
            "[live-dryrun] Using OpenCode CLI fallback for answer generation (explicit, logged)."
        )
    else:
        print(
            "[live-dryrun] All providers unavailable: continuing with non-AI diagnostics only."
        )
    return ocp, "opencode"


def check_opencode(model_override: str | None = None) -> dict:
    """Single small test request via the OpenCode CLI. Never raises."""
    from apps.llm.opencode_provider import OpenCodeProvider

    try:
        provider = OpenCodeProvider(model=model_override or None)
    except RuntimeError as exc:
        return {
            "ok": False,
            "model": model_override or "",
            "kind": "missing_binary",
            "note": str(exc)[:300],
            "latency_ms": 0,
        }
    model = provider.model
    t0 = time.monotonic()
    try:
        out = provider.generate_text("Reply with exactly: OK")
        latency = int((time.monotonic() - t0) * 1000)
        valid = bool(out and "OK" in out.upper())
        return {
            "ok": valid,
            "model": model,
            "kind": "ok" if valid else "malformed",
            "note": "accessible" if valid else f"unexpected reply: {out[:120]!r}",
            "latency_ms": latency,
            "provider": provider,
        }
    except Exception as exc:
        latency = int((time.monotonic() - t0) * 1000)
        return {
            "ok": False,
            "model": model,
            "kind": getattr(exc, "kind", type(exc).__name__),
            "note": str(exc)[:300],
            "latency_ms": latency,
            "provider": None,
        }


# ---------------------------------------------------------------- Job selection


#: Number of rows fetched per DB page when scanning the Wellfound scope.
#: Pagination (not a larger single LIMIT) is what lets ``--limit 300``
#: reach past the old fixed ``[:80]`` slice without loading everything
#: into one unbounded query.
SELECTION_PAGE_SIZE = 200

#: Applied-tracking statuses that disqualify a job from (re-)selection.
#: ``submit_unknown`` / ``queued`` / ``processing`` / ``confirmation_wait``
#: are terminal for selection purposes: the submission may have gone
#: through, so re-selecting them risks a duplicate application. Only an
#: explicit click failure (``submit_failed`` / ``failed`` / ``needs_review``)
#: leaves the job retryable.
SELECTION_EXCLUDED_STATUSES = (
    "applied",
    "submitted",
    "submit_unknown",
    "unknown",
    "confirmation_wait",
    "queued",
    "processing",
)

#: Statuses retried by selection (a recorded click failure means no
#: application went out, so the job stays eligible).
SELECTION_RETRYABLE_STATUSES = frozenset(
    {"submit_failed", "failed", "needs_review"}
)


def _applied_canonicals() -> set[str]:
    try:
        from apps.applications.sqlite_logger import SQLiteAppliedJobsLogger

        db = Path("data/jobagent.db")
        if not db.exists():
            return set()
        import sqlite3

        conn = sqlite3.connect(str(db), timeout=5)
        try:
            placeholders = ",".join("?" for _ in SELECTION_EXCLUDED_STATUSES)
            rows = conn.execute(
                "SELECT canonical_url, job_id, status FROM applied_jobs_tracking"
                + (
                    f" WHERE status IN ({placeholders})"
                    if placeholders
                    else ""
                ),
                tuple(SELECTION_EXCLUDED_STATUSES),
            ).fetchall()
        finally:
            conn.close()
        out = set()
        for curl, jid, _status in rows:
            if curl:
                out.add(SQLiteAppliedJobsLogger._canonical_url(str(curl)))
            if jid:
                out.add(str(jid))
        return out
    except Exception:
        return set()


def pick_job(job_url: str | None, job_id: str | None) -> dict:
    from apps.discovery.models import DiscoveredJob

    if job_url:
        row = DiscoveredJob.objects.filter(
            provider="wellfound", canonical_url=job_url
        ).first()
        if row is None:
            return {
                "title": "",
                "company": "",
                "canonical_url": job_url,
                "description": "",
                "location": "",
                "external_job_id": "",
                "db_id": None,
                "score": 0.0,
            }
        return {
            "title": row.title,
            "company": row.company,
            "canonical_url": row.canonical_url,
            "description": row.description or "",
            "location": row.location or "",
            "external_job_id": row.external_job_id or "",
            "db_id": row.pk,
            "score": float(row.score or 0.0),
        }
    if job_id:
        row = None
        try:
            row = DiscoveredJob.objects.filter(
                provider="wellfound", pk=int(job_id)
            ).first()
        except ValueError:
            row = None
        if row is None:
            row = DiscoveredJob.objects.filter(
                provider="wellfound", external_job_id=str(job_id)
            ).first()
        if row is None:
            raise SystemExit(f"No Wellfound job for --job-id {job_id!r}")
        return {
            "title": row.title,
            "company": row.company,
            "canonical_url": row.canonical_url,
            "description": row.description or "",
            "location": row.location or "",
            "external_job_id": row.external_job_id or "",
            "db_id": row.pk,
            "score": float(row.score or 0.0),
        }

    # Single-pick path reuses the paginated selector so it sees the same
    # pool as list_candidate_jobs (no separate fixed [:80] slice).
    # list_candidate_jobs raises SystemExit when nothing is eligible.
    return list_candidate_jobs(limit=1)[0]


# ---------------------------------------------------------------- Browser helpers


def launch_context(profile_dir: str, headed: bool):
    from playwright.sync_api import sync_playwright
    from apps.authagent.auth_universal import start_persistent_context

    Path(profile_dir).mkdir(parents=True, exist_ok=True)
    # Never wipe the profile: launch_persistent_context reuses it in place.
    pw, context = start_persistent_context(profile_dir, headless=not headed)
    _pw = pw  # keep ref so caller can stop
    page = context.pages[0] if context.pages else context.new_page()
    return pw, context, page


def looks_like_challenge(page) -> str | None:
    try:
        url = (page.url or "").lower()
    except Exception:
        url = ""
    for term in ("captcha", "challenge", "checkpoint", "verify", "authwall", "login"):
        if term in url and "jobs" not in url:
            return f"url_marker:{term}"
    try:
        body = (page.locator("body").inner_text(timeout=4000) or "").lower()
    except Exception:
        return None
    for term in (
        "prove you're human",
        "are you a robot",
        "unusual activity",
        "security check",
        "enter the code",
        "verification code",
        "two-factor",
    ):
        if term in body:
            return f"text_marker:{term}"
    return None


def extract_job_details(page) -> dict:
    """Condition-based extraction of title/company/description from live page.

    The JD is scoped to the "About the job" section only. Wellfound renders
    company-sidebar boilerplate ("Visa Sponsorship: Not Available",
    "Relocation Allowed", "About the company", "Similar Jobs") inside the
    same listing container — that chrome is NOT the job description and must
    never be fed to the guardrails (it false-fires the sponsorship gate).
    """
    page.wait_for_selector("body", timeout=15000)
    # Let SPA settle: wait for a heading or JD-ish block.
    for sel in ("h1", "h2", "[data-test='job-title']", "main"):
        try:
            page.wait_for_selector(sel, timeout=6000)
            break
        except Exception:
            continue
    page.wait_for_timeout(1500)
    title = ""
    for sel in ("h1", "[data-test='job-title']", "h2"):
        try:
            el = page.locator(sel).first
            if el.count() and el.is_visible():
                title = (el.inner_text(timeout=3000) or "").strip().split("\n")[0]
                if title:
                    break
        except Exception:
            continue
    company = ""
    for sel in (
        "[data-test='StartupName']",
        "a[href*='/company/']",
        "[data-test='company-name']",
    ):
        try:
            el = page.locator(sel).first
            if el.count() and el.is_visible():
                company = (
                    (el.inner_text(timeout=3000) or "").strip().split("\n")[0][:160]
                )
                if company:
                    break
        except Exception:
            continue
    jd_js = """() => {
      const clean = (s) => (s || '').replace(/\\s+/g, ' ').trim();
      const pick = (sel) => document.querySelector(sel);
      const rootEl = pick('[data-test="JobListing"]') || pick('main') || pick('article') || document.body;
      const rootSel = pick('[data-test="JobListing"]') ? '[data-test="JobListing"]' : (pick('main') ? 'main' : (pick('article') ? 'article' : 'body'));
      const root = rootEl;
      // Wellfound uses several templates: 'About the job', 'About the role',
      // 'What you will work on', "What you'll do", 'Job description', ...
      const JD_HEADS = [/about the (job|role)/i, /what you will work on/i,
        /what you('|’)?(ll| will) do/i, /^job description/i, /^responsibilities/i,
        /^requirements/i, /who you are/i, /what we('|’)?re looking for/i];
      // NOTE: 'interview process' is NOT a stop heading: live JDs use the
      // phrase inline (e.g. "terms will be discussed during the interview
      // process"), so treating it as a boundary truncates real descriptions.
      const STOP_HEADS = [/about the company/i, /similar jobs/i,
        /jobs at /i, /more jobs/i, /other jobs/i, /^benefits/i,
        /recommended/i, /more like this/i, /other opportunities/i];
      const heads = Array.from(root.querySelectorAll('h1,h2,h3,h4'));
      const headCount = heads.length;
      const isStop = (t) => STOP_HEADS.some(rx => rx.test((t || '').slice(0, 80)));
      const collectSibs = (scope) => {
        const cp = [];
        let cn = scope.nextElementSibling;
        while (cn) {
          if (/^(h1|h2|h3|h4)$/i.test(cn.tagName)) break;
          const ct = (cn.innerText || '').trim();
          if (isStop(ct)) break;
          if (ct) cp.push(ct);
          cn = cn.nextElementSibling;
        }
        return cp;
      };
      const tryHeading = (h) => {
        let scope = h;
        for (let level = 0; level < 2 && scope; level++) {
          const got = collectSibs(scope);
          const gd = clean(got.join(' '));
          if (gd.length >= 200) return gd;
          scope = scope.parentElement;
          if (scope === root || !scope) break;
        }
        return '';
      };
      const diag = () => ({root: rootSel, heads: headCount,
        bodyLen: clean(document.body ? (document.body.innerText || '') : '').length});
      for (const h of heads) {
        const ht = (h.innerText || '').trim();
        if (!JD_HEADS.some(rx => rx.test(ht))) continue;
        const hd = tryHeading(h);
        if (hd) return {jd: hd, scoped: 'jd-section:' + ht.slice(0, 40), diag: diag()};
      }
      // Some templates use <p><strong>…</strong></p> instead of headings.
      let best = '';
      let bestHead = '';
      const cands = Array.from(root.querySelectorAll('p,strong,b,div,span,li'));
      for (const el of cands) {
        const own = clean(el.innerText || '');
        if (own.length > 120 || !JD_HEADS.some(rx => rx.test(own))) continue;
        const bd = tryHeading(el);
        if (bd.length > best.length) { best = bd; bestHead = own.slice(0, 40); }
      }
      if (best) return {jd: best, scoped: 'jd-block:' + bestHead, diag: diag()};
      // Fallback: line-level decontamination of the listing text. Element
      // removal proved too destructive on slow/partial renders (it deleted
      // ancestors whose leading text was chrome, leaving ~35-char stubs), so
      // strip code elements, then drop only boilerplate *lines* and keep the
      // longest surviving block. A thin remainder is returned as '' with an
      // explicit extraction-failed scope so the context-quality gate rejects
      // it instead of flowing downstream as a stub JD.
      const clone = root.cloneNode(true);
      clone.querySelectorAll('script,style,noscript,template,svg,header,nav,footer').forEach(el => el.remove());
      const full = clean(clone.innerText || '');
      const CHROME_LINE = /visa sponsorship|relocation allowed|about the company|similar jobs|jobs at |more jobs|other jobs|recommended|actively hiring|top \d+\s*% of responders|responds within|discover\s*startups?|view \d+ jobs|cookie preferences|browse by:/i;
      const kept = full.split(/\\n+/).map(l => l.trim()).filter(l => l && !CHROME_LINE.test(l.slice(0, 120)));
      const text = clean(kept.join(' '));
      if (text.length < 50) return {jd: '', scoped: 'extraction-failed:thin', diag: diag()};
      return {jd: text, scoped: 'listing-fallback', diag: diag()};
    }"""
    body, scoped, extraction_diag = "", "unknown", {}
    try:
        res = page.evaluate(jd_js) or {}
        body = re.sub(r"\s+", " ", str(res.get("jd") or "")).strip()
        scoped = str(res.get("scoped") or "unknown")
        if isinstance(res.get("diag"), dict):
            extraction_diag = dict(res["diag"])
    except Exception:
        try:
            body = page.locator("main").first.inner_text(timeout=8000) or ""
        except Exception:
            body = ""
        body = re.sub(r"\s+", " ", body).strip()
        scoped = "extraction-failed:evaluate_error"
    print(f"  jd scope: {scoped}")
    if extraction_diag:
        print(f"  jd diag: {extraction_diag}")
    if len(body) < 50:
        # Sanitized excerpt for debugging only (bounded, whitespace-folded).
        excerpt = re.sub(r"\s+", " ", body).strip()[:200]
        print(
            f"  jd diag: thin extraction len={len(body)} "
            f"excerpt={excerpt!r}"
        )
    location = ""
    loc_js = """() => {
      const clean = (s) => (s || '').replace(/\\s+/g, ' ').trim();
      const h1 = document.querySelector('h1');
      const zones = [];
      if (h1) {
        let up = h1.parentElement;
        for (let i = 0; i < 3 && up; i++) { zones.push(up); up = up.parentElement; }
      }
      zones.push(document.body);
      const pats = [
        /(hires remotely\\s+[A-Za-z]+)/i,
        /(remote work policy\\s+[A-Za-z ]{3,30}?)(?=\\s*(company location|job type|visa|experience|skills|$))/i,
        /(remote(?:\\s*\\([^)]*\\))?|onsite|hybrid)(\\s*[•|]\\s*[A-Za-z][A-Za-z .()-]{1,60})?/i,
      ];
      for (const z of zones) {
        const t = clean(z.innerText || '').slice(0, 4000);
        for (const rx of pats) {
          const m = t.match(rx);
          if (m) return clean(m[0]).slice(0, 120);
        }
      }
      return '';
    }"""
    try:
        location = str(page.evaluate(loc_js) or "").strip()
    except Exception:
        location = ""
    if location:
        print(f"  location: {location!r}")
    return {
        "title": title,
        "company": company,
        "body": body,
        "location": location,
        "jd_scope": scoped,
        "extraction_diag": extraction_diag,
    }


#: Senior-family tokens reused for URL-slug integrity (a slug carrying e.g.
#: "senior-infrastructure-engineer" while the posting title is a non-senior
#: role means the record/URL no longer describes the same job).
def _slug_has_senior_token(slug: str) -> str | None:
    try:
        from apps.wellfound_dom.guardrails import _SENIOR_TITLE_RE

        match = _SENIOR_TITLE_RE.search((slug or "").replace("-", " "))
        return match.group(0).lower() if match else None
    except Exception:
        return None


def _title_has_senior_token(title: str) -> bool:
    try:
        from apps.wellfound_dom.guardrails import _SENIOR_TITLE_RE

        return bool(_SENIOR_TITLE_RE.search(title or ""))
    except Exception:
        return False


def _numeric_job_id(url_or_id: str | None) -> str:
    """Canonical numeric id from a Wellfound URL or external job id."""
    text = str(url_or_id or "")
    match = re.search(r"/jobs/(\d+)", text)
    if match:
        return match.group(1)
    match = re.match(r"\s*(\d+)", text)
    return match.group(1) if match else ""


def _url_slug(url: str | None) -> str:
    match = re.search(r"/jobs/\d+-([^/?#]*)", str(url or ""))
    return (match.group(1) if match else "").strip()


def _word_tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9+#.]+", (text or "").lower()) if len(t) > 3}


def validate_job_identity(
    expected: dict,
    live_url: str | None,
    live_title: str | None,
    live_company: str | None,
) -> tuple[bool, str, dict]:
    """Validate the live page still describes the expected job record.

    Checks (in order): navigation actually landed on a Wellfound job page,
    canonical numeric job id agreement, URL-slug senior-role agreement with
    the live title, live-vs-expected title overlap, and live-vs-expected
    company agreement. Returns (ok, reason, diagnostics); ``reason`` is
    ``"identity_ok"`` when everything agrees. Any disagreement means the
    record is stale or the URL is wrong and the candidate must be skipped.
    """
    expected_url = str((expected or {}).get("canonical_url") or "")
    expected_id = str((expected or {}).get("external_job_id") or "") or expected_url
    live_url = str(live_url or "")
    live_title = str(live_title or "").strip()
    live_company = str(live_company or "").strip()
    expected_title = str((expected or {}).get("title") or "").strip()
    expected_company = str((expected or {}).get("company") or "").strip()
    diagnostics = {
        "expected_url": expected_url,
        "live_url": live_url,
        "expected_job_id": _numeric_job_id(expected_id),
        "live_job_id": _numeric_job_id(live_url),
        "url_slug": _url_slug(live_url),
        "expected_title": expected_title,
        "live_title": live_title,
        "expected_company": expected_company,
        "live_company": live_company,
    }
    lowered = live_url.lower()
    if not live_url or "wellfound.com" not in lowered or "/jobs/" not in lowered:
        return False, "identity_navigation_failed", diagnostics
    exp_num = diagnostics["expected_job_id"]
    live_num = diagnostics["live_job_id"]
    if exp_num and live_num and exp_num != live_num:
        return False, "identity_url_id_mismatch", diagnostics
    slug = diagnostics["url_slug"]
    slug_senior = _slug_has_senior_token(slug)
    if slug_senior and live_title and not _title_has_senior_token(live_title):
        diagnostics["slug_senior_token"] = slug_senior
        return False, "identity_stale_slug_role_mismatch", diagnostics
    if not live_title and not live_company:
        return False, "identity_unverifiable", diagnostics
    if expected_title and live_title:
        exp_tokens = _word_tokens(expected_title)
        live_set = _word_tokens(live_title)
        if exp_tokens:
            overlap = len(exp_tokens & live_set) / len(exp_tokens)
            diagnostics["title_overlap"] = round(overlap, 3)
            if overlap < 0.5:
                return False, "identity_title_mismatch", diagnostics
    if expected_company and live_company:

        def _norm(s: str) -> str:
            return re.sub(r"[^a-z0-9]+", "", s.lower())

        exp_c, live_c = _norm(expected_company), _norm(live_company)
        diagnostics["company_match"] = exp_c == live_c
        if exp_c and live_c and exp_c != live_c and exp_c not in live_c and live_c not in exp_c:
            return False, "identity_company_mismatch", diagnostics
    return True, "identity_ok", diagnostics


def find_apply_cta(page):
    for sel in (
        "a[data-test='button-apply']",
        "button:has-text('Apply')",
        "a:has-text('Apply')",
        'button:has-text("I\'m interested")',
    ):
        try:
            el = page.locator(sel).first
            if el.count() and el.is_visible():
                return el
        except Exception:
            continue
    return None


def open_application_form(page, outdir: Path, max_field_rounds: int = 3) -> dict:
    """Click Apply and classify the outcome. Returns dict with kind + fields.

    kinds: "form" (Wellfound-hosted inputs found), "external" (company site),
    "login_required", "disabled" (Apply CTA present but not enabled — never
    force-clicked), "none" (no CTA / nothing found). Never clicks submit.
    """
    cta = find_apply_cta(page)
    if cta is None:
        return {
            "kind": "none",
            "fields": scan_fields(page),
            "form_scoped": False,
            "note": "no Apply CTA visible",
        }
    print("[live-dryrun] clicking Apply CTA (opens form; submit stays disabled)...")
    # Disabled Apply buttons must never be force-clicked: a disabled CTA
    # means already-applied / closed / ineligible. Record and skip.
    try:
        enabled = cta.is_enabled()
    except Exception:
        enabled = True  # unknowable -> let the normal click path decide
    if enabled is False:
        try:
            page.screenshot(path=str(outdir / "live_apply_button_disabled.png"))
        except Exception:
            pass
        try:
            disabled = cta.is_disabled() if hasattr(cta, "is_disabled") else True
        except Exception:
            disabled = True
        print(
            "[live-dryrun] Apply CTA is disabled "
            f"(is_disabled={disabled}); no click attempted, skipping candidate."
        )
        return {
            "kind": "disabled",
            "fields": [],
            "form_scoped": False,
            "note": "Apply button disabled (already applied, closed, or ineligible); no click attempted",
        }
    cta.click(timeout=8000)
    # The modal can render late: poll for a dialog before classifying.
    dialog_seen = False
    for _ in range(6):
        try:
            dlg = page.locator("[role='dialog']").first
            if dlg.count() and dlg.is_visible():
                dialog_seen = True
                break
        except Exception:
            pass
        page.wait_for_timeout(2500)
    if not dialog_seen:
        try:
            page.wait_for_selector("[role='dialog'], form", timeout=5000)
            dialog_seen = True
        except Exception:
            pass
    page.wait_for_timeout(1500)
    if "wellfound.com" not in (page.url or ""):
        try:
            page.screenshot(path=str(outdir / "live_dryrun_external_apply.png"))
        except Exception:
            pass
        return {
            "kind": "external",
            "fields": [],
            "note": f"Apply CTA left wellfound.com -> {page.url}",
        }
    try:
        dlg_text = ""
        try:
            dlg = page.locator("[role='dialog']").first
            if dlg.count():
                dlg_text = (dlg.inner_text(timeout=3000) or "").lower()
        except Exception:
            dlg_text = ""
        body_text = ""
        try:
            body_text = (page.locator("body").inner_text(timeout=4000) or "").lower()
        except Exception:
            body_text = ""
        combined = f"{dlg_text} {body_text}"
        if (
            "managed outside of wellfound" in combined
            or "apply on the company website" in combined
        ):
            try:
                page.screenshot(path=str(outdir / "live_dryrun_external_apply.png"))
            except Exception:
                pass
            return {
                "kind": "external",
                "fields": [],
                "note": "modal: applications managed outside of Wellfound",
            }
        if any(
            s in combined
            for s in (
                "log in to apply",
                "sign in to apply",
                "create an account to apply",
                "please log in",
            )
        ):
            return {
                "kind": "login_required",
                "fields": [],
                "note": "login wall before application form",
            }
    except Exception:
        pass
    try:
        page.screenshot(path=str(outdir / "live_dryrun_form_open.png"))
    except Exception:
        pass
    fields: list[dict] = []
    form_scoped = False
    for attempt in range(max_field_rounds):
        fields, form_scoped = scan_fields_scoped(page)
        if fields:
            break
        page.wait_for_timeout(2500)
        print(f"[live-dryrun] field scan attempt {attempt + 1}: 0 fields; retrying...")
    if fields:
        if not form_scoped:
            print(
                "[live-dryrun] no application dialog present: page controls are NOT an application form; skipping."
            )
            return {
                "kind": "none",
                "fields": [],
                "form_scoped": form_scoped,
                "note": "no application dialog; page controls only (refused)",
            }
        return {
            "kind": "form",
            "fields": fields,
            "form_scoped": form_scoped,
            "note": f"{len(fields)} visible inputs (dialog-scoped={form_scoped})",
        }
    # No inputs: re-check for a late-rendered external-apply modal before
    # giving up, so it is classified instead of silently skipped.
    try:
        late = page.locator("[role='dialog']").first
        if late.count():
            txt = (
                (late.inner_text(timeout=3000) or "")
                + " "
                + (page.locator("body").inner_text(timeout=3000) or "")
            ).lower()
            if (
                "managed outside of wellfound" in txt
                or "apply on the company website" in txt
            ):
                try:
                    page.screenshot(path=str(outdir / "live_dryrun_external_apply.png"))
                except Exception:
                    pass
                return {
                    "kind": "external",
                    "fields": [],
                    "form_scoped": False,
                    "note": "modal: applications managed outside of Wellfound",
                }
    except Exception:
        pass
    return {
        "kind": "none",
        "fields": [],
        "form_scoped": form_scoped,
        "note": "Apply opened but no form inputs found",
    }


def _parse_scan_result(raw: object) -> tuple[list[dict], bool]:
    """Split a scan payload into (fields, scoped_to_dialog).

    Accepts the ``{scoped, controls}`` shape and, for back-compat, a bare
    list (treated as unscoped).
    """
    if isinstance(raw, dict):
        controls = raw.get("controls", [])
        scoped = bool(raw.get("scoped", False))
        return ([c for c in controls if isinstance(c, dict)], scoped)
    if isinstance(raw, list):
        return ([c for c in raw if isinstance(c, dict)], False)
    return ([], False)


def scan_fields(page) -> list[dict]:
    """Visible-field scan restricted to the application dialog when present.

    Returns ``(fields, scoped)`` via :func:`scan_fields_scoped`; this
    wrapper keeps the plain list return for callers that don't care.
    """
    fields, _ = scan_fields_scoped(page)
    return fields


def scan_fields_scoped(page) -> tuple[list[dict], bool]:
    """Scan fields, scoped to the open application dialog when one exists."""
    js = """() => {
      const vis = (el) => {
        try {
          const r = el.getBoundingClientRect();
          if (!(r.width || r.height)) return false;
        } catch(e) { return false; }
        return true;
      };
      // Scope to the active application dialog so job-page controls
      // (search, alerts, recommended-job cards) are never treated as
      // application fields.
      let scopeRoot = document;
      let scoped = false;
      try {
        const dialogs = Array.from(document.querySelectorAll("[role='dialog']")).filter(vis);
        if (dialogs.length) { scopeRoot = dialogs[dialogs.length - 1]; scoped = true; }
      } catch(e) {}
      const rows = [];
      const els = scopeRoot.querySelectorAll("input,textarea,select");
      els.forEach((el, i) => {
        const r = el.getBoundingClientRect();
        const visible = !!(r.width || r.height);
        if (!visible) return;
        const type = (el.getAttribute('type') || el.tagName.toLowerCase()).toLowerCase();
        if (['hidden','submit','button','reset','image'].includes(type)) return;
        // Explicit <label> associations beat placeholders: placeholders are
        // often examples ('e.g. San Francisco') while the label names the field.
        let q = el.getAttribute('aria-label') || '';
        if (!q) {
          try {
            const id = el.getAttribute('id');
            if (id) { const l = document.querySelector('label[for="' + CSS.escape(id) + '"]'); if (l) q = l.innerText; }
            if (!q) { const w = el.closest('label'); if (w) q = w.innerText; }
          } catch(e) {}
        }
        if (!q) q = el.getAttribute('placeholder') || el.getAttribute('name') || el.getAttribute('id') || '';
        q = (q || '').replace(/\\s+/g,' ').trim().slice(0,200);
        if (!q) return;
        const reqAttr = !!el.required || (el.getAttribute('aria-required')||'').toLowerCase()==='true';
        rows.push({index: i, tag: el.tagName.toLowerCase(), type, question: q,
          required: reqAttr || q.indexOf('*') !== -1,
          name: el.getAttribute('name')||'', id: el.getAttribute('id')||'',
          value_present: (el.value||'').length>0});
      });
      return {scoped: scoped, controls: rows};
    }"""
    try:
        return _parse_scan_result(page.evaluate(js))
    except Exception:
        return ([], False)


def list_candidate_jobs(
    limit: int = 12, return_stats: bool = False
) -> list[dict] | tuple[list[dict], dict]:
    """Top eligible Wellfound jobs from DB, pre-screened (no applied, http URL).

    Selection (``--limit``) and submission (``--max-jobs``) are independent:

    - ``limit`` caps how many *eligible* candidates this function returns
      (up to ``limit`` when that many suitable jobs exist).
    - ``--max-jobs`` is enforced later by the batch loop and caps only
      *submission attempts/clicks*, never the size of this shortlist.

    The DB scope is scanned with offset pagination (``SELECTION_PAGE_SIZE``
    rows per query) so any ``--limit`` up to the number of suitable jobs
    is reachable; the old fixed ``[:80]`` slice that truncated the pool
    is gone. Canonical-URL deduplication, applied-state checks,
    job-identity pre-screening inputs, eligibility rules, and the
    score>=35 gate are unchanged — no rejected job is promoted to fill
    the batch.

    Returns the candidate list, or ``(candidates, stats)`` when
    ``return_stats=True``. ``stats`` carries independent counts plus a
    per-reason exclusion breakdown so the next run shows where jobs go.
    """
    from apps.discovery.models import DiscoveredJob
    from apps.wellfound_dom.guardrails import evaluate_job_fit

    stats: dict = {
        "total_in_scope": 0,
        "fetched_from_db": 0,
        "excluded_applied_or_duplicate": 0,
        "excluded_by_filter": 0,
        "excluded_bad_url": 0,
        "shortlisted": 0,
        "filter_reasons": {},
        "limit": int(limit),
    }

    def _bump(reason: str) -> None:
        stats["excluded_by_filter"] += 1
        bucket = stats["filter_reasons"]
        bucket[reason] = bucket.get(reason, 0) + 1

    try:
        stats["total_in_scope"] = int(
            DiscoveredJob.objects.filter(provider="wellfound")
            .exclude(status__in=["SUBMITTED"])
            .count()
        )
    except Exception:
        stats["total_in_scope"] = 0

    applied = _applied_canonicals()
    out: list[dict] = []
    seen_urls: set[str] = set()
    offset = 0
    target = max(int(limit), 0)
    while True:
        try:
            page_rows = list(
                DiscoveredJob.objects.filter(provider="wellfound")
                .exclude(status__in=["SUBMITTED"])
                .order_by("-score")[offset : offset + SELECTION_PAGE_SIZE]
            )
        except Exception:
            break
        if not page_rows:
            break
        stats["fetched_from_db"] += len(page_rows)
        for row in page_rows:
            url = (row.canonical_url or "").strip()
            if not url.startswith("http"):
                stats["excluded_bad_url"] += 1
                _bump("bad_url:non_http")
                continue
            canon = url.rstrip("/")
            if canon in seen_urls:
                stats["excluded_applied_or_duplicate"] += 1
                _bump("duplicate_canonical_url")
                continue
            seen_urls.add(canon)
            if canon in applied or (
                row.external_job_id and f"wellfound:{row.external_job_id}" in applied
            ):
                stats["excluded_applied_or_duplicate"] += 1
                continue
            job = {
                "title": row.title,
                "company": row.company,
                "canonical_url": url,
                "description": row.description or "",
                "location": row.location or "",
                "external_job_id": row.external_job_id or "",
                "db_id": row.pk,
                "score": float(row.score or 0.0),
            }
            dec = evaluate_job_fit(job, job["description"], allow_partial=True)
            if (
                dec.eligible
                and dec.score_total >= 35
                and "senior_title_never_autopass" not in " ".join(dec.reasons)
            ):
                job["fit_reasons"] = dec.reasons
                out.append(job)
                if len(out) >= target:
                    break
            else:
                _bump(dec.reasons[0] if dec.reasons else "ineligible:unknown")
        if len(out) >= target:
            break
        if len(page_rows) < SELECTION_PAGE_SIZE:
            break
        offset += SELECTION_PAGE_SIZE
    stats["shortlisted"] = len(out)
    _log_selection_stats(stats)
    if not out:
        raise SystemExit(
            "No eligible Wellfound job found (all filtered/deferred/applied)."
        )
    if return_stats:
        return out, stats
    return out


def _log_selection_stats(stats: dict) -> None:
    """Print the independent selection/submission counters for this run."""
    try:
        print(
            "[selection] total_in_scope=%(total_in_scope)s fetched=%(fetched_from_db)s "
            "excluded_applied_or_duplicate=%(excluded_applied_or_duplicate)s "
            "excluded_by_filter=%(excluded_by_filter)s excluded_bad_url=%(excluded_bad_url)s "
            "shortlisted=%(shortlisted)s limit=%(limit)s" % stats
        )
        reasons = stats.get("filter_reasons") or {}
        if reasons:
            top = sorted(reasons.items(), key=lambda kv: -kv[1])[:15]
            print("  [selection] exclusion reasons:")
            for reason, count in top:
                print(f"    - {count:4d}x {reason[:160]}")
    except Exception:
        pass


def visit_and_verify(
    page, job: dict, timeout_ms: int = 45000
) -> tuple[dict, str | None]:
    """Navigate to the job page, return (updated_job, challenge_marker).

    Playwright navigation/extraction errors propagate to the caller, which
    must handle them per candidate (retry/abort policy) instead of letting
    one bad page terminate the batch. Job-identity mismatches never raise:
    they are recorded on ``job["_identity"]`` with ``ok=False`` and the
    caller must skip the candidate.
    """
    expected = dict(job)
    try:
        page.goto(job["canonical_url"], wait_until="commit", timeout=timeout_ms)
    except Exception as exc:
        print(f"[live-dryrun] goto warning: {type(exc).__name__}: {exc}")
    page.wait_for_timeout(2000)
    marker = looks_like_challenge(page)
    print(f"  landed url={page.url}")
    live = extract_job_details(page)
    if live["title"]:
        job["title"] = live["title"]
    if live["company"]:
        job["company"] = live["company"]
    # Wellfound H1s read "<Role> at <Company>"; strip the company suffix so
    # generated answers don't repeat it ("…at Acme role at Acme").
    try:
        company = (job.get("company") or "").strip()
        if company:
            suffix = f" at {company}"
            if job.get("title", "").endswith(suffix):
                job["title"] = job["title"][: -len(suffix)].strip()
    except Exception:
        pass
    if live.get("location"):
        job["location"] = live["location"]
    # Job-identity integrity: the live URL / title / company must still
    # describe the expected record (guards stale-record/incorrect-URL bugs
    # such as a Backend Engineer row pointing at a senior-slug URL).
    # Validated against the *live-extracted* values, before any overwrite.
    try:
        live_url = page.url
    except Exception:
        live_url = ""
    ident_ok, ident_reason, ident_diag = validate_job_identity(
        expected, live_url, live.get("title") or "", live.get("company") or ""
    )
    job["_identity"] = {
        "ok": ident_ok,
        "reason": ident_reason,
        "diagnostics": ident_diag,
        "jd_scope": live.get("jd_scope") or "unknown",
    }
    if not ident_ok:
        print(f"[live-dryrun] IDENTITY MISMATCH ({ident_reason}); no submit.")
        for key in ("live_url", "expected_url", "live_title", "expected_title",
                    "live_company", "expected_company", "url_slug"):
            print(f"    identity {key}={ident_diag.get(key)!r}")
    jd = live["body"]
    print(f"  verified title={job['title']!r} company={job['company']!r}")
    print(
        f"  description chars={len(jd)} completeness={'complete' if len(jd) >= 2000 else ('partial' if len(jd) >= 50 else 'unavailable')}"
    )
    if len(jd) < 50:
        print(
            "[live-dryrun] WARNING: JD too thin; will not guess — form fill uses profile facts only where grounded."
        )
    job["description"] = jd or job.get("description") or ""
    return job, marker


def _log_fit_evidence(dec) -> None:
    """Log the exact text behind sponsorship / experience decisions."""
    try:
        ev = dec.evidence or {}
    except Exception:
        return
    for hit in ev.get("sponsorship_matches", []) or []:
        print(
            f"  evidence sponsorship: match={hit.get('match')!r} context={str(hit.get('context'))[:200]!r}"
        )
    if ev.get("yoe_max") is not None:
        print(
            f"  evidence experience: yoe_max={ev.get('yoe_max')} matches={ev.get('yoe_matches')}"
        )
    print(
        f"  evidence description_len={ev.get('description_len')} haystack_len={ev.get('haystack_len')}"
    )


def install_submission_guard(context, guard_fn) -> bool:
    """Install network interception. Returns True only when installed.

    Fail-closed: any installation error returns False and the caller must
    abort before opening an application form.
    """
    try:
        context.route("**/*", guard_fn)
    except Exception as exc:
        print(f"[live-dryrun] route guard install failed: {type(exc).__name__}: {exc}")
        return False
    return True


def guard_verified(stats: dict) -> bool:
    """True when interception provably observed traffic (handler ran)."""
    try:
        return int(stats.get("seen", 0)) > 0
    except Exception:
        return False


# ---------------------------------------------------------------- Main flow


def main() -> int:
    args = parse_args()
    headed = args.visible and not args.headless
    if headed and not os.environ.get("DISPLAY"):
        print(
            "[live-dryrun] WARNING: --visible requested but no DISPLAY; running headless (real page, screenshots kept)."
        )
        headed = False

    print("=== 1. LLM connectivity (Mistral primary, OpenRouter explicit fallback) ===")
    llm, llm_name = select_llm(args)
    provider = llm.get("provider")

    print("\n=== 2. Job selection ===")
    from apps.wellfound_dom.guardrails import evaluate_job_fit as _eval_fit

    if args.job_url or (args.job_id and not args.auto_pick):
        job = pick_job(args.job_url, None if args.auto_pick else args.job_id)
        candidates = [job]
    else:
        candidates = list_candidate_jobs(limit=args.limit)
        job = candidates[0] if candidates else pick_job(None, None)
    print(
        f"  shortlisted {len(candidates)} candidate(s); verifying live JD in browser..."
    )

    # duplicate guard (read-only probe in dry-run)
    from apps.applications.sqlite_logger import SQLiteAppliedJobsLogger

    for cand in candidates:
        canon = SQLiteAppliedJobsLogger._canonical_url(cand.get("canonical_url") or "")
        if canon in _applied_canonicals():
            print(
                f"[live-dryrun] skipping already-applied: {cand.get('canonical_url')}"
            )
            continue
        job = cand
        break
    else:
        print("[live-dryrun] STOP: all shortlisted jobs already recorded as applied.")
        return 3
    print(
        f"  company={job.get('company')!r} role={job.get('title')!r}\n  url={job.get('canonical_url')}\n  location={job.get('location')!r} db_score={job.get('score')}"
    )

    print("\n=== 3. Launch browser (dry-run, submit disabled) ===")
    print(f"  profile={args.profile_dir} headed={headed} (session reused, never wiped)")
    pw, context, page = launch_context(args.profile_dir, headed)
    guard_stats: dict = {"seen": 0, "continued": 0, "blocked": [], "observed_posts": []}

    def _route_guard(route):
        try:
            req = route.request
            url = req.url or ""
            lowered = url.lower()
            guard_stats["seen"] += 1
            # Telemetry is never a submission: skip analytics/tracking hosts.
            if any(
                h in lowered
                for h in (
                    "google.com/g/collect",
                    "analytics.google.com",
                    "googletagmanager",
                    "fullstory",
                    "segment.",
                    "mixpanel",
                    "hotjar",
                )
            ):
                guard_stats["continued"] += 1
                route.continue_()
                return
            from urllib.parse import urlparse

            path = urlparse(url).path.lower()
            method = req.method.upper()
            host_hit = (
                "wellfound.com" in lowered
                or "greenhouse" in lowered
                or "lever" in lowered
                or "ashby" in lowered
            )
            if method in ("POST", "PUT", "PATCH") and host_hit:
                entry = f"{method} {url[:200]}"
                if len(guard_stats["observed_posts"]) < 50:
                    guard_stats["observed_posts"].append(entry)
                if any(p in path for p in SUBMIT_BLOCK_PATTERNS):
                    guard_stats["blocked"].append(entry)
                    print(f"[live-dryrun] BLOCKED submission request: {entry}")
                    route.abort()
                    return
            guard_stats["continued"] += 1
            route.continue_()
        except Exception:
            try:
                route.continue_()
            except Exception:
                pass

    guard_installed = install_submission_guard(context, _route_guard)
    if not guard_installed:
        print(
            "[live-dryrun] FAIL-CLOSED ABORT: network interception could not be installed; refusing to open any application form."
        )
        try:
            context.close()
        except Exception:
            pass
        try:
            pw.stop()
        except Exception:
            pass
        return 5
    print(
        "[live-dryrun] submission guard installed (fail-closed: submit clicks disabled + submission POSTs aborted)."
    )

    try:
        from apps.wellfound_dom.guardrails import evaluate_job_fit

        outdir_pre = Path("data/wellfound_runs")
        outdir_pre.mkdir(parents=True, exist_ok=True)
        skipped: list[dict] = []
        dec = None
        form = {"kind": "none", "fields": [], "note": "not attempted"}
        job = dict(candidates[0])
        MAX_APPLY_ATTEMPTS = max(int(getattr(args, "max_jobs", 4) or 4), 1)
        apply_attempts = 0
        for i, cand in enumerate(candidates):
            print(
                f"\n--- candidate {i + 1}/{len(candidates)}: {cand.get('title')!r} @ {cand.get('company')!r} ---"
            )
            job, marker = visit_and_verify(page, dict(cand))
            ident = job.get("_identity") if isinstance(job, dict) else None
            if not isinstance(ident, dict) or not ident.get("ok", False):
                ident_reason = (
                    ident.get("reason", "identity_unverified")
                    if isinstance(ident, dict)
                    else "identity_unverified"
                )
                print(
                    f"[live-dryrun] IDENTITY MISMATCH ({ident_reason}); "
                    "trying next candidate..."
                )
                skipped.append(
                    {
                        "url": cand.get("canonical_url"),
                        "reason": f"identity_mismatch:{ident_reason}",
                    }
                )
                dec = None
                continue
            if marker:
                print(f"[live-dryrun] CHALLENGE/LOGIN wall ({marker}).")
                if args.no_pause:
                    print(
                        "[live-dryrun] --no-pause: noting wall and trying next candidate..."
                    )
                    skipped.append(
                        {
                            "url": cand.get("canonical_url"),
                            "reason": f"challenge:{marker}",
                        }
                    )
                    continue
                try:
                    input(
                        "[live-dryrun] Resolve it in the browser, then press ENTER (or Ctrl+C to abort)... "
                    )
                except EOFError:
                    print("[live-dryrun] non-interactive; continuing.")
                page.wait_for_timeout(2000)
                job, marker = visit_and_verify(page, job)
                ident = job.get("_identity") if isinstance(job, dict) else None
                if not isinstance(ident, dict) or not ident.get("ok", False):
                    ident_reason = (
                        ident.get("reason", "identity_unverified")
                        if isinstance(ident, dict)
                        else "identity_unverified"
                    )
                    print(
                        f"[live-dryrun] IDENTITY MISMATCH after wall "
                        f"({ident_reason}); trying next candidate..."
                    )
                    skipped.append(
                        {
                            "url": cand.get("canonical_url"),
                            "reason": f"identity_mismatch:{ident_reason}",
                        }
                    )
                    dec = None
                    continue

            dec = evaluate_job_fit(job, job["description"], allow_partial=True)
            print(
                f"  fit: eligible={dec.eligible} score={dec.score_total} reasons={dec.reasons}"
            )
            _log_fit_evidence(dec)
            if i == 0 and not guard_verified(guard_stats):
                print(
                    "[live-dryrun] FAIL-CLOSED ABORT: interception installed but observed no traffic; refusing to open any application form."
                )
                return 5
            if not dec.eligible:
                print(
                    f"[live-dryrun] not eligible live ({dec.reasons}); trying next candidate..."
                )
                skipped.append(
                    {
                        "url": job.get("canonical_url"),
                        "reason": f"ineligible:{dec.reasons}",
                    }
                )
                continue
            if apply_attempts >= MAX_APPLY_ATTEMPTS:
                print(
                    "[live-dryrun] apply-attempt budget spent; stopping at this eligible job without opening its form."
                )
                form = {"kind": "none", "fields": [], "note": "apply budget spent"}
                break
            apply_attempts += 1
            print("\n=== 5. Open application form (no submit) ===")
            form = open_application_form(page, outdir_pre)
            print(f"  form outcome: {form['kind']} — {form['note']}")
            if form["kind"] == "form" and form["fields"]:
                break
            print(
                f"[live-dryrun] no fillable Wellfound form ({form['kind']}); trying next candidate..."
            )
            skipped.append(
                {
                    "url": job.get("canonical_url"),
                    "reason": f"form:{form['kind']}:{form['note']}",
                }
            )
            dec = None
            continue
        else:
            print(
                "[live-dryrun] STOP: no candidate with a fillable Wellfound form after live verification."
            )
            return 4
        if dec is None or form["kind"] != "form":
            print("[live-dryrun] STOP: no eligible job with a fillable form found.")
            return 4
        # --- record company LinkedIn discovery at first form fill ---
        from apps.wellfound_dom.company_linkedin import (
            CompanyLinkedinRegistry,
            discover_company_linkedin,
        )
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
        job_fit_reasons = dec.reasons
        job_fit_score = dec.score_total
        fields = form["fields"]
        print(f"  fields discovered: {len(fields)}")
        for f in fields[:30]:
            print(
                f"    - [{f['type']}/{f['tag']}] req={f['required']} q={f['question']!r}"
            )

        # --- profile evidence
        import json as _json

        profile = _json.loads(Path("config/profile.json").read_text(encoding="utf-8"))
        print("\n=== 6. Candidate evidence ===")
        print(
            f"  {profile.get('name')} | {profile.get('current_role')} @ {profile.get('current_company')} | {profile.get('university')} {profile.get('graduation_year')} | skills={', '.join((profile.get('programming_languages') or [])[:6])}"
        )

        # --- classify + answer each field
        from apps.wellfound_dom.answer_generator import (
            classify_question,
            generate_answer,
            validate_answer,
        )

        filled, unresolved, answers_log = [], [], []
        resume_path = Path(profile.get("resume_path") or "config/resume.pdf")
        for f in fields:
            q = f["question"]
            cat = classify_question(q)
            res = None
            try:
                res = generate_answer(q, job, char_limit=1000, llm_provider=provider)
            except Exception as exc:
                res = None
                print(f"    ! generator error for {q!r}: {type(exc).__name__}")
            answer = (getattr(res, "answer", "") or "").strip()
            source = getattr(res, "source", "unresolved")
            if not answer:
                # factual fallbacks already inside generator; mark unresolved, never guess
                unresolved.append(
                    {"question": q, "category": cat, "reason": "no grounded evidence"}
                )
                answers_log.append(
                    {
                        "question": q,
                        "category": cat,
                        "answer": "",
                        "source": "unresolved",
                        "evidence_refs": getattr(res, "evidence_refs", [])
                        if res
                        else [],
                        "validation": getattr(res, "validation", {}) if res else {},
                    }
                )
                continue
            answers_log.append(
                {
                    "question": q,
                    "category": cat,
                    "answer": answer,
                    "source": source,
                    "evidence_refs": getattr(res, "evidence_refs", []) if res else [],
                    "validation": getattr(res, "validation", {}) if res else {},
                }
            )

            # fill via stable selector (name/id preferred), read back, validate
            filled_ok, read_back = False, ""
            try:
                loc = None
                if f.get("name"):
                    loc = page.locator(f"{f['tag']}[name='{f['name']}']").first
                elif f.get("id"):
                    loc = page.locator(f"#{f['id']}").first
                if loc is not None and loc.count() and loc.is_visible():
                    tag = f["tag"]
                    if tag == "select":
                        try:
                            loc.select_option(label=answer)
                        except Exception:
                            pass  # keep unresolved rather than forcing wrong option
                    elif f["type"] in ("checkbox", "radio"):
                        pass  # consequential toggles are never auto-selected
                    else:
                        loc.fill(answer[:1000])
                    page.wait_for_timeout(300)
                    try:
                        read_back = (loc.input_value(timeout=2000) or "").strip()
                    except Exception:
                        read_back = ""
                    filled_ok = bool(read_back) and (
                        answer[:40].lower() in read_back.lower()
                        or read_back[:40].lower() in answer.lower()
                        or read_back == answer[: len(read_back)]
                    )
            except Exception as exc:
                print(f"    ! fill failed for {q!r}: {type(exc).__name__}")
            # resume upload
            if f["type"] == "file":
                try:
                    loc = page.locator("input[type='file']").first
                    if loc.count() and resume_path.exists():
                        loc.set_input_files(str(resume_path))
                        filled_ok, read_back = True, resume_path.name
                except Exception:
                    filled_ok = False
            if filled_ok:
                filled.append(
                    {
                        "question": q,
                        "answer": answer[:200],
                        "read_back": read_back[:200],
                    }
                )
            else:
                unresolved.append(
                    {
                        "question": q,
                        "category": cat,
                        "reason": "fill_unverified_or_unsupported_type",
                    }
                )

        # submit button: verify present-but-untouched
        submit_found = False
        for label in ("Submit Application", "Submit", "Send Application"):
            try:
                el = page.locator(f"button:has-text('{label}')").first
                if el.count() and el.is_visible():
                    submit_found = True
                    print(
                        f"  submit control '{label}': VISIBLE but NOT clicked (dry-run enforced)."
                    )
            except Exception:
                continue
        if not submit_found:
            print(
                "  submit control: not visible in current step (multi-step form or external apply)."
            )

        print("\n=== 7. Answers (form fields) ===")
        for a in answers_log:
            ok = (a.get("validation") or {}).get("ok", "?")
            print(
                f"  [{a['source']}|valid={ok}] {a['question'][:90]!r} -> {a['answer'][:160]!r}"
            )

        # --- supplementary role-specific answers (evidence for fit; not form fields)
        from apps.wellfound_dom.answer_generator import generate_answer as _gen

        company = job.get("company") or ""
        role = job.get("title") or ""
        supplementary: list[dict] = []
        if (
            provider is not None
            and company
            and role
            and len(job.get("description") or "") >= 50
        ):
            print(
                "\n=== 7b. Supplementary role-specific answers (via %s) ===" % llm_name
            )
            for sq in (
                f"Why do you want to join {company} as {role}?",
                f"Why are you a good fit for the {role} role at {company}?",
                f"Describe your relevant experience for the {role} role at {company}.",
            ):
                try:
                    res = _gen(sq, job, char_limit=1000, llm_provider=provider)
                except Exception as exc:
                    print(f"  ! supplementary generator error: {type(exc).__name__}")
                    res = None
                entry = {
                    "question": sq,
                    "answer": (getattr(res, "answer", "") or ""),
                    "source": getattr(res, "source", "unresolved"),
                    "category": getattr(res, "category", ""),
                    "evidence_refs": getattr(res, "evidence_refs", []) if res else [],
                    "validation": getattr(res, "validation", {}) if res else {},
                }
                supplementary.append(entry)
                ok = (entry["validation"] or {}).get("ok", "?")
                print(
                    f"  [{entry['source']}|valid={ok}] {sq[:80]!r} -> {entry['answer'][:200]!r}"
                )
        else:
            print(
                "\n  (supplementary answers skipped: no LLM provider or missing job evidence)"
            )

        # --- persist dry-run state (never 'applied')
        print("\n=== 8. Persist dry-run state ===")
        meta_update = {
            "live_dryrun": True,
            "dry_run_status": "prepared_unsubmitted",
            "llm_provider": llm_name,
            "llm_model": llm.get("model"),
            "llm_ok": llm.get("ok"),
            "llm_kind": llm.get("kind"),
            "llm_latency_ms": llm.get("latency_ms"),
            "fit_reasons": dec.reasons,
            "fit_score": dec.score_total,
            "fit_evidence": dec.evidence,
            "description_completeness": (
                "complete"
                if len(job["description"]) >= 2000
                else ("partial" if len(job["description"]) >= 50 else "unavailable")
            ),
            "answers": answers_log,
            "supplementary_answers": supplementary,
            "fields_discovered": len(fields),
            "fields_filled": len(filled),
            "fields_unresolved": unresolved,
            "form_scoped_to_dialog": bool(form.get("form_scoped")),
            "submit_clicked": False,
            "submission_protection": {
                "route_guard_installed": True,
                "guard_verified_requests_seen": guard_stats["seen"],
                "observed_posts": guard_stats["observed_posts"],
                "blocked_requests": guard_stats["blocked"],
                "submit_button_clicks": 0,
            },
            "submission_attempted": False,
            "submission_requests_blocked": guard_stats["blocked"],
            "review_checkpoint": "browser_left_open",
            "executed_at": datetime.now(timezone.utc).isoformat(),
        }
        if job.get("db_id"):
            try:
                from apps.discovery.models import DiscoveredJob as _DJ

                row = _DJ.objects.get(pk=job["db_id"])
                meta = dict(row.source_metadata or {})
                meta.update(meta_update)
                _DJ.objects.filter(pk=row.pk).update(
                    source_metadata=meta,
                    description=job["description"][:10000] or row.description,
                )
                print(
                    f"  DiscoveredJob[{row.pk}] metadata updated (status untouched: {row.status})."
                )
            except Exception as exc:
                print(
                    f"  ORM persist warning: {type(exc).__name__}: {exc}; trying raw sqlite fallback..."
                )
                try:
                    import sqlite3 as _sq

                    conn = _sq.connect("data/jobagent.db", timeout=20)
                    try:
                        cur = conn.execute(
                            "SELECT source_metadata, description FROM discovered_jobs WHERE id = ?",
                            (job["db_id"],),
                        )
                        prow = cur.fetchone()
                        base = {}
                        if prow and prow[0]:
                            try:
                                base = json.loads(prow[0])
                            except Exception:
                                base = {}
                        base.update(meta_update)
                        conn.execute(
                            "UPDATE discovered_jobs SET source_metadata = ?, description = ? WHERE id = ?",
                            (
                                json.dumps(base),
                                job["description"][:10000] or (prow[1] if prow else ""),
                                job["db_id"],
                            ),
                        )
                        conn.commit()
                    finally:
                        conn.close()
                    print(
                        f"  discovered_jobs[{job['db_id']}] metadata updated via sqlite fallback."
                    )
                except Exception as exc2:
                    print(
                        f"  persist failed: {type(exc2).__name__}: {exc2} (report file still written)"
                    )
        outdir = Path("data/wellfound_runs")
        outdir.mkdir(parents=True, exist_ok=True)
        report = {
            "job": {
                k: job.get(k)
                for k in (
                    "title",
                    "company",
                    "canonical_url",
                    "location",
                    "score",
                    "db_id",
                )
            },
            "skipped_candidates": skipped,
            "form_kind": form.get("kind"),
            "llm": {
                "provider": llm_name,
                **{
                    k: llm.get(k)
                    for k in (
                        "model",
                        "ok",
                        "kind",
                        "status_code",
                        "latency_ms",
                        "note",
                    )
                },
            },
            "fit": {
                "eligible": dec.eligible,
                "score": dec.score_total,
                "reasons": dec.reasons,
                "evidence": dec.evidence,
            },
            "form_scoped_to_dialog": bool(form.get("form_scoped")),
            "fields": {
                "discovered": len(fields),
                "filled": filled,
                "unresolved": unresolved,
            },
            "answers": answers_log,
            "supplementary_answers": supplementary,
            "dry_run": True,
            "submitted": False,
            "submission_attempted": False,
            "submission_protection": {
                "route_guard_installed": True,
                "guard_verified_requests_seen": guard_stats["seen"],
                "observed_posts": guard_stats["observed_posts"],
                "blocked_requests": guard_stats["blocked"],
                "submit_button_clicks": 0,
            },
            "executed_at": datetime.now(timezone.utc).isoformat(),
        }
        rpath = (
            outdir
            / f"live_dryrun_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.json"
        )
        rpath.write_text(json.dumps(report, indent=2)[:200000], encoding="utf-8")
        print(f"  report: {rpath}")
        try:
            page.screenshot(path=str(outdir / "live_dryrun_form.png"), full_page=False)
            print("  screenshot: live_dryrun_form.png")
        except Exception:
            pass

        print("\n=== REVIEW CHECKPOINT ===")
        print(f"  Job: {job['title']} @ {job['company']} ({job['canonical_url']})")
        print(
            f"  Filled: {len(filled)} | Unresolved: {len(unresolved)} | Submit clicked: NO | Application submitted: NO"
        )
        print("  The browser is LEFT OPEN on the filled form for your inspection.")
        print(
            f"  Guard: installed + verified ({guard_stats['seen']} requests seen, {guard_stats['continued']} continued)."
        )
        print(
            f"  Observed POST/PUT/PATCH to application hosts: {len(guard_stats['observed_posts'])}; blocked as submissions: {len(guard_stats['blocked'])}; submit clicks: 0."
        )
        if guard_stats["blocked"]:
            print("  WARNING: submission-like request(s) observed and BLOCKED:")
            for entry in guard_stats["blocked"][:5]:
                print(f"    - {entry}")
        if not args.no_pause:
            try:
                input(
                    "  Press ENTER to finish (browser stays open; close it manually)... "
                )
            except EOFError:
                pass
            if args.keep_open:
                print(
                    "[live-dryrun] Browser left open. Press Ctrl+C in this terminal when done inspecting."
                )
                try:
                    while True:
                        time.sleep(3600)
                except KeyboardInterrupt:
                    print(
                        "[live-dryrun] inspection done; closing driver (profile preserved)."
                    )
        print("CONFIRMATION: no application was submitted.")
        return 0
    finally:
        if args.keep_open and not args.no_pause:
            pass  # already handled above; close only after Ctrl+C
        elif args.keep_open and args.no_pause:
            print(
                "[live-dryrun] browser left open (close manually). Playwright driver kept alive by persistent process."
            )
        else:
            try:
                context.close()
            except Exception:
                pass
            try:
                pw.stop()
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
