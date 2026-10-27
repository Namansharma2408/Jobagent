---
kind: source-module
source_path: apps/leadgen/geo.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 984bc3194e67607491e9dfd3b0d4fa3da9683b166552dc81f1d6afb32b865246
---

# apps/leadgen/geo.py

> Global country / region metadata for the discovery matrix. The matrix is data, not code: every country carries a region, an ISO code and a set of aliases used by the resolver. A country that is not listed is still supported (``resolve_country`` returns the cleaned input with an ``unknown`` region) so the matrix is never a closed set. Ambiguity is explicit. ``"Georgia"`` (country) and ``"Georgia"`…

Generated structural note. Source file is authoritative: `apps/leadgen/geo.py` (sha256 `984bc3194e676074…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/geo.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 11863 bytes |
| Source sha256 | `984bc3194e67607491e9dfd3b0d4fa3da9683b166552dc81f1d6afb32b865246` |

## Entry points

- `Country` (public_class, line 36) — via `dataclass(frozen=True)`
- `country_names` (public_function, line 173)
- `countries_by_region` (public_function, line 182)
- `region_for_country` (public_function, line 192)
- `lookup_country` (public_function, line 198)
- `resolve_country` (public_function, line 206)
- `split_location` (public_function, line 245)

## Classes

- `Country` (line 36)

## Functions

- `_fold(value: str)` (line 146) — Case-, accent- and punctuation-insensitive comparison key.
- `country_names()` (line 173) — Return the canonical names of every supported country.
- `countries_by_region()` (line 182) — Return ``{region: [country names]}`` for the search matrix.
- `region_for_country(name: str | None)` (line 192) — Return the region of ``name`` or ``None`` when it is unknown.
- `lookup_country(name: str | None)` (line 198) — Resolve a country name / alias / ISO code to a :class:`Country`.
- `resolve_country(name: str | None)` (line 206) — Resolve a free-form location string. Returns ``(country_name, region, status)`` where ``status`` is one of: ``resolved`` the country is known; ``ambiguous`` the string matches more than one country -…
- `split_location(location: str | None)` (line 245) — Split ``"Berlin, Germany"`` into ``(city, country, region)``.

## Imports (first-party)

- No first-party imports detected.

## Dependents

- [[apps__leadgen__config|apps/leadgen/config.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__generate_search_plan|apps/leadgen/management/commands/generate_search_plan.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__import_contacts|apps/leadgen/management/commands/import_contacts.py]] — evidence: `static_import`
- [[apps__leadgen__service|apps/leadgen/service.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_toolkit|apps/leadgen/sources/web_toolkit.py]] — evidence: `static_import`
- [[tests__test_leadgen_geo|tests/test_leadgen_geo.py]] — evidence: `static_import`
- [[tests__test_leadgen_queries|tests/test_leadgen_queries.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_geo|tests/test_leadgen_geo.py]] — evidence: `test_reference`
- [[tests__test_leadgen_queries|tests/test_leadgen_queries.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

