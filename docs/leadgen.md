# Lead discovery — hiring managers & technical recruiters

`apps/leadgen/` discovers, validates, ranks, stores and exports
professional contacts who influence software-engineering hiring:
engineering managers and directors (Tier A), technical recruiters and
TA partners (Tier B), and founders / CTOs at qualifying companies
(Tier C).

It is a **contact database**, not a messaging tool. It prepares
individualized outreach drafts for a human to review and send; it never
sends anything itself.

---

## 1. What the system does

```text
authorized source ──▶ raw records ──▶ validate ──▶ resolve company
                              │                          │
                              ▼                          ▼
                    query registry + ledger      persona classification
                              │                          │
                              ▼                          ▼
                      contacts + provenance ──▶ dedup ──▶ lead score
                                                          │
                                                          ▼
                                     contacts.csv / contacts.xlsx / review queue
```

Every stage is auditable:

| Stage | Where | What it guarantees |
| --- | --- | --- |
| Plan | `apps/leadgen/queries.py` | narrow queries, native filters, one persona × one geography |
| Acquire | `apps/leadgen/sources/` | only configured, authorized sources; manual import for restricted sources |
| Validate | `apps/leadgen/validation.py` | profile URL, employment recency, company size, hiring evidence |
| Classify | `apps/leadgen/personas.py` | evidence-based persona; no "manager means decision-maker" guessing |
| Company | `apps/leadgen/companies.py` | size bands, industry fit, parent/brand resolution |
| Dedup | `apps/leadgen/dedup.py` | source id → profile URL → name+company+title → fuzzy (company must match) |
| Score | `apps/leadgen/scoring.py` | configurable 0-100, hard gates evaluated separately |
| Export | `apps/leadgen/exports.py` | CSV + XLSX, formula-injection safe, opt-out enforced |

---

## 2. Compliance contract

The subsystem enforces these rules in code (each has a test):

* **No profile scraping.** There is no adapter that fetches a LinkedIn
  profile page. A professional profile URL is either taken from a
  *manual export* the operator produced from their own authorized
  session (`--source linkedin_export --file <export.csv>`) or from a
  **public page that publishes it** (a company's own team page).
* **Only permitted public sources.** The web source reads
  `robots.txt` at runtime for every host and never requests a path the
  directives disallow. A host that refuses automated access is
  reported as **blocked** — it is not retried, and no identity, proxy
  or account is rotated to get around it.
* **No search-limit bypass, no CAPTCHA handling, no evasion.**
* **No bulk automated messaging.** `prepare_outreach` writes drafts to
  a JSON file for a human to review and send.
* **No email addresses and no phone numbers** are collected, stored or
  exported by the web source.
* **Restricted sources refuse automatic execution.** A source without
  `bulk_extraction_allowed: true` raises `SourceRestrictedError` and
  points at the manual import workflow.
* **Provenance on every record.** `leadgen_contact_sources` stores the
  source, the source record id, the permission basis and a payload
  hash.
* **Opt-out is terminal.** `opt_out` / `do_not_contact` contacts are
  excluded from exports and never drafted; an import that matches the
  suppression list (`data/leadgen_suppressions.csv`, see
  `docs/leadgen/suppressions_example.csv`) is not stored.
* **No secrets in the repository or the logs.** A source names the
  *environment variable* that holds its credential; the CLI prints
  `credential=present|absent`, never the value. The web source needs
  no credential at all.

---

## 3. Configuration

`config/leadgen.yaml` (copy from `config/leadgen.example.yaml`).
Override the path with `--config` or `LEADGEN_CONFIG`.

```yaml
company_size:
  min_employees: 50
  max_employees: 5000
  bands: [50-200, 201-500, 501-1000, 1001-5000]   # one job per band
target:
  minimum: 2000          # the report's "meets_minimum"
  maximum: 10000
  default: 5000          # the run stops here
budget:
  max_records: 5000
  max_requests: 600
  max_seconds: 3600
geography:
  regions: [North America, Latin America, Europe, Middle East & Africa, Asia-Pacific]
  countries: []          # empty = every supported country
personas: [tier_a_direct_technical_hiring, tier_b_technical_recruitment, tier_c_leadership]
scoring:
  weights:
    hiring_influence: 30
    company_size_eligible: 20
    hiring_evidence: 15
    industry_relevance: 10
    role_verification: 10
    hiring_responsibility: 10
    outreach_context: 5
sources:
  - name: csv_import
    type: csv_import
    permission_basis: user_provided_export
  - name: operator_store
    type: operator_store
    permission_basis: user_provided_export
    store_path: data/jobagent.db
    table: linkedin_people_candidates
  - name: web_discovery
    type: web_discovery
    permission_basis: public_web
    index: duckduckgo_html
    index_url: https://html.duckduckgo.com/html/
    user_agent: JobAgent-leadgen/1.0 (+https://github.com/jobagent/leadgen)
    min_interval: 10
    wikipedia_url: https://en.wikipedia.org/wiki/
  - name: licensed_api
    type: licensed_api
    token_env: LEADGEN_LICENSED_API_TOKEN   # the value stays in the environment
```

### 3.1 The web discovery source

`web_discovery` finds **publicly indexed professional profile URLs**
and the public professional information that identifies the person.
It needs no credential, no account and no paid provider.

Two discovery channels, both of them permitted public pages:

| Channel | What it reads | What it must not do |
| --- | --- | --- |
| `search_index` | a public web search index (DuckDuckGo's no-JavaScript endpoint by default, a self-hosted SearxNG optionally). Only the **result title and snippet** are read. | request the profile page itself; work around the index's access protection |
| `company_site` | a company's **own public website** (its team / about / leadership page). Companies publish their people's names, roles and profile links themselves. | request a page the company's robots directives disallow |

The company-site channel is a **bounded walk**: it starts at the
company's home page, collects the team pages it links (and the
conventional ones it does not), follows the team's own navigation up to
`max_pages` documents per company and extracts the profile links the
company itself publishes. The walk state lives in the adapter, so an
interrupted run continues where it stopped.

The employer size is a **separate stage**. It comes from a permitted
public source and the evidence is recorded with its source and the
time it was observed:

| Source | What it states | Confidence |
| --- | --- | --- |
| the employer's public article (Wikipedia) | the employee count in the infobox | `exact` (or `approximate` for a range) |
| the employer's public item page (Wikidata) | the employee count, the official website and the country | `exact` |
| the employer's own public page | the company's own statement about its size | `approximate` |

A company whose size cannot be established keeps an **unknown** size:
it is retained as a candidate, it is excluded from the verified
eligible count, and it goes to the review queue. Size is never
inferred from popularity, page design or the number of search results.

The adapter fails fast and never looks like an empty success:

* a path that `robots.txt` disallows → `SourceBlockedError`, the host
  is not requested;
* an access-protection page from the index → a **soft refusal**
  (`SourceAccessDeniedError`): the request is retried with a bounded
  exponential backoff (the source asked us to slow down), and when the
  refusals persist the source reports itself as **blocked** with the
  hostname, the HTTP status and the failure category. The announced
  user-agent is never changed to get a different answer;
* a 403 → `UnauthorizedAccessError`, the host is blocked for the run;
* a 404 → `SourceProtocolError` (not retried);
* a 429 → rate-limit error with the provider's `Retry-After` hint;
* a 5xx → a transient error, retried with exponential backoff.

Every request is rate limited per host (`min_interval`, default 10 s),
the run is bounded by the budget, and every job keeps a checkpoint so
an interrupted run resumes instead of starting over.

```bash
python manage.py check_sources --source web_discovery   # probes the index
python manage.py check_sources --source web_discovery --offline   # local checks only
```

**The operator-assisted workflow.** When a public search index does
not permit automated collection from the operator's network, the
operator may search in their **own browser** and save the result page.
The adapter reads those saved pages from a local directory with the
same parser:

```yaml
sources:
  - name: web_discovery
    type: web_discovery
    index: operator_html
    index_url: data/leadgen_result_pages      # a directory of saved .html files
```

Nothing is fetched from the search engine in that mode: the directory is
the only input, so the operator decides what is collected and when.

### 3.1a The independent public sources

Every permitted public source is an **independent adapter** with its
own capability check, its own request rate and its own report. One
source that refuses automated access never stops the others.

| Source | Type | What it reads | Published access rules |
| --- | --- | --- | --- |
| DuckDuckGo (HTML) | `index_duckduckgo_html` | the result title and snippet | `robots.txt` allows every path; the index may still answer with its own access-protection page |
| DuckDuckGo (lite) | `index_duckduckgo_lite` | the result title and snippet | as above, different markup |
| MWMBL | `index_mwmbl` | the result title and extract | no `robots.txt` at all (unrestricted per RFC 9309); the index is small and does not understand `site:` |
| SearxNG (self-hosted) | `index_searxng` | JSON or HTML results | the instance the operator runs; public instances answer with a rate limit or a browser check, which is **reported**, never bypassed |
| Wikipedia / Wikidata | `wikipedia_directory` | the **employers** of an industry and a country, their website, their employee count and their country | `robots.txt` allows `/wiki/...` and disallows `/w/`, `/api/` and `/wiki/Special:` — only the allowed paths are ever requested |

Indexes whose published rules forbid retrieval (`/search` disallowed in
`robots.txt`) are deliberately **not implemented**. They are listed in
the source-yield report as rejected candidates with the reason, so the
decision is visible instead of hidden.

**The observed access result (2026-10-21, this host).** The public
indexes answer, they do not refuse the *path*:

| Host | HTTP | What it answered |
| --- | --- | --- |
| `html.duckduckgo.com` | 202 | its own access-protection page (`anomaly` marker) - a *soft* refusal |
| `html.duckduckgo.com` | 403 | a hard refusal after sustained use |
| `html.duckduckgo.com` | 200 | a single isolated query still succeeds (10 results) |
| `lite.duckduckgo.com` | 202 / 403 | the access-protection page, then a hard refusal |
| `mwmbl.org` | 200 | answers, but its index holds no `site:`-restricted results |
| the public SearxNG instances | 429 / 403 | a rate limit or a browser check |

The adapter therefore retries a protection page with a bounded
exponential backoff, escalates to *blocked* when the refusals persist
and reports the hostname, the HTTP status and the failure category.
It never changes the announced user-agent, never rotates an identity
or a proxy and never solves a challenge.


```bash
python manage.py check_sources --source index_duckduckgo_html
python manage.py check_sources --source wikipedia_directory
python manage.py import_contacts --source wikipedia_directory --stages companies \
    --categories "Category:Software companies by country"
```

### 3.1b The employer directory

`wikipedia_directory` answers the question the people channels need:
*which employers exist in this industry and in this country?*

* the **category page** of the public encyclopedia lists them (the
  category tree of software companies lists an industry by country);
* each **article page** states the employer's website, its
  headquarters and, often, its employee count;
* the **item page** (Wikidata) states the employee count, the official
  website and the country.

Every fact is stored with the URL it was observed at and the time it
was observed. The directory produces **employers only** - it never
produces a person and it never fetches a profile page.

The harvested employers then feed the company-site channel:

```bash
python manage.py import_contacts --source wikipedia_directory --stages companies \
    --categories "Category:Software companies by country"
python manage.py import_contacts --source web_discovery --stages people \
    --from-database --require-size
```


### 3.2 The operator store

`operator_store` imports the records the project already collected with
the **operator's own authorized session** (the `linkedin_people_candidates`
table in `data/jobagent.db`). It performs no new collection: it
normalizes what is already there. The permission basis is
`user_provided_export`, and it is a manual source — it can never run
automatically.

Country metadata (name, ISO code, region, aliases) lives in
`apps/leadgen/geo.py`; the matrix is data, not a closed set — an
unlisted country still resolves, it is simply reported as `unknown`.

---

## 4. Commands

Every command exists in an underscore and a hyphen spelling
(`configure_sources` / `configure-sources`).

```bash
# Inspect and change the authorized sources
python manage.py configure_sources list
python manage.py configure_sources add --name licensed_api --type licensed_api \
    --permission-basis licensed_provider --token-env LEADGEN_LICENSED_API_TOKEN
python manage.py configure_sources disable --name licensed_api

# Verify that the sources can actually be used (fails fast, exits non-zero)
python manage.py check_sources
python manage.py check_sources --source web_discovery
python manage.py check_sources --source web_discovery --offline   # local checks only

# Build the global query plan (narrow queries, one persona per country)
python manage.py generate_search_plan --source web_discovery --dry-run
python manage.py generate_search_plan --source web_discovery \
    --personas tier_a_direct_technical_hiring --regions Europe,Asia-Pacific

# Import (manual sources)
python manage.py import_contacts --source csv_import --file docs/leadgen/sample_contacts.csv
python manage.py import_contacts --source linkedin_export --file ~/exports/sales_navigator.csv
python manage.py import_contacts --source operator_store          # the operator's own store

# Import (web discovery, resumable, budgeted)
python manage.py import_contacts --source web_discovery --stages people
python manage.py import_contacts --source web_discovery --stages company_enrich
python manage.py import_contacts --source web_discovery --stages people --resume
python manage.py import_contacts --source web_discovery --target 5000 \
    --max-records 5000 --max-requests 600 --max-seconds 3600

# Import (the public team pages of a given company list)
python manage.py import_contacts --source web_discovery --stages people \
    --company-list data/leadgen_companies.csv

# Validate, deduplicate, score
python manage.py validate_contacts --all
python manage.py deduplicate_contacts
python manage.py score_contacts

# Report and exports
python manage.py show_discovery_report
python manage.py show_discovery_report --json --out data/leadgen_exports/discovery_report.json
python manage.py export_contacts --companies --candidates --review-queue --report \
    --output-dir data/leadgen_exports
python manage.py export_review_queue --output-dir data/leadgen_exports

# Filtered exports
python manage.py export_contacts --country Germany --persona tier_a_direct_technical_hiring
python manage.py export_contacts --min-employees 51 --max-employees 1000 --min-lead-score 70
python manage.py export_contacts --verification-status verified --hiring-relevance active_hiring
python manage.py export_contacts --all-contacts          # every row, not only the eligible ones

# Outreach preparation (drafts only - nothing is sent)
python manage.py prepare_outreach --limit 50
```

Exit codes: `0` on success, non-zero when a command fails (unknown
source, missing import file, failed queries, an unusable source).
`--dry-run` is available on every command that writes.

### 4.1 The acquisition stages

`import_contacts` with the web source runs a **bounded, resumable**
pipeline. The stages are selected with `--stages`:

| Stage | What it does | Cost |
| --- | --- | --- |
| `companies` | discovers employer pages (name, public company profile URL) | one request per page |
| `people` | discovers people (profile URL, name, title, employer) | one request per result page |
| `company_enrich` | fills the missing employee count of known employers | one request per employer |
| `enrich` | fills the missing profile URL / real name of known people | one request per person |

Every stage is bounded by the configured budget (`budget:` in
`config/leadgen.yaml`, overridable per run with `--max-records`,
`--max-requests`, `--max-seconds`). The run stops as soon as the
number of **unique eligible** contacts reaches the target
(`target.default`, 5000) and it always reports why it stopped
(`target_reached`, `budget_exhausted`, `plan_exhausted`).

An interrupted run resumes from the persisted checkpoint: the page
number is stored on the query registry row and in the ledger entry, and
`--resume` continues from there. Re-running a completed query is a
no-op, and re-importing a record updates it instead of duplicating it.

The **company list** (`--company-list`) selects the companies whose
public pages are harvested. It is a CSV or JSON file with at least a
`name` column; `website`, `country` and `region` are optional. Without
a website the adapter looks the company up in the public article index
— only for a properly written company name, because a slug would too
easily resolve to a different employer.

```csv
name,website,region,country
Analytical Engines,https://analytical-engines.example,Europe,Germany
```

A company only yields contacts when its own site lists its people
*and* publishes their profile links. Many sites publish the names and
roles but no link, and the LinkedIn *company* page is not a person
profile — neither is recorded as one.


---

## 5. Output files

Written to `data/leadgen_exports/` (git-ignored):

| File | Content |
| --- | --- |
| `contacts.csv` | UTF-8 with BOM (Excel/Sheets), formula-injection safe — **eligible contacts only** |
| `contacts.xlsx` | frozen header row, autofilter, tuned column widths — **eligible contacts only** |
| `companies.csv` | one row per unique company with its size evidence |
| `candidates.csv` | the contacts that are not yet eligible (written with `--candidates`) |
| `review_queue.csv` | records that need a human decision |
| `discovery_report.json` | coverage, counts, errors, data-quality statistics, the eligibility audit |
| `source_yield_report.json` / `source_yield.csv` | which source produced which profile URLs (written with `manage.py source_yield_report`) |
| `outreach_drafts.json` | individualized drafts for manual sending |

The primary export contains only the **eligible** contacts. Everything
else is available separately (`--candidates`, `--review-queue`,
`--all-contacts`), so an ineligible record is never mixed into the
main list by accident. Every written file is re-opened and checked
(header, row count, column count) before the command reports success.

### 5.1 The discovery metrics

Every execution writes its own metrics into the discovery ledger
(`leadgen_discovery_ledger.metrics`):

| Metric | What it counts |
| --- | --- |
| `requests` | the HTTP requests the execution made |
| `pages` | the public documents it fetched |
| `raw_urls` | the URLs the source exposed |
| `valid_linkedin_urls` | the URLs that are professional profile URLs |
| `unique_profiles` | the distinct profiles the source has seen |
| `named_profiles` | the profiles that carry a verifiable name |
| `relevant_roles` | the profiles whose role classifies as a hiring manager |
| `resolved_companies` | the employers the execution resolved |
| `verified_company_sizes` | the employers whose size was verified |

The counters are **per execution**, not run totals, and they are
additive across the ledger. `manage.py source_yield_report` aggregates
them per source and adds the access verdict (the hostname, the HTTP
status and the failure category of the last refusal), so a source that
produces mostly irrelevant pages or URL-only candidates is visible
rather than hidden.

### 5.2 The eligibility audit

`discovery_report.json` contains an `eligibility_audit` section. It
re-checks **every eligible contact** against the hard gates:

* a valid professional profile URL (the documented profile path);
* a relevant hiring role (Tier A, B or C);
* a resolved employer (not "Unknown company");
* verified company-size evidence inside 50-5000, with the URL it was
  observed at.

`ok: false` with a `details` list means an eligible row does not hold
up — the report states it instead of hiding it.


### Input columns (CSV import)

The importer accepts a wide set of header spellings; the canonical
names are: `first_name`, `last_name`, `full_name`, `current_job_title`,
`profile_url`, `current_company_name`, `company_website`,
`company_linkedin_url`, `location`, `country`, `region`, `city`,
`company_country`, `company_region`, `industry`, `employee_count_exact`
(a number *or* a range such as `51-200`), `active_job_postings_url`,
`relevant_job_families`, `public_professional_contact_channel`,
`source_record_id`, `source_url`, `notes`. Unknown columns are ignored;
a row without a name is reported as an error and skipped.

`company_country` (the employer's headquarters) is stored **separately**
from the contact's own `country` — a remote role does not imply that the
hiring manager is in the same country.

---

## 6. Scoring and eligibility

The lead score is a 0-100 ranking signal. Eligibility is a separate,
hard gate:

* persona must be Tier A, B or C;
* company size must be inside 50-5000 (verified) — a company whose
  size cannot be verified is **not** eligible, it goes to review;
* the record must not be opted out;
* the name must not be masked by the source (`name_obfuscated`);
* the role must be current — a historical title ("Former CTO") is not
  an active hiring decision-maker.

A score of 95 with an unverified company size is **not** eligible.

The same rules are implemented twice on purpose: once as the
`Contact.is_eligible` property (single rows) and once as the
`Contact.objects.eligible()` queryset (bulk work, exports, the target
counter). They must agree; a test asserts that they do.

A contact whose employer's size is unknown is **kept**: it is a real
person and the record is not discarded. It is simply not counted as
eligible, and it appears in `candidates.csv` and in the review queue.

---

## 7. Tests

```bash
venv/bin/python -m pytest tests/test_leadgen_*.py -q
```

The suite covers the edge cases that matter for this subsystem: empty
results, duplicate profiles across sources, missing/invalid profile
URLs, size boundaries (49 / 50 / 5000 / 5001), unknown sizes,
conflicting employee counts, outdated employment records, identical
names, parent/subsidiary confusion, Unicode names, ambiguous
locations, stale job postings, rate limiting, interrupted runs,
repeated imports, malformed CSV rows, CSV formula injection, exports of
zero and of 10 000 contacts, opt-out enforcement and unauthorized
source access.

The acquisition tests additionally cover: the removal of the former
paid provider, the registration of the web source, the parsing of a
permitted result page, malformed and non-profile URLs, duplicate
profile URLs, a record without a name, an empty result page, the
index's access-protection page, a 403 / 404 / 429 / 5xx answer,
`robots.txt` enforcement, the request and record budgets, the stop
condition, resumption from a checkpoint, idempotent re-runs, a failed
transaction, the company-size boundaries, source provenance, export
consistency and the suppression list.
