# Architecture Decisions

**Date**: 2026-11-03
**Version**: 1.0
**Status**: DRAFT - For Wave 1 Review
**Purpose**: Record of key architectural decisions with rationale.

---

## ADR-001: Layered Architecture with Strict Dependency Direction

**Date**: 2026-11-03
**Status**: PROPOSED
**Deciders**: Principal Architect

### Context
The current codebase has circular dependencies and cross-layer violations:
- Forms layer imports intelligence hints
- Intelligence layer uses Playwright Page types
- Platform DOM imports discovery/application models
- LinkedIn uses shared DeterministicApplicationAgent

### Decision
Adopt a strict layered architecture:
```
DATA → INTELLIGENCE → APPLICATION → PLATFORMS
```
with INFRASTRUCTURE as neutral side layer.

### Consequences
- **Positive**: Clear boundaries, independent testability, platform autonomy
- **Negative**: Requires significant refactoring, contract definitions upfront
- **Migration**: Waves 2-4 extract layers in parallel

### Related
- `dependency_rules.md` - enforcement rules
- `target_architecture.md` - layer definitions

---

## ADR-002: Platform Autonomy - No Shared Form Engine

**Date**: 2026-11-03
**Status**: PROPOSED
**Deciders**: Principal Architect

### Context
Currently `apps.forms.engine.FormEngine` is used by LinkedIn via `DeterministicApplicationAgent`. Wellfound has its own form filling in `wellfound_board.py` and `wellfound_dom/`. This creates a false abstraction.

### Decision
**Each platform owns its complete form handling stack.** No shared FormEngine, scanner, resolver, or executor in the critical path.

Platforms may optionally use neutral form utilities from infrastructure, but:
- No shared `FormEngine` class
- No shared `ScannerHints`/`ResolverHints` from application layer
- No shared `FieldKind` enum forcing common field model

### Consequences
- **Positive**: Platforms evolve independently, native selectors, no leaky abstractions
- **Negative**: Some code duplication (acceptable), more platform-specific testing
- **Migration**: Wave 3 implements platform-native form handling

### Related
- `platform_isolation_policy.md` - platform autonomy requirements
- `dependency_rules.md` - forbidden imports

---

## ADR-003: Capability-Based Platform Integration

**Date**: 2026-11-03
**Status**: PROPOSED
**Deciders**: Principal Architect

### Context
Different platforms have fundamentally different capabilities:
- LinkedIn: Easy Apply, authenticated, rate-limited
- Wellfound: Logged-out browsing, modal flow, native apply
- Indeed: Fail-closed, authorized browser only, no native apply
- ATS: Provider-specific, external handoff

### Decision
Orchestrator discovers platform capabilities at runtime via `PlatformCapabilities` interface. No assumptions about universal capabilities.

```python
capabilities = platform.capabilities
if capabilities.native_application:
    outcome = platform.apply(job, intelligence)
elif capabilities.external_ats_handoff:
    outcome = handoff_to_ats(job, platform)
```

### Consequences
- **Positive**: Honest about platform limitations, no forced parity
- **Negative**: Orchestrator more complex, capability discovery needed
- **Migration**: Wave 2 defines capability interfaces, Wave 3 implements per platform

### Related
- `platform_isolation_policy.md` - capability model
- `target_architecture.md` - orchestrator design

---

## ADR-003: Semantic Contracts at Integration Boundaries

**Date**: 2026-11-03
**Status**: PROPOSED
**Deciders**: Principal Architect

### Context
Intelligence layer (WS1/WS2) currently receives Playwright Page objects and returns hints for FormEngine. This couples intelligence to browser and platform DOM.

### Decision
Define explicit semantic contracts at every integration boundary:

| Boundary | Platform Provides | Intelligence Returns |
|----------|-------------------|---------------------|
| Job Intelligence | Raw JD text, URL, platform metadata | JobContext (schema v1.0) |
| Question Intelligence | Raw DOM questions, exact options, field types | ClassifiedQuestion (schema v1.0) |
| Candidate Intelligence | ClassifiedQuestion, JobContext | ValidatedAnswer (schema v1.0) |
| Answer Execution | ValidatedAnswer | Platform converts to native control action |

All contracts carry `schema_version` per CL-007.

### Consequences
- **Positive**: Intelligence layer browser-independent, platform owns DOM→semantic conversion
- **Negative**: Platforms must implement extraction → semantic conversion
- **Migration**: Wave 2 defines contracts, Wave 3 implements platform extraction

### Related
- `target_architecture.md` - contract definitions
- `dependency_rules.md` - intelligence layer forbidden imports

---

## ADR-004: Data Layer Owns All Persistence

**Date**: 2026-11-03
**Status**: PROPOSED
**Deciders**: Principal Architect

### Context
Currently persistence is scattered:
- Django models in each app (`applications/models.py`, `discovery/models.py`, etc.)
- SQLite logger in `applications/sqlite_logger.py`
- Direct ORM usage in platform adapters (`wellfound_dom.orchestrator`)

### Decision
**Data Layer is the single persistence authority.** It provides:
- Domain models (canonical)
- Repository interfaces (abstractions)
- Repository implementations (Django ORM)
- Migration management
- Serialization

All other layers use **repository interfaces only**. No direct Django ORM imports outside Data Layer.

### Consequences
- **Positive**: Single source of truth, swap implementations, clear ownership
- **Negative**: Repository pattern overhead, interface definitions needed
- **Migration**: Wave 2 extracts Data Layer with interfaces

### Related
- `target_architecture.md` - Data Layer definition
- `dependency_rules.md` - Data Layer forbidden imports

---

## ADR-005: Intelligence Layer Uses LLM Provider Abstraction

**Date**: 2026-11-03
**Status**: PROPOSED
**Deciders**: Principal Architect

### Context
Multiple LLM providers used directly:
- `ollama` in `application_intelligence`, `candidate_intelligence`
- `mistralai` in `apps/llm/mistral.py`
- `openrouter` in `apps/llm/openrouter.py`
- Direct imports in intelligence modules

### Decision
**Intelligence Layer accesses LLMs ONLY via `apps.infrastructure.llm.LLMProvider` abstraction.**

```python
# Intelligence layer
from apps.infrastructure.llm import LLMProvider, LLMRequest, LLMResponse

provider = LLMProvider.get_configured()
response = provider.complete(LLMRequest(...))
```

Infrastructure implements providers (Ollama, Mistral, OpenRouter, OpenCode).

### Consequences
- **Positive**: Intelligence layer provider-agnostic, testable with mocks, single config point
- **Negative**: Abstraction layer to maintain
- **Migration**: Wave 2 creates infrastructure LLM abstraction, Wave 3 updates intelligence

### Related
- `target_architecture.md` - infrastructure LLM
- `dependency_rules.md` - intelligence forbidden imports

---

## ADR-006: Configuration Centralization in automation.yaml

**Date**: 2026-11-03
**Status**: PROPOSED
**Deciders**: Principal Architect

### Context
Configuration scattered across:
- `config/automation.yaml` (pacing, providers)
- `config/profile.json`, `facts.json`, `knowledge.json`
- Hardcoded defaults in Python (model names, timeouts, thresholds)
- `apps/pacing/config.py` code-based config

### Decision
**All runtime configuration in `config/automation.yaml`** (or environment-specific overrides). Code-based config removed.

Structure:
```yaml
# automation.yaml
llm:
  default_provider: "ollama"
  default_model: "qwen3.5:9b"
  timeout_seconds: 120

intelligence:
  confidence_threshold: 0.6
  enable_llm_generation: true

pacing:
  global:
    requests_per_minute: 30
  providers:
    linkedin: { ... }
    wellfound: { ... }
    indeed: { ... }

platforms:
  linkedin:
    autonomous_submission_allowed: false
  wellfound:
    autonomous_submission_allowed: true
  indeed:
    authorized_browser: false
    authorized_apply: false
```

### Consequences
- **Positive**: Single config source, environment overrides, no hardcoded defaults
- **Negative**: Migration effort, config validation needed
- **Migration**: Wave 5 cleanup moves hardcoded values

### Related
- `legacy_component_inventory.md` - config drift items
- `migration_plan.md` - Wave 5 cleanup

---

## ADR-007: Schema Versioning on All Persisted Objects (CL-007)

**Date**: 2026-11-03
**Status**: CONFIRMED (from Phase 2B)
**Deciders**: Previous Phase Decision

### Context
Phase 2B established CL-007 requiring schema versioning.

### Decision
**All persisted intelligence objects carry explicit `schema_version`:**

| Object | Version Field | Migration Policy |
|--------|---------------|------------------|
| JobContext | `schema_version` | Minor: additive. Major: breaking. |
| JobClassification | `schema_version` | Same |
| ClassifiedQuestion | `schema_version` | Same |
| ValidatedAnswer | `schema_version` | Same |
| ApplicationOutcome | `schema_version` | Same |
| PlatformCapabilities | `schema_version` | Same |

Integration contract versioned separately: `integration.v{major}.{minor}`

### Consequences
- **Positive**: Safe evolution, explicit compatibility, rejection of unsupported versions
- **Negative**: Migration scripts for major versions
- **Enforcement**: Data Layer validates on read/write

### Related
- `target_architecture.md` - contract versions
- `dependency_rules.md` - contract versioning rules

---

## ADR-008: Submission Safety Gates Non-Negotiable

**Date**: 2026-11-03
**Status**: CONFIRMED (from SAFETY_AND_POLICIES)
**Deciders**: Previous Phase Decision

### Context
Existing safety policies in `docs/knowledge_graph/SAFETY_AND_POLICIES.md`.

### Decision
**Submission safety gates preserved exactly:**

1. `--dry-run` **always** wins over `--auto-submit`
2. `JOBAGENT_ALLOW_SUBMIT=1` required for ANY submission
3. Per-job approval in `data/review_approvals.jsonl` (no "approve all")
4. Real submission needs verified confirmation (company, role, answers, confirmation text)
5. No confirmation → `UNKNOWN_SUBMISSION_STATE` (never auto-retry)
6. Human review required for unresolved required fields
7. High-risk questions (work auth, sponsorship, compensation, demographics) block auto-fill without validated evidence

### Consequences
- **Positive**: Operator control, legal compliance, audit trail
- **Negative**: No fully autonomous submission without explicit opt-in at every level
- **Enforcement**: Application Layer policies, Orchestrator checks

### Related
- `platform_isolation_policy.md` - submission policies
- `target_architecture.md` - Application Layer submission

---

## ADR-009: Browser Profiles Remain Platform-Isolated

**Date**: 2026-11-03
**Status**: PROPOSED
**Deciders**: Principal Architect

### Context
Currently:
- `data/browser_profile_chrome/` - LinkedIn authenticated
- `data/browser_profile_discovery/` - Discovery (read-only)
- `data/browser_profile_indeed_cdp/` - Indeed CDP

### Decision
**Each platform owns its browser profile directory.** No sharing.

| Platform | Profile | Auth Mode |
|----------|---------|-----------|
| LinkedIn | `browser_profile_chrome/` | Persistent authenticated |
| Wellfound | `browser_profile_wellfound/` | Logged-out + optional auth |
| Indeed | `browser_profile_indeed_cdp/` | CDP, manual login only |
| Discovery | `browser_profile_discovery/` | Read-only, shared |
| ATS | `browser_profile_{provider}/` | Provider-specific |

Infrastructure provides neutral `BrowserLifecycle` utilities only.

### Consequences
- **Positive**: No cross-contamination, independent sessions, clear ownership
- **Negative**: More profile directories, duplicated login logic per platform
- **Migration**: Wave 3 implements per-platform session management

### Related
- `platform_isolation_policy.md` - session management
- `dependency_rules.md` - infrastructure browser access

---

## ADR-010: No Microservices - Modular Monolith

**Date**: 2026-11-03
**Status**: PROPOSED
**Deciders**: Principal Architect

### Context
Directive explicitly prohibits unnecessary microservices.

### Decision
**Remain a well-decoupled modular monolith.** No:
- Kubernetes
- Message brokers (RabbitMQ, Kafka)
- Multiple databases
- Distributed services
- API gateways
- Additional containers

**Only** strong module boundaries, dependency inversion, independent tests, separate packages within single deployable.

### Consequences
- **Positive**: Simpler deployment, debugging, transactions, no network latency
- **Negative**: Requires discipline on module boundaries
- **Enforcement**: Architecture boundary tests, dependency rules

### Related
- `target_architecture.md` - single deployable
- `migration_plan.md` - no service extraction

---

## ADR-011: ATS Providers Separate from Job Boards

**Date**: 2026-11-03
**Status**: PROPOSED
**Deciders**: Principal Architect

### Context
Currently ATS discovery mixed with job boards (`apps/discovery/ats/`). Application handoff from LinkedIn/Wellfound to Greenhouse/Lever handled in board adapters.

### Decision
**ATS providers are separate platform adapters** in `apps/platforms/ats/` with own workflows.

Job boards detect external ATS and **handoff** via capability:
```python
if platform.capabilities.external_ats_handoff:
    ats_platform = platform_registry.get(ats_provider)
    return ats_platform.apply(job, intelligence)
```

Each ATS owns: auth, form structure, submission, verification.

### Consequences
- **Positive**: Provider-native behavior, no forced common structure, independent evolution
- **Negative**: Handoff logic in orchestrator, more platform packages
- **Migration**: Wave 2 audits ATS boundaries, Wave 3 implements

### Related
- `platform_isolation_policy.md` - ATS autonomy
- `target_architecture.md` - platform structure

---

## ADR-012: Test Fixtures Per Platform

**Date**: 2026-11-03
**Status**: PROPOSED
**Deciders**: Principal Architect

### Context
Currently some tests share fixtures. HTML fixtures from one platform used for another.

### Decision
**Each platform has completely independent test fixtures.**

| Platform | Fixtures | Location |
|----------|----------|----------|
| LinkedIn | SERP, job detail, Easy Apply modal, challenge pages | `tests/fixtures/linkedin/` |
| Wellfound | Job cards, modal steps, form fields | `tests/fixtures/wellfound/` |
| Indeed | SERP, job detail, session states | `tests/fixtures/indeed/` |
| ATS | Provider-specific pages | `tests/fixtures/ats/{provider}/` |

**Never** reuse one platform's HTML fixture for another's tests.

### Consequences
- **Positive**: Realistic platform-specific tests, no false confidence
- **Negative**: More fixture maintenance
- **Enforcement**: Platform isolation tests

### Related
- `dependency_rules.md` - platform test isolation
- `migration_plan.md` - Wave 6 validation

---

## ADR-013: Cleanup Requires Evidence

**Date**: 2026-11-03
**Status**: PROPOSED
**Deciders**: Principal Architect

### Context
Directive requires evidence for every cleanup action.

### Decision
**Every cleanup candidate classified with evidence:**

| Classification | Criteria | Action |
|----------------|----------|--------|
| `SAFE_TO_REMOVE` | No imports, no runtime refs, no tests, no config, no data | Remove |
| `SAFE_TO_ARCHIVE` | Historical value, not current, no runtime dependency | Move to `archive/` |
| `NEEDS_REVIEW` | Ambiguous, potential dynamic import, user data possible | Ask user |
| `MUST_PRESERVE` | Active imports, tests, config, user data, audit required | Keep |

**No `git clean -xfd`, no `rm -rf data/`, no `git reset --hard`.**

### Consequences
- **Positive**: Safe, auditable, preserves user data
- **Negative**: Slower cleanup, more documentation
- **Process**: Wave 5 executes with Principal Architect review

### Related
- `migration_plan.md` - Wave 5 cleanup
- `legacy_component_inventory.md` - candidates

---

## Decision Log

| ADR | Title | Status | Date |
|-----|-------|--------|------|
| ADR-001 | Layered Architecture | PROPOSED | 2026-11-03 |
| ADR-002 | Platform Autonomy - No Shared Form Engine | PROPOSED | 2026-11-03 |
| ADR-003 | Capability-Based Platform Integration | PROPOSED | 2026-11-03 |
| ADR-004 | Semantic Contracts at Boundaries | PROPOSED | 2026-11-03 |
| ADR-005 | Data Layer Owns Persistence | PROPOSED | 2026-11-03 |
| ADR-006 | LLM Provider Abstraction | PROPOSED | 2026-11-03 |
| ADR-007 | Config Centralization | PROPOSED | 2026-11-03 |
| ADR-008 | Schema Versioning (CL-007) | CONFIRMED | 2026-11-03 |
| ADR-009 | Submission Safety Gates | CONFIRMED | 2026-11-03 |
| ADR-010 | Browser Profile Isolation | PROPOSED | 2026-11-03 |
| ADR-011 | Modular Monolith | PROPOSED | 2026-11-03 |
| ADR-012 | ATS Separation | PROPOSED | 2026-11-03 |
| ADR-013 | Per-Platform Test Fixtures | PROPOSED | 2026-11-03 |
| ADR-014 | Evidence-Based Cleanup | PROPOSED | 2026-11-03 |

---

**Status**: DRAFT - All decisions proposed for Wave 1 review.
