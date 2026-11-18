---
kind: evidence_report
status: maintained
evidence_type: verified_from_source + documented_not_recently_verified
date: 2026-11-03
sources:
  - ycombinator/main-page.html
  - ycombinator/company.html
  - ycombinator/job.html
  - ycombinator/application.html
---

# DOM Evidence Report — Y Combinator / Work at a Startup

## Scope and provenance

Four saved HTML captures were provided in `ycombinator/` (repo root, untracked).
All four are pages from **Work at a Startup** (`https://www.workatastartup.com`), YC's
official hiring platform — **not** from `ycombinator.com/companies` (the public YC
company directory). No capture of `ycombinator.com/companies` was provided.

| File | Bytes | Title | Inertia component (`data-page`) | og:url |
| --- | --- | --- | --- | --- |
| `main-page.html` | 357,267 | Directory \| Y Combinator's Work at a Startup | `jobs/public/pages/CompaniesV3Page` | `https://www.workatastartup.com/companies` |
| `company.html` | 202,561 | Finku (W22) \| Y Combinator's Work at a Startup | `jobs/public/pages/CompanyLoggedInV3Page` | `https://www.workatastartup.com/companies/finku` |
| `job.html` | 215,769 | Sr Machine Learning Engineer at Finku \| … | `jobs/public/pages/JobDetailLoggedInV3Page` | `https://www.workatastartup.com/jobs/48913` |
| `application.html` | 224,420 | Sr Machine Learning Engineer at Finku \| … | `jobs/public/pages/JobDetailLoggedInV3Page` | `https://www.workatastartup.com/jobs/48913` |

All four captures were taken from a **signed-in** browser session (the directory page shows
`Log Out (sharmanaman4002@gmail.com)` in the nav props). `application.html` is byte-similar to
`job.html` except that an **outreach message modal is open** ("Reach out to Bertha at Finku —
Start a conversation with the team at Finku…" with a `Close`/`Send` button pair and an AI-use
acknowledgment line). It is **not** an application form.

**Secrets hygiene:** the captures embed live `csrf-token` meta values and signed S3 URLs.
They must not be copied into test fixtures verbatim — fixtures in `tests/fixtures/company_intel/`
are sanitized derivatives (tokens stripped).

## How the pages are built (confirmed from captures)

These are **server-rendered Inertia.js + React (Vite)** pages on the Rails-ish `bookface`
backend. Every page carries:

1. Server-rendered HTML (the content is in the static markup; see evidence below), and
2. A `<div data-page='{…json…}'>` attribute containing the full Inertia page object:
   `{"component": …, "props": {…}, "url": …, "version": …}`.

The `data-page` JSON is the **most reliable extraction surface** — far more stable than CSS
class names, which are Tailwind utility classes (`text-[16px]`, `ring-[#E3E8EE]`) with no
semantic hooks. The DOM is also present and parseable as a fallback.

Extraction rule: `html.find("data-page='")` → take substring up to the next `'` →
`html.unescape()` → `json.loads()`. (Attribute is single-quoted; JSON apostrophes are
HTML-escaped, e.g. `&#39;`.)

## File-by-file analysis

### 1. `main-page.html` — Companies & Jobs directory (`/companies`)

- **Page type:** signed-in directory, v3 redesign (`signedInRollout.arm = "v3"`), variant
  `CompaniesV3Page`. `isRestrictedRegion: true`.
- **Rendered content (server-side HTML):** 8 company cards, 14 job rows (counted in capture).
- **Embedded props of interest:** `rawCompanies` (empty list in this capture), `rawAppliedTo`
  ([]), `recommendedJobIds` ([]), `savedJobIds` ([]), `profile` (the operator's own Waas
  profile, e.g. `eng_type`, `top_skills` — **personal data, never log/store**), `applyBanner`,
  `navBar`, `sharedSearch`.
- **Empty `rawCompanies` + server-rendered cards** means the page hydrates from HTML, not from
  embedded JSON. A scraper must parse either the HTML cards or re-fetch with whatever XHR the
  SPA uses — **that XHR endpoint is not present in the capture and is therefore unverified**.
- **Company card structure** (per company, repeated):
  - Logo `<img src="https://bookface-images.s3.amazonaws.com/small_logos/<hash>.png" alt="<Name>">`
  - Name link `<a href="/companies/<slug>"><Name></a>` + `<span>(W22)</span>` batch
  - One-liner `<p>…</p>`
  - Website redirect link `<a href="/companies/<slug>/website" aria-label="finku.id">`
    (**redirect endpoint, not the raw website URL** — actual site must be resolved by
    following the redirect or from the company detail page's `rawCompany.website`)
  - Badge chips `<span class="…rounded-full…">` — location (`Jakarta, Indonesia`), team size
    (`20 people`), stage (`Seed`), verticals (`Financial Technology and Services`)
- **Job row structure** (grouped under each company):
  - Title link `<a href="/jobs/<id>">…</a>` + `View job` link (same href)
  - Location / employment type / visa / experience as `·`-separated `<span>`s, e.g.
    `Jakarta, Jakarta, ID · Fulltime · US Citizenship/Visa Not Required · 3+ Years`
  - Save-job `<button aria-pressed="false" aria-label="Save job">` (ignore — side effect)
- **Filters** are React state, not URL-driven: search input `#_r_2_-search`
  ("Search by job title, tech stack, company name..."), checkboxes `#_r_2_-has-salary`,
  `-has-equity`, `-interview-process`, `-founder-details`; an `ENG_TYPES`, `ENG_SKILLS`,
  `JOB_TYPES` etc. enumeration is embedded in `window.JOBS_GLOBALS`. **No static pagination
  links exist in the capture** — pagination/infinite-scroll is client-side and its
  mechanism/URL is **unverified**.
- **Jobs listed in capture:** 14 jobs across the 8 companies (ids 48913, 103601, 65810, 90584,
  85433, 88476, 88607, 98620, 91420, 120135, 111524, 120102, 117000, 120168).
- **Companies in capture:** Codingal, Mytos (cytera-cellworks), erad, Finku, FleetWorks,
  Garage (garage-2), InferEdge, Unravel Carbon.

### 2. `company.html` — Company detail (`/companies/finku`)

- **Page type:** signed-in company page (`CompanyLoggedInV3Page`).
- **`data-page` props:** `rawCompany` (full record), `companyName` (`Finku`), `companyBatch`
  (`W22`), `companiesPath`, `rawAppliedTo`, `recommendedJobIds`, `savedJobIds`.
- **`rawCompany` object** (verbatim keys, very stable shape):
  `id` (26016), `slug` (`finku`), `name`, `batch` (`W22`), `website` (`http://finku.id`),
  `website_display` (`finku.id`), `website_url` (`/companies/finku/website`),
  `location` / `pretty_location`, `lat` / `lng`, `country` (`ID`),
  `one_liner`, `description`, `hiring_description`, `tech_description`,
  `primary_vertical`, `parent_sector`, `child_sector`, `team_size` (20),
  `is_hiring` (bool), `twitter_url`, `fb_url`, `logo_url`, `small_logo_url`,
  `hiring_video_url`, `event_video_urls`, `waas_company_videos`, `company_news`,
  **`jobs`** (array of job objects), **`founders`** (array), `_type: "company"`.
- **Job object (in `rawCompany.jobs`)**: `id`, `company_id`, `state` (`visible`), `title`,
  `skills` (array of `{id, name, popularity}`), `description` (markdown),
  `salary_min`/`salary_max`, `equity_min`/`equity_max`, `show_path`
  (`https://www.workatastartup.com/jobs/<id>`), `job_type`, `eng_type` (array),
  `min_experience`, `remote` (`yes|no|null|"unknown"`-ish string), `location`,
  `locations` (array), `local_only`, `visa`, `hiring_manager` (`{first_name, last_name, …}`),
  `pretty_*` display fields, `pretty_updated_at`, `pretty_salary_range`,
  `pretty_location_or_remote`, `jobs_search`.
- **Founders embedded:** `[{_type:"user", id, first_name, last_name, full_name,
  founder_bio, linkedin, avatar_medium, …}]` — **public LinkedIn URLs of founders are
  available directly from this page.** Finku capture: 1 founder (Reinaldo Tendean).
- **DOM fallback selectors** (Tailwind, brittle — prefer `data-page`): company name
  `a[href^="/companies/"]`, batch in adjacent `<span>`, jobs list =
  `a[href^="/jobs/"]` + `View job`.

### 3. `job.html` — Job detail (`/jobs/48913`)

- **Page type:** signed-in job page (`JobDetailLoggedInV3Page`).
- **`data-page` props:** `job` (summary object with HTML: `descriptionHtml`,
  `interviewProcessHtml`, `skills` (flat string array), `salaryRange`, `equityRange`,
  `location`, `jobType`, `sponsorsVisa`, `minExperience`), `company` (summary: `name`, `slug`,
  `batch`, `logoUrl`, `url`, `location`, `teamSize`, `industry`, `industries[]`, `founders[]`,
  `jobs[]`), `companyFull` (**full `rawCompany` object, same shape as company.html**),
  `otherJobs`, `similarJobs`, `applyUrl`, `signupUrl`, `loginUrl`, `customQuestions` ([] in
  capture), `isSaved`, `appliedToCompany`, `locationEligible` (`false`), `profile`.
- **`applyUrl`:** `https://account.ycombinator.com/authenticate?continue=…signup_job_id=48913…`
  — applying requires the Waas/YC account; there is **no external ATS URL in the capture**.
  Finku's jobs therefore route through Waas itself (or an undisclosed destination after
  sign-in). **Whether Waas applications land in an external ATS is unverified.**
- `customQuestions` was empty — role-specific questions, if any, are unverified for this job.

### 4. `application.html` — Job page + outreach modal

- Byte-similar page to `job.html`; the delta is an open dialog:
  `div.fixed.inset-0` → `max-w-xl` panel titled **"Reach out to `<hiring_manager first_name>`
  at `<Company>`"** with a textarea ("Your message"), `Close` / `Send` buttons, and the line
  "By applying, you acknowledge that your application may be evaluated using AI-assisted
  tools." This is the Waas **founder/hiring-manager messaging** flow, not the job application.
- **No `<form>` element exists on any of the four pages** — interactions are JS POSTs
  (Inertia). CSRF token in `<meta name="csrf-token">` + `authenticity_token` param.

## Cross-capture facts

| Fact | Evidence |
| --- | --- |
| Canonical Waas hosts | `https://www.workatastartup.com/{companies,companies/<slug>,jobs/<id>}` |
| Identity of a company on Waas | `rawCompany.id` (int, e.g. 26016), `slug` (`finku`); stable cross-session |
| Identity of a job on Waas | `job.id` / `rawCompany.jobs[].id` (int, e.g. 48913); `show_path` canonical URL |
| Batch format | `W22`, `S23` (season letter + 2-digit year) |
| `is_hiring` flag exists | `rawCompany.is_hiring` — **badge only, not proof of an active verified job** |
| Founders with LinkedIn URLs | `rawCompany.founders[].linkedin` — directly usable with existing people infra |
| Jobs carry `state: "visible"` | closed/hidden jobs presumably get another state — **unverified** beyond `visible` |
| Team size, stage, verticals | `team_size`, badge chips (`Seed`, `Series A`…), `primary_vertical`, `parent/child_sector` |
| Visa/work-auth info | job `visa` (`"none"`), `pretty_sponsors_visa` — usable for eligibility filters |
| Apply mechanism | Waas-authenticated flow; ATS destination not exposed pre-sign-in (**unverified**) |

## What is missing / unverified

1. Pagination/infinite-scroll mechanism of the directory (no links in static HTML).
2. Anonymous (signed-out) access to these pages — captures are signed-in; the public
   `CompaniesV3Page` component name hints public access may exist, but this is **unverified**.
3. `ycombinator.com/companies` (main YC directory) — not captured; not analyzed.
4. XHR/JSON endpoints behind the directory filters — not captured.
5. Whether `state` on jobs has values other than `visible` (e.g. `filled`, `archived`).
6. `/companies/<slug>/website` redirect behavior (301/302 target) — presumably the company
   site; capture contains only the relative link.
7. Rate limits / bot protection on Waas — no evidence either way. Captures came from a manual
   browser session.
8. Frequency of capture: `pretty_updated_at` says `10/19/2026` — data freshness depends on
   Waas itself.

## Implications for implementation

1. Parse `data-page` JSON first, DOM as fallback. Never rely on Tailwind classes alone.
2. Discovery must run against the **existing browser infrastructure** (discovery profile) or a
   saved-session HTTP fetch — both must honor Waas's signed-in requirement. Bulk anonymous
   HTTP scraping is not evidence-backed and must not be assumed to work.
3. Company identity on Waas (`id`/`slug`) is source-scoped provenance — it must be stored as a
   source record, never used as the global company key (global key = leadgen `Company.key`
   (normalized name + domain) via existing resolution logic).
4. `is_hiring` from Waas = signal, not proof. `ACTIVE_HIRING` requires ≥1 independently
   verified open position (a `visible` Waas job counts as strong evidence; expired/applied
   roles must decay the signal).
5. Waas jobs should enter the existing discovery pipeline as
   `DiscoveredJob(provider="workatastartup", external_job_id=<waas job id>)` so dedup,
   scoring, queueing, and application routing all work unchanged.
