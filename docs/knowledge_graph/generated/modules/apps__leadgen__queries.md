---
kind: source-module
source_path: apps/leadgen/queries.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: leadgen
language: python
extraction: exact
sha256: 18fb2135f316d18845606e26807a52643886514e72d2572f72cb0a31d9a61a3d
---

# apps/leadgen/queries.py

> Query template generation for the global search matrix. The matrix is deliberately made of *narrow* queries: one title family, one geography, one industry filter at most. A single enormous Boolean expression is both less precise and harder to audit. Every generated query is a :class:`QueryPlanEntry`: ``text`` the query string in the dialect of the target source; ``filters`` the native filters (ge…

Generated structural note. Source file is authoritative: `apps/leadgen/queries.py` (sha256 `18fb2135f316d188…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/leadgen/queries.py` |
| Subsystem | `leadgen` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 26270 bytes |
| Source sha256 | `18fb2135f316d18845606e26807a52643886514e72d2572f72cb0a31d9a61a3d` |

## Entry points

- `localized_titles` (public_function, line 330)
- `QueryPlanEntry` (public_class, line 351) — via `dataclass`
- `industry_keyword` (public_function, line 429)
- `render_web_query` (public_function, line 445)
- `render_query` (public_function, line 486)
- `build_filters` (public_function, line 522)
- `plan_queries` (public_function, line 544)
- `seniority_for` (public_function, line 617)
- `describe_entry` (public_function, line 621)
- `sanitize_query_text` (public_function, line 635)

## Classes

- `QueryPlanEntry` (line 351) — One planned query.
  - methods: `text`, `fingerprint`

## Functions

- `localized_titles(entry: QueryPlanEntry)` (line 330) — The local wording of the titles a plan entry searches for. The synonyms are only used when the *country* of the entry has a known language; an English query keeps its English wording.
- `industry_keyword(industry: str | None)` (line 429) — The search keyword of an industry ("" when there is none).
- `_quote(phrase: str, dialect: str)` (line 436)
- `render_web_query(entry: QueryPlanEntry)` (line 445) — Render a plan entry as a public web-search query. The query is restricted to the professional-profile path of the professional network, so the results are profile URLs and not articles that merely me…
- `render_query(entry: QueryPlanEntry)` (line 486) — Render the Boolean text of a query for its dialect. ``linkedin`` Phrase groups joined with ``OR`` inside parentheses, plus an optional ``AND`` clause for the hiring-activity keyword. Native filters (…
- `build_filters(entry: QueryPlanEntry)` (line 522) — Native filters for a query, limited to what the dialect supports.
- `plan_queries(*, personas: list[str], countries: list[str], region_of: dict[str, str] | None=None, industries: list[str] | None=None, size_bands: list[str] | None=None, tech_specializations: list[str] | None=None, hiring_activity: bool=False, dialect: str='linkedin', dimensions: tuple[str, ...]=('persona', 'country', 'title_group'), max_queries: int | None=None)` (line 544) — Generate the global search matrix. ``dimensions`` selects which slots are crossed. The default crosses persona, country and title group; industry and size band are recorded as filters (not crossed) s…
- `seniority_for(persona: str)` (line 617)
- `describe_entry(entry: QueryPlanEntry)` (line 621) — One-line human description of a planned query.
- `sanitize_query_text(text: str)` (line 635) — Collapse whitespace so a query text is stable for de-duplication.

## Imports (first-party)

- [[apps__leadgen__models|apps/leadgen/models.py]] — evidence: `static_import`

## Dependents

- [[apps__leadgen__acquisition|apps/leadgen/acquisition.py]] — evidence: `static_import`
- [[apps__leadgen__discovery|apps/leadgen/discovery.py]] — evidence: `static_import`
- [[apps__leadgen__management__commands__generate_search_plan|apps/leadgen/management/commands/generate_search_plan.py]] — evidence: `static_import`
- [[apps__leadgen__sources__public_indexes|apps/leadgen/sources/public_indexes.py]] — evidence: `static_import`
- [[apps__leadgen__sources__web_discovery|apps/leadgen/sources/web_discovery.py]] — evidence: `static_import`
- [[apps__leadgen__sources__wikipedia_directory|apps/leadgen/sources/wikipedia_directory.py]] — evidence: `static_import`
- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `static_import`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `static_import`
- [[tests__test_leadgen_metrics|tests/test_leadgen_metrics.py]] — evidence: `static_import`
- [[tests__test_leadgen_queries|tests/test_leadgen_queries.py]] — evidence: `static_import`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `static_import`

## Related tests

- [[tests__test_leadgen_acquisition|tests/test_leadgen_acquisition.py]] — evidence: `test_reference`
- [[tests__test_leadgen_discovery|tests/test_leadgen_discovery.py]] — evidence: `test_reference`
- [[tests__test_leadgen_metrics|tests/test_leadgen_metrics.py]] — evidence: `test_reference`
- [[tests__test_leadgen_queries|tests/test_leadgen_queries.py]] — evidence: `test_reference`
- [[tests__test_leadgen_web_discovery|tests/test_leadgen_web_discovery.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

