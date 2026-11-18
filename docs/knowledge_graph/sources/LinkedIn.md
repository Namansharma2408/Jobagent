---
kind: source
generated: false
status: maintained
evidence_type: verified_from_source
---

# Source — LinkedIn

The LinkedIn board adapter and the LinkedIn-specific discovery mode.

## Adapter

`apps/jobboards/boards/linkedin_board.py:LinkedInBoard` — implements the
`JobBoard` contract (`login`, `stream_jobs`, `apply_to_job`, `stop`).

| Method | Line | Role |
| --- | --- | --- |
| `login` | 336 | Ensure the jobs page and a logged-in session |
| `ensure_jobs_page` | 229 | Navigate to the jobs search surface |
| `stream_jobs` | 439 | Yield `JobCard` objects |
| `apply_to_job` | 608 | Build a `DeterministicApplicationAgent` and run it |
| `_maybe_enqueue_external_application` | 754 | Route an external apply to the durable external queue |
| `_classify_jobs_session` | 147 | Classify the session state |
| `_is_challenge` | 135 | Protection detection |

Search and card extraction live in `apps/jobboards/search.py`:
`build_search_url`, `_extract_job_cards`, `_extract_job_links`,
`extract_job_detail`, `enrich_job_card`, `_collect_candidates`,
`_accept_candidate`, `_split_doubled_card_text`,
`_extract_description_by_heading`, `header_meta_from_detail`.

The search surface is a **two-pane layout**: the job cards carry their
own title, company and location. The scroll container is an inner
`overflow-y: auto` div, not the main window
(`_find_results_scroll_container`).

## Discovery-only mode

LinkedIn discovery is a distinct, supported mode that **never applies**.

```bash
python main.py --discover-only
python main.py --boards linkedin --discover-only --enrich --limit 5
python main.py --boards linkedin --limit 5 --allow-retry
```

`main.py:run_discovery_only` (`main.py:1540`):

- constructs the board context with `auto_submit=False` and `dry_run=True`,
- **never calls `apply_to_job`** and never takes a queue claim,
- records each job with `status='discovered'` in `applied_jobs_tracking`,
  deduplicating via `ever_seen`,
- reads the originating search keyword,
- honours the same remote-eligibility gates as the application pipeline,
- optionally opens each detail page for the full description
  (`--enrich`); a page failure records the card with empty fields rather
  than aborting the run.

### CLI guards

| Guard | Rule |
| --- | --- |
| `--discover-only` + `--auto-submit` | Rejected |
| `--enrich` without `--discover-only` | Rejected |
| `--allow-retry` | The **only** thing that re-attempts a `discovered` row. A plain run and an unseen-only run skip them |
| Checkpoint / auth wall / 429 | `LinkedInProtectionError` is raised and the run stops — detection only, never a bypass |

## Identity and dedup

The LinkedIn path uses `applied_jobs_tracking`, **not** `discovered_jobs`:

- `job_id` — the LinkedIn board job id (primary key).
- `canonical_url` — `SQLiteAppliedJobsLogger._canonical_url`: lowercase
  scheme and host, trailing `/` stripped, `utm_*` / `trk` / `ref` /
  `source` / `trackingid` query parameters dropped, remaining query
  sorted.
- `identity_fingerprint` —
  `SQLiteAppliedJobsLogger._identity_fingerprint(company, title, location)`
  = sha256 of the three casefolded, whitespace-collapsed values joined
  by `|`. Empty when any of the three is missing.

The `apps.discovery.identity` rules (`provider` + `external_job_id`) apply
to the ATS path, not to this one. See [[docs/knowledge_graph/DATA_MODEL]] and
[[docs/knowledge_graph/decisions/ADR-0002]].

## Protection handling

- `apps/browser/detector.is_security_challenge` validates actual
  challenge content, not just URL markers.
- `apps/pacing/linkedin.py` holds the LinkedIn-specific protection
  detection used by the outreach workflow.
- `LinkedInProtectionError` stops the run. **There is no bypass code in
  this repository.** The operator resolves the protection manually in
  `data/browser_profile/`.

## Authentication

`apps/authagent/auth.py:LinkedInAuth` — `start`, `stop`, `login`,
`_is_logged_in`, `_is_challenge`, `_manual_challenge`.

When the board's site-specific flow fails,
`apps/authagent/auth_universal.py:universal_login_fallback()` runs the
generic engine against whatever page is open.

## Tests

| Test | Focus |
| --- | --- |
| `tests/test_linkedin_board.py` | Adapter behaviour |
| `tests/test_linkedin_discovery.py` | Discovery semantics |
| `tests/test_linkedin_discovery_integration.py` | End-to-end discovery |
| `tests/test_linkedin_dom_fixtures.py` | DOM extraction against `tests/fixtures/linkedin_cards*.html` |
| `tests/browser/test_profile_policy.py` | Fixed browser profile policy |
| `tests/browser/test_identity.py` | Required account verification |
| `tests/test_board_adapters.py` | Cross-adapter contract |
| `tests/test_browser_manager.py` | Browser lifecycle (e2e) |

## Verification status

| Claim | Status |
| --- | --- |
| The adapter exists, is registered and implements the contract | `verified_from_source` |
| The discovery-only invariants hold | `verified_from_source` (code) + `verified_by_test` |
| The DOM extraction handles the two-pane card layout | `verified_by_test` (fixture-based) |
| The live page layout today | `documented_not_recently_verified` — `docs/linkedin_jobs_integration_report.md` records live runs, but they were not repeated while building this graph |

## Existing documentation

- `docs/linkedin_jobs_integration.md` — the integration design.
- `docs/linkedin_jobs_integration_report.md` — the live-run report.
- `docs/browser_profile.md` — the persistent profile.
- `COMMANDS.md` — the exact CLI invocations.

## Related

- [[docs/knowledge_graph/systems/Browser]] — profiles and authentication.
- [[docs/knowledge_graph/systems/Discovery]] — Path B.
- [[docs/knowledge_graph/SAFETY_AND_POLICIES]] #S8, #S9, #S10.
