---
kind: source-module
source_path: apps/outreach/discovery/sources.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: 4ec2b487b8453dd943893be7a9b02dba5b765170c8dc5cdf58f35cc50d3e7c65
---

# apps/outreach/discovery/sources.py

> The sources of the discovery worker. Every source implements the same small contract: ``fetch(query, checkpoint) -> SourceOutcome`` run one query and return the candidates it produced, together with the metrics of the run and the checkpoint used to resume it. The worker never talks to a source directly - it only knows this contract, so a new source is a new class and nothing else. Compliance rule…

Generated structural note. Source file is authoritative: `apps/outreach/discovery/sources.py` (sha256 `4ec2b487b8453dd9…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/discovery/sources.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 10829 bytes |
| Source sha256 | `4ec2b487b8453dd943893be7a9b02dba5b765170c8dc5cdf58f35cc50d3e7c65` |

## Entry points

- `SourceOutcome` (public_class, line 68) — via `dataclass`
- `DiscoverySource` (public_class, line 82)
- `LinkedInSearchSource` (public_class, line 109)
- `HtmlFileSource` (public_class, line 238)
- `build_source` (public_function, line 296)

## Classes

- `SourceOutcome` (line 68) — The result of one source execution.
  - methods: `returned`
- `DiscoverySource` (line 82) — Base class of every discovery source.
  - methods: `fetch`, `close`, `__enter__`, `__exit__`
- `LinkedInSearchSource` (line 109) — inherits DiscoverySource — Read the people-search result list of the operator's session. The source never opens a profile page and never sends anything. It only reads the result cards of the search page and hands them to the p…
  - methods: `__init__`, `_ensure_page`, `close`, `_search_url`, `_guard`, `fetch`
- `HtmlFileSource` (line 238) — inherits DiscoverySource — Parse result pages the operator saved earlier. The source reads local files only: it never opens a browser and never touches the network. It is the honest way to re-process a result page that was cap…
  - methods: `__init__`, `add_path`, `fetch`

## Functions

- `build_source(spec, *, config=None)` (line 296) — Instantiate a source from its configuration.

## Imports (first-party)

- [[apps__authagent__auth|apps/authagent/auth.py]] — evidence: `static_import`
- [[apps__outreach__discovery__config|apps/outreach/discovery/config.py]] — evidence: `static_import`
- [[apps__outreach__discovery__errors|apps/outreach/discovery/errors.py]] — evidence: `static_import`
- [[apps__outreach__discovery__parser|apps/outreach/discovery/parser.py]] — evidence: `static_import`

## Dependents

- [[apps__outreach__discovery__cli|apps/outreach/discovery/cli.py]] — evidence: `static_import`
- [[apps__outreach__discovery__worker|apps/outreach/discovery/worker.py]] — evidence: `static_import`
- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `static_import`

## Related tests

- [[tests__test_discovery_worker|tests/test_discovery_worker.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__test_leadgen_public_sources|tests/test_leadgen_public_sources.py]] — evidence: `name_heuristic`
- [[tests__test_leadgen_sources|tests/test_leadgen_sources.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

