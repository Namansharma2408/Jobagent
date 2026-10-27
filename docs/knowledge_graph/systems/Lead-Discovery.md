---
kind: architecture
generated: false
status: maintained
evidence_type: verified_from_source
---

# System — Lead discovery

Finding the people who hire software engineers: engineering managers,
technical recruiters and (at qualifying companies) founders and CTOs.
The subsystem discovers contacts from **authorized** sources, validates
them, deduplicates them, ranks them and exports them.

It is deliberately separate from [[docs/knowledge_graph/systems/Discovery]]:
that system finds *jobs*, this one finds *people*, and it never applies
to anything and never sends a message.

## Pipeline

```text
config/leadgen.yaml
   |
   v
queries.plan_queries()          narrow queries: persona x country x title family
   |                            (native filters for location/title/seniority/
   |                             industry/company size)
   v
acquisition.run_*_stage()       bounded pipeline: jobs, checkpoints, budgets,
   |                            target stop, per-batch integrity check
   v
sources/*.py                    csv_import (manual) - operator_store (manual)
   |                            licensed_api (generic) - web_discovery
   |                            (permitted public pages)
   |                            -> RawContactRecord / RawCompanyRecord
   v
service.import_records()        validate -> company -> persona -> upsert -> provenance
   |
   v
service.deduplicate_contacts()   source id -> profile URL -> name+company+title -> fuzzy
   |
   v
service.score_contacts()         0-100 lead score (hard gates evaluated separately)
   |
   v
exports.py                      contacts.csv - contacts.xlsx - companies.csv
                                candidates.csv - review_queue.csv
                                discovery_report.json
```

### Acquisition stages

`apps/leadgen/acquisition.py` owns the bounded pipeline. Four stages
run in order and each is independently selectable
(`import_contacts --stages ...`):

| Stage | Action | Cost |
| --- | --- | --- |
| `companies` | employer pages -> `Company` rows | one request per page |
| `people` | profile URLs -> contacts | one request per result page |
| `company_enrich` | fill a missing employee count -> propagate to contacts | one request per employer |
| `enrich` | fill a missing profile URL / real name | one request per person |

Every stage stops at the **target** (unique *eligible* contacts, never
raw results) or at a **budget** limit (`max_records`, `max_requests`,
`max_seconds`, `max_pages`; `max_credits` only for a metered source),
and reports why it
stopped (`target_reached`, `budget_exhausted`, `plan_exhausted`).
Each page is written inside a transaction and followed by a database
integrity check. The resume checkpoint (the next page) is persisted on
the query registry row and in the ledger entry, so an interrupted run
continues instead of restarting.

## Modules

| Module | Role |
| --- | --- |
| `apps/leadgen/models.py` | `Company`, `Contact`, `ContactSourceRecord`, `SearchQueryRecord`, `DiscoveryLedgerEntry`, `ReviewItem`; `Contact.objects.eligible()` (the SQL twin of `Contact.is_eligible`) |
| `apps/leadgen/config.py` | `config/leadgen.yaml` loader; target/budget/size-band settings; secrets by environment-variable name only |
| `apps/leadgen/geo.py` | Country metadata (name/ISO/region/aliases), ambiguity handling |
| `apps/leadgen/personas.py` | Evidence-based title classification (Tier A/B/C) + precision guards |
| `apps/leadgen/companies.py` | Size bands, eligibility, industry fit, identity resolution |
| `apps/leadgen/queries.py` | Query templates, dialects, global search matrix |
| `apps/leadgen/validation.py` | Profile URL, employment recency, hiring evidence, verdicts |
| `apps/leadgen/dedup.py` | Duplicate hierarchy and fuzzy matching |
| `apps/leadgen/scoring.py` | Lead score + hard gates |
| `apps/leadgen/service.py` | Import / revalidate / dedup / score / company upsert (the write path) |
| `apps/leadgen/discovery.py` | Plan execution, ledger, resume (generic adapter path) |
| `apps/leadgen/acquisition.py` | The bounded, resumable acquisition pipeline and its stages |
| `apps/leadgen/exports.py` | CSV/XLSX exports, filters, formula-injection guard, output verification |
| `apps/leadgen/outreach.py` | Message drafts, outreach workflow state machine |
| `apps/leadgen/sources/` | Adapter contract, manual CSV import, operator-store import, generic licensed API, web discovery (robots guard, rate limiter, permitted-page parsers) |
| `apps/leadgen/management/commands/` | `check_sources`, `configure_sources`, `generate_search_plan`, `import_contacts`, `validate_contacts`, `deduplicate_contacts`, `score_contacts`, `show_discovery_report`, `export_contacts`, `export_review_queue`, `prepare_outreach` |

## Sources

| Source | Type | Basis | Automatic? |
| --- | --- | --- | --- |
| `csv_import` | `csv_import` | `user_provided_export` | no (manual import) |
| `linkedin_export` | `linkedin_export` | `user_provided_export` | no (manual import) |
| `operator_store` | `operator_store` | `user_provided_export` | no (manual import) |
| `licensed_api` | `licensed_api` | `licensed_provider` | yes |
| `web_discovery` | `web_discovery` | `public_web` | yes |
| `index_duckduckgo_html` | `index_duckduckgo_html` | `public_web` | yes |
| `index_duckduckgo_lite` | `index_duckduckgo_lite` | `public_web` | yes |
| `index_mwmbl` | `index_mwmbl` | `public_web` | yes |
| `index_searxng` | `index_searxng` | `public_web` | yes |
| `wikipedia_directory` | `wikipedia_directory` | `public_web` | yes |

`operator_store` reads the records the project already collected with
the operator's own authorized session (the `linkedin_people_candidates`
table); it performs **no new collection**.

`web_discovery` reads **permitted public pages** and needs no
credential. It has two channels: a public search index (only the
result title and snippet are read; the profile page itself is never
requested) and a company's **own public team page** (the company
publishes the name, the role and the profile link itself). The
employer size is a separate stage, resolved from a permitted public
source and recorded with its source and observation time.

The **shared web toolkit** (`apps/leadgen/sources/web_toolkit.py`) holds
the transport, the robots enforcement and the parsers that every
public source uses, so the compliance layer is one audited layer and
not one copy per source. Each public search index is its **own
adapter** (`apps/leadgen/sources/public_indexes.py`) with its own
capability check, its own request rate and its own report: one index
that refuses automated access never stops the others.

`wikipedia_directory` (`apps/leadgen/sources/wikipedia_directory.py`)
is the **employer** directory: it reads the public category listings of
the encyclopedia (an industry by country), each employer article (the
website, the headquarters, often the employee count) and the public
item page (the employee count, the official website, the country). It
produces employers, never people. Its output feeds the company-site
channel, which is what gives the run its worldwide, industry-wide
company list.

Its rules are enforced in code: `robots.txt` is read at runtime for
every host and a disallowed path is never requested; a host that
refuses automated access raises `SourceBlockedError` and is reported as
**blocked** (never retried, never worked around with another identity,
proxy or account); an access-protection page is a **soft** refusal
(`SourceAccessDeniedError`) that is retried with a bounded backoff and
escalated to *blocked* when it persists; every request is rate limited
per host; a 403 / 404 is permanent, a 429 and a 5xx are transient; no
email address and no phone number is collected; and a profile URL
without a verifiable name stays a candidate that is queued for review.

`check_sources` verifies a source **before** a run: enabled,
permission basis, credential present (by name only), and - for an API
source - that the provider accepts the credential and exposes the
endpoint. For a public web source it also reports the **observed**
access facts: the hostname, the HTTP status and the failure category
of a refusal. It exits non-zero when a configured automatic source is
unusable.

## Eligibility is not scoring

`Contact.is_eligible` requires a persona, a company inside the
configured size range, no opt-out flag, an unmasked name and a current
role. The lead score is a ranking signal only; a high score never
rescues a failed size requirement
(`apps/leadgen/scoring.py:score_contact`).

The same rules exist twice on purpose: `Contact.is_eligible` (single
rows) and `Contact.objects.eligible()` (bulk work, exports, the target
counter). They must agree, and a test asserts that they do.

An **unverifiable** company size yields `unknown`, not `eligible`: the
contact is kept, goes to the review queue and is excluded from the
eligible count.

## Persona rules

A persona is assigned only when a title matches an explicit pattern
(`apps/leadgen/personas.py`). A title that merely contains "manager"
(`Product Manager`, `Engineering Program Manager`) is **not** a hiring
decision-maker - it is either unclassified or queued for review.
Adjacent titles and historical titles (`Former Engineering Manager`)
are queued for review, not promoted.

Two precision guards were added after a real-data pilot:
`non_technical_domain` ("Business Development Manager" is not a
technical hiring manager) and `title_names_another_role` ("Chief of
Staff to CEO" is not the CEO).

## Compliance invariants (all enforced in code)

| Rule | Enforced by |
| --- | --- |
| No profile scraping, no search-limit bypass | no adapter requests a profile page; `csv_import` refuses automatic execution (`SourceRestrictedError`) |
| Only permitted public pages | `apps/leadgen/sources/web_discovery.py`: robots directives are read at runtime, a refusal raises `SourceBlockedError` |
| No evasion of an access restriction | a blocked host is skipped for the run; no identity, proxy or account rotation exists in the code |
| No bulk automated messaging | `apps/leadgen/outreach.py` only writes drafts; `prepare_outreach` never sends |
| Restricted sources are manual-only | `ContactSourceAdapter.assert_can_execute` |
| Provenance on every record | `leadgen_contact_sources` (source, record id, permission basis, payload hash) |
| Opt-out is terminal | `opt_out` / `do_not_contact` excluded from exports and drafts; suppression list honoured on import |
| No secrets in the repo or the logs | the config stores an *environment variable name*; the CLI prints `credential=present|absent` |

## Data model notes

* `leadgen_companies.key` is the identity key (`domain:<host>` when a
  domain is known, otherwise `name:<normalized>`), so a brand and its
  parent do not become two employers.
* `leadgen_contacts.duplicate_group_id` + `merged_into` + the notes
  column form the duplicate audit trail; the primary record of a group
  is chosen by source reliability, then recency, then completeness.
* `leadgen_discovery_ledger` holds one row per query execution with the
  counters, the errors, the rate-limit flag and the resume checkpoint.

## Evidence

`verified_from_source` - the modules above were read while writing
this note. `verified_by_test` - `tests/test_leadgen_*.py` covers the
persona rules, the size boundaries (49/50/5000/5001), the unknown size,
conflicting employee counts, the dedup hierarchy, identical names,
Unicode names, ambiguous locations, malformed CSV rows, CSV formula
injection, exports of zero and of 10 000 contacts, opt-out enforcement,
rate limiting and unauthorized source access.

`verified_by_test` (acquisition) - `tests/test_leadgen_web_discovery.py`
covers the removal of the former paid provider, the registration of the
web source, the parsing of a permitted result page, malformed and
non-profile URLs, duplicate profile URLs, a record without a name, an
empty page, the index's access-protection page, 403 / 404 / 429 / 5xx,
robots enforcement, the request and record budgets, the stop condition,
resumption, idempotent re-runs, a failed transaction, the size
boundaries, the provenance, the export consistency and the suppression
list. `tests/test_leadgen_acquisition.py` covers the persistence, the
provenance, the target stop, the request / record / credit budgets,
resumption from a checkpoint, idempotent re-runs, cross-source merging,
suppression, a failed transaction and the company-size enrichment.
`tests/test_leadgen_operator_store.py` covers the operator-store
import.

## Limits

* The number of eligible contacts depends entirely on the sources the
  operator is authorized to use, **and** on whether those sources
  report an employee count. A contact whose employer's size is unknown
  is stored but never counted as eligible.
* `licensed_api` is a generic adapter: an endpoint, a field map and a
  pagination style are configuration, but a provider that does not
  document a people-search API cannot be used.
* The volume of the `web_discovery` channels is bounded by what the
  public pages publish. The company channel needs a company whose own
  site lists its people *and* publishes their profile links, so its
  yield per company is low and it is not a substitute for a
  people-search index.
* A public search index that refuses automated access (an access
  protection page, a 403) makes the channel **blocked**; the
  operator-assisted workflow (saved result pages, `index:
  operator_html`) is the documented fallback.
* Employee counts are only as good as the source that reported them;
  a reported range is kept as a range and marked `approximate`.
