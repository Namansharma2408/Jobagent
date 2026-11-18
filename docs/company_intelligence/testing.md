---
kind: testing
status: maintained
---

# Testing

## Company-intelligence tests

| File | Scope | Markers |
| --- | --- | --- |
| `tests/test_company_intel_waas.py` | Fixture-based adapter/parser contract tests | unmarked (run in `test-fast`) |
| `tests/test_company_intel_discovery.py` | DB persistence, idempotency, dry-run, failure accounting | `django_db` |

Fixtures: `tests/fixtures/company_intel/*.html` — sanitized derivatives of
real captures (no CSRF tokens, no operator identity, no `profile` props).
Do not commit unsanitized captures.

Run:

```bash
source venv/bin/activate
python -m pytest tests/test_company_intel_waas.py tests/test_company_intel_discovery.py -q
make test-fast
```

## Regression status (2026-11-03)

- New tests: 22/22 pass.
- `make test-fast`: 6 failed / 1452 passed — failures pre-date this change
  (operator's `config/knowledge.json` / `config/profile.json` edits; A/B
  verified). Not addressed here.
- Planned: `test-contract` for adapter HTTP/browser doubles (Phase 2),
  `integration` marker for the full enrich→qualify pipeline against fixture
  sites (Phase 3+), orchestration interruption-resume tests (Phase 5).
