---
kind: source-module
source_path: apps/leadgen/outreach.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 04d0801591cbd8291a9e1e696223e39f237b5cd3f352b331008d4c9a8b8f827b
---

# apps/leadgen/outreach.py

> Outreach preparation: message drafts and the manual review workflow. This module **prepares** outreach; it never sends anything. There is no bulk-messaging path, no connection automation and no credential use - the operator reviews each draft and contacts the person themselves through an authorized channel. Two rules are enforced in code: * a message never claims a job opening, a shared interest,…

Generated structural note. Source file is authoritative: `apps/leadgen/outreach.py` (sha256 `04d0801591cbd829…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/outreach.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11913 bytes |
| Source sha256 | `04d0801591cbd8291a9e1e696223e39f237b5cd3f352b331008d4c9a8b8f827b` |

## Entry points

- `OutreachError` (public_class, line 69)
- `ApplicantContext` (public_class, line 74) — via `dataclass`
- `MessageDraft` (public_class, line 146) — via `dataclass`
- `build_message_draft` (public_function, line 171)
- `can_draft` (public_function, line 267)
- `set_outreach_status` (public_function, line 274)
- `draft_outreach_batch` (public_function, line 327)

## Classes

- `OutreachError` (line 69) — inherits Exception — Invalid outreach transition or a suppressed contact.
- `ApplicantContext` (line 74) — The applicant's own facts (never invented).
  - methods: `load`
- `MessageDraft` (line 146) — A prepared (never sent) message.
  - methods: `to_dict`

## Functions

- `_first_name(contact: Contact)` (line 165)
- `build_message_draft(contact: Contact, *, applicant: ApplicantContext | None=None)` (line 171) — Build an individualized draft for one contact. Everything that is not verified becomes a visible placeholder.
- `can_draft(contact: Contact)` (line 267) — Whether a draft may be produced for this contact.
- `set_outreach_status(contact: Contact, new_status: str, *, now: datetime | None=None, save: bool=True)` (line 274) — Move a contact through the outreach workflow. Opt-out / do-not-contact are terminal: no state other than ``opted_out`` may be reached, and no draft may be produced.
- `draft_outreach_batch(contacts: list[Contact], *, applicant: ApplicantContext | None=None, limit: int | None=None, save: bool=True)` (line 327) — Draft messages for the contacts that may be contacted. Suppressed contacts are skipped, never drafted.

## Imports (first-party)

- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__management__commands__prepare_outreach|apps/leadgen/management/commands/prepare_outreach.py]] — evidence: `static_import`
- [[tests__test_leadgen_outreach|tests/test_leadgen_outreach.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_outreach|tests/test_leadgen_outreach.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_outreach|tests/test_outreach.py]] — evidence: `name_heuristic`

## Configuration referenced

Config/data paths:
- `config/facts.json`
- `config/profile.json`

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

