---
kind: source-module
source_path: apps/wellfound_dom/llm_policy.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: wellfound_dom
language: python
extraction: exact
sha256: 0cb2f03945d293e17fadc5967e6fd9e07020021875d7dd3134534f890499ea74
---

# apps/wellfound_dom/llm_policy.py

> Mistral-only enforcement for the production Wellfound answer path. Development tooling may use other providers (OpenRouter/OpenCode/Ollama), but ``generate_answer`` in production must use Mistral exclusively: - ``resolve_mistral()`` builds a Mistral provider from established config (``MISTRAL_API_KEY`` / ``MISTRAL_MODEL`` via ``MistralProvider.from_env``). - ``require_mistral_provider(obj)`` fail…

Generated structural note. Source file is authoritative: `apps/wellfound_dom/llm_policy.py` (sha256 `0cb2f03945d293e1…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/wellfound_dom/llm_policy.py` |
| Subsystem | `wellfound_dom` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 2990 bytes |
| Source sha256 | `0cb2f03945d293e17fadc5967e6fd9e07020021875d7dd3134534f890499ea74` |

## Entry points

- `resolve_mistral` (public_function, line 22)
- `is_mistral_provider` (public_function, line 35)
- `require_mistral_provider` (public_function, line 45)
- `provider_identity` (public_function, line 57)

## Classes

- None.

## Functions

- `resolve_mistral(model_override: str | None=None, timeout_s: float=60, max_tokens: int=400)` (line 22) — Build the Mistral provider from established configuration.
- `is_mistral_provider(obj: Any)` (line 35) — True only for the real Mistral provider (module + class check).
- `require_mistral_provider(obj: Any)` (line 45) — Return ``obj`` when it is a Mistral provider, else raise.
- `provider_identity(obj: Any)` (line 57) — Secrets-free provider/model identity for logs and reports.

## Imports (first-party)

- [[apps__llm__mistral|apps/llm/mistral.py]] — evidence: `static_import`
- [[apps__llm__opencode_provider|apps/llm/opencode_provider.py]] — evidence: `static_import`
- [[apps__llm__openrouter|apps/llm/openrouter.py]] — evidence: `static_import`

## Dependents

- [[apps__jobboards__boards__wellfound|apps/jobboards/boards/wellfound.py]] — evidence: `static_import`
- [[apps__wellfound_dom__answer_generator|apps/wellfound_dom/answer_generator.py]] — evidence: `static_import`
- [[scripts__wellfound_live_apply|scripts/wellfound_live_apply.py]] — evidence: `static_import`
- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `static_import`

## Related tests

- [[tests__test_wellfound_hardening|tests/test_wellfound_hardening.py]] — evidence: `test_reference`

Name-based candidates (weak evidence, not verified by imports):
- [[tests__browser__test_profile_policy|tests/browser/test_profile_policy.py]] — evidence: `name_heuristic`
- [[tests__test_job_policy|tests/test_job_policy.py]] — evidence: `name_heuristic`

## Configuration referenced

- None detected statically.

## Architecture notes

- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

