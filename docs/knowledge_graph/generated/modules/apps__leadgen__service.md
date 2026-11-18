---
kind: source-module
source_path: apps/leadgen/service.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 05417750ecff0062559204f457ee01be985324b717a4626e54be3fb7c3975f2a
---

# apps/leadgen/service.py

> Persistence and pipeline service for the lead-discovery subsystem. The service owns the write path: ``import_records`` validate -> resolve company -> classify persona -> upsert contact -> write provenance -> queue review items. ``validate_contacts`` re-run the validation pipeline over stored records (after a manual correction, or to refresh stale observations). ``dedupe_contacts`` group duplicate…

Generated structural note. Source file is authoritative: `apps/leadgen/service.py` (sha256 `05417750ecff0062…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/service.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 38965 bytes |
| Source sha256 | `05417750ecff0062559204f457ee01be985324b717a4626e54be3fb7c3975f2a` |

## Entry points

- `ImportSummary` (public_class, line 83) — via `dataclass`
- `Suppression` (public_class, line 106) — via `dataclass`
- `load_suppressions` (public_function, line 112)
- `suppression_keys` (public_function, line 140)
- `is_suppressed` (public_function, line 154)
- `resolve_company` (public_function, line 214)
- `upsert_company_record` (public_function, line 346)
- `upsert_contact` (public_function, line 498)
- `ImportResult` (public_class, line 687) — via `dataclass`
- `import_records` (public_function, line 692)
- `revalidate_contacts` (public_function, line 769)
- `propagate_company_facts` (public_function, line 857)
- `queue_company_reviews` (public_function, line 900)
- `deduplicate_contacts` (public_function, line 929)
- `score_contacts` (public_function, line 978)
- `payload_digest` (public_function, line 1005)
- `unclassified_contacts` (public_function, line 1011)

## Classes

- `ImportSummary` (line 83) — Counters for one import run.
  - methods: `eligible`
- `Suppression` (line 106)
- `ImportResult` (line 687)

## Functions

- `load_suppressions(path: str | Path | None=None)` (line 112) — Load the operator's suppression list. The file is optional; a missing file means "no suppressions", never an error.
- `suppression_keys(suppressions: list[Suppression])` (line 140)
- `is_suppressed(record: RawContactRecord, keys: set[str])` (line 154) — True when the record matches the operator's suppression list.
- `_is_a_person_name(name: str | None)` (line 170) — Whether a string is a person's name. A link label ("Follow on LinkedIn", "Connect", "LinkedIn") describes the link on the page, not the person behind it. Such a text is not a name: it is never stored…
- `_lookup_company(name: str | None, website: str | None)` (line 191) — Find an existing company by key, name or domain.
- `resolve_company(record: RawContactRecord, *, source_name: str)` (line 214) — Find or create the company of a record. Identity is the domain when known, otherwise the normalized name. A record whose name matches a known alias of an existing company is attached to that company…
- `upsert_company_record(record: RawCompanyRecord)` (line 346) — Find or create the company of a company-discovery record. The same identity rules as :func:`resolve_company` apply: the domain wins over the name, and the size evidence is merged instead of being ove…
- `_find_existing_contact(record: RawContactRecord, company: Company | None)` (line 443) — Find an existing contact using the dedup hierarchy. The hierarchy is, from the strongest signal to the weakest: 1. the **provenance** of the very same source record; 2. the **professional profile URL…
- `upsert_contact(record: RawContactRecord, *, config: LeadgenConfig | None=None, company: Company | None=None)` (line 498) — Create or update the contact of a record. Returns ``(contact, created)``.
- `_remote_relevance(record: RawContactRecord)` (line 672)
- `import_records(records: list[RawContactRecord], *, config: LeadgenConfig | None=None, suppressions: list[Suppression] | None=None, dry_run: bool=False)` (line 692) — Import raw records into the database. The pipeline per record: validate -> resolve company -> classify -> upsert -> provenance -> review queue.
- `revalidate_contacts(contacts: list[Contact], *, config: LeadgenConfig | None=None)` (line 769) — Re-run the validation pipeline over stored contacts.
- `_company_validation_for(contact: Contact, config: LeadgenConfig)` (line 835)
- `_queue_review(contact: Contact, reasons: list[str])` (line 848)
- `propagate_company_facts(company)` (line 857) — Copy the verified company facts onto the contacts of that company. The employee count decides the eligibility of the contact, so it is always copied. The employer's country is copied as well when the…
- `queue_company_reviews(companies: list[Company], *, config: LeadgenConfig | None=None)` (line 900) — Queue companies whose size cannot be verified.
- `deduplicate_contacts(contacts: list[Contact] | None=None)` (line 929) — Group duplicate contacts and mark the non-primary records.
- `score_contacts(contacts: list[Contact] | None=None, *, config: LeadgenConfig | None=None)` (line 978) — Compute and store the lead score for contacts.
- `payload_digest(payload: dict)` (line 1005)
- `unclassified_contacts()` (line 1011)

## Imports (first-party)

- [[apps__leadgen__companies|apps/leadgen/companies.py]] — evidence: `static_import`
- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`
- [[apps__leadgen__dedup|apps/leadgen/dedup.py]] — evidence: `static_import`
- [[apps__leadgen__geo|apps/leadgen/geo.py]] — evidence: `static_import`
- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`
- [[apps__leadgen__personas|apps/leadgen/personas.py]] — evidence: `static_import`
- [[apps__leadgen__scoring|apps/leadgen/scoring.py]] — evidence: `static_import`
- [[apps__leadgen__sources__base|apps/leadgen/sources/base.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_toolkit|apps/leadgen/sources/web_toolkit.py]] — evidence: `static_import`
- [[apps__leadgen__validation|apps/leadgen/validation.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__acquisition|apps/leadgen/acquisition.py]] — evidence: `static_import`
- [[apps__leadgen__discovery|apps/leadgen/discovery.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__deduplicate_contacts|apps/leadgen/management/commands/deduplicate_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__import_contacts|apps/leadgen/management/commands/import_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__score_contacts|apps/leadgen/management/commands/score_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__validate_contacts|apps/leadgen/management/commands/validate_contacts.py]] — evidence: `static_import`
- [[apps__outreach__discovery__store|apps/outreach/discovery/store.py]] — evidence: `static_import`
- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `static_import`
- [[tests__test_leadgen_pipeline|tests/test_leadgen_pipeline.py]] — evidence: `static_import`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `test_reference`
- [[tests__test_leadgen_pipeline|tests/test_leadgen_pipeline.py]] — evidence: `test_reference`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

