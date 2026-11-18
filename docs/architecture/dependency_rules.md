# Dependency Rules

**Date**: 2026-11-03
**Version**: 1.0
**Status**: DRAFT - For Wave 1 Review
**Purpose**: Enforceable dependency direction rules for architectural validation.

---

## 1. Core Dependency Direction

```
DATA LAYER (bottom)
    ▲
    │
INTELLIGENCE LAYER
    ▲
    │
APPLICATION LAYER
    ▲
    │
PLATFORM ADAPTERS (top)
    ▲
    │
INFRASTRUCTURE (side - neutral utilities)
```

**Rule**: Dependencies flow UP only. No layer may import from layers above it.

---

## 2. Layer Import Rules

### 2.1 Data Layer (`apps/data/`)

**MAY Import**:
- Standard library
- Django ORM (for models)
- Pydantic (for domain contracts)
- Third-party: `sqlalchemy` (legacy only), `pydantic`, `typing_extensions`

**MUST NOT Import**:
- `playwright`
- `apps.intelligence.*`
- `apps.application.*`
- `apps.platforms.*`
- `apps.forms.*` (except shared domain contracts)
- `apps.browser.*`
- `apps.llm.*`
- `apps.candidate_intelligence.*`
- `apps.application_intelligence.*`
- `apps.wellfound_dom.*`
- `apps.jobboards.*`
- `apps.discovery.*` (except domain models)

**Allowed Internal Imports**:
- `apps.data.domain.*` (contracts)
- `apps.data.models` (Django models)
- `apps.data.repositories` (interfaces)
- `apps.data.persistence` (implementations)

---

### 2.2 Intelligence Layer (`apps/intelligence/`)

**MAY Import**:
- Standard library
- `apps.data.domain.*` (domain contracts)
- `apps.data.repositories` (repository interfaces)
- Pydantic schemas
- Third-party: `pydantic`, `rapidfuzz`, `transformers`, `torch` (for embeddings)

**MUST NOT Import**:
- `playwright.sync_api` (including type hints)
- `Page`, `Frame`, `Locator` types
- `apps.platforms.*`
- `apps.forms.*` (scanner, resolver, executor, engine)
- `apps.application.*` (except domain contracts)
- `apps.browser.*`
- `apps.jobboards.*`
- `apps.discovery.*` (except domain models)
- `apps.wellfound_dom.*`
- `apps.candidate_intelligence.*` (circular - this IS the intelligence layer)
- `apps.application_intelligence.*` (circular)

**LLM Access**: ONLY via `apps.infrastructure.llm.LLMProvider` abstraction.

**Allowed Internal Imports**:
- `apps.intelligence.job.*`
- `apps.intelligence.questions.*`
- `apps.intelligence.candidate.*`
- `apps.intelligence.retrieval.*`
- `apps.intelligence.answering.*`
- `apps.intelligence.validation.*`
- `apps.intelligence.memory.*`
- `apps.intelligence.experience.*`
- `apps.intelligence.resume.*`
- `apps.intelligence.providers.*`

---

### 2.3 Application Layer (`apps/application/`)

**MAY Import**:
- Standard library
- `apps.data.domain.*` (domain contracts)
- `apps.data.repositories` (repository interfaces)
- `apps.intelligence.*` (service interfaces ONLY - not implementations)
- `apps.platforms.capabilities` (capability interfaces)
- Third-party: `pydantic`

**MUST NOT Import**:
- `playwright.sync_api` (except in infrastructure adapters)
- `apps.platforms.linkedin.dom.*`
- `apps.platforms.wellfound.dom.*`
- `apps.platforms.indeed.dom.*`
- `apps.platforms.ats.*.dom.*`
- `apps.forms.scanner`
- `apps.forms.resolver`
- `apps.forms.executor`
- `apps.forms.engine`
- `apps.browser.*` (except via infrastructure)
- `apps.jobboards.*`
- `apps.wellfound_dom.*`
- `apps.discovery.*` (except domain models)
- `apps.forms.classifier` (use intelligence service)

**Platform Interaction**: ONLY via capability interfaces:
```python
# GOOD - uses capability interface
platform: PlatformAdapter = platform_registry.get(platform_name)
result = platform.apply(job, intelligence_service)

# BAD - imports platform internals
from apps.platforms.linkedin.dom import LinkedInFormScanner  # FORBIDDEN
from apps.platforms.wellfound.workflow import WellfoundSteps  # FORBIDDEN
```

**Allowed Internal Imports**:
- `apps.application.orchestration.*`
- `apps.application.lifecycle.*`
- `apps.application.policies.*`
- `apps.application.services.*`
- `apps.application.review.*`
- `apps.application.submission.*`

---

### 2.4 Platform Adapters (`apps/platforms/`)

**Each Platform Adapter MAY Import**:
- Standard library
- `playwright.sync_api` (FULL ACCESS - owns browser interaction)
- `apps.data.domain.*` (domain contracts)
- `apps.data.repositories` (repository interfaces)
- `apps.intelligence.*` (service interfaces ONLY)
- `apps.application.services` (application service interfaces)
- `apps.infrastructure.browser` (neutral browser lifecycle utilities)
- `apps.infrastructure.llm` (LLM provider abstraction)
- `apps.infrastructure.logging` (structured logging)
- `apps.infrastructure.config` (centralized config)
- Third-party: `playwright`, `pydantic`, `beautifulsoup4`, `rapidfuzz`

**Each Platform Adapter MUST NOT Import**:
- Other platform's DOM modules:
  - `apps.platforms.linkedin.*` → NOT `apps.platforms.wellfound.*`, `apps.platforms.indeed.*`
  - `apps.platforms.wellfound.*` → NOT `apps.platforms.linkedin.*`, `apps.platforms.indeed.*`
  - `apps.platforms.indeed.*` → NOT `apps.platforms.linkedin.*`, `apps.platforms.wellfound.*`
- `apps.forms.*` (scanner, resolver, executor, engine) - **NO SHARED FORM ENGINE**
- `apps.application.application` (DeterministicApplicationAgent) - **PLATFORM OWNS WORKFLOW**
- `apps.application.intelligence.adaptive_hints` - **INTELLIGENCE HINTS ARE PLATFORM-OWNED**
- `apps.wellfound_dom.*` (unless IS Wellfound)
- `apps.jobboards.boards.*` (legacy board adapters - migrating to platforms)
- `apps.discovery.*` (except domain models)

**Platform-Specific Rules**:

#### LinkedIn (`apps/platforms/linkedin/`)
- Owns: Easy Apply modal, LinkedIn-specific selectors, LinkedIn auth
- Capabilities: `JOB_DISCOVERY`, `JOB_DETAIL_EXTRACTION`, `NATIVE_APPLICATION`, `EXTERNAL_ATS_HANDOFF`, `FORM_SCANNING`, `HUMAN_REVIEW`, `APPLICATION_STATUS_VERIFICATION`
- Session: Persistent authenticated Chrome profile

#### Wellfound (`apps/platforms/wellfound/`)
- Owns: Wellfound modal flow, native form workflow, DOM parsing
- Capabilities: `JOB_DISCOVERY`, `JOB_DETAIL_EXTRACTION`, `NATIVE_APPLICATION`, `FORM_SCANNING`, `RESUME_UPLOAD`, `HUMAN_REVIEW`, `APPLICATION_STATUS_VERIFICATION`
- Session: Logged-out browsing + optional auth

#### Indeed (`apps/platforms/indeed/`)
- Owns: Authorized browser discovery, fail-closed submission
- Capabilities: `JOB_DISCOVERY` (if `JOBAGENT_INDEED_AUTHORIZED_BROWSER=1`), `JOB_DETAIL_EXTRACTION`, `EXTERNAL_ATS_HANDOFF`
- **NO** `NATIVE_APPLICATION`, **NO** `FORM_SCANNING` for Indeed Apply
- Session: fixed account-verified JobAgent profile; manual login only

#### ATS Providers (`apps/platforms/ats/`)
- Each provider owns its complete workflow
- Capabilities: `NATIVE_APPLICATION`, `FORM_SCANNING`, `RESUME_UPLOAD`, `APPLICATION_STATUS_VERIFICATION`
- No shared ATS base class forcing common structure

---

### 2.5 Infrastructure (`apps/infrastructure/`)

**MAY Import**:
- Standard library
- Third-party: `playwright` (browser), `ollama`/`mistralai`/`openai` (LLM), `structlog` (logging)

**MUST NOT Import**:
- `apps.data.*` (except via repository interfaces if needed)
- `apps.intelligence.*`
- `apps.application.*`
- `apps.platforms.*`
- `apps.forms.*`
- `apps.jobboards.*`
- `apps.discovery.*`
- `apps.wellfound_dom.*`

**Purpose**: Neutral utilities only. No business logic.

---

## 3. Cross-Cutting Forbidden Patterns

| Pattern | Forbidden | Alternative |
|---------|-----------|-------------|
| `from apps.forms.scanner import *` | In Intelligence, Application, Platform adapters | Platform owns scanning |
| `from apps.forms.resolver import *` | In Intelligence, Application, Platform adapters | Platform owns resolution |
| `from apps.applications.application import DeterministicApplicationAgent` | In Platform adapters | Platform owns workflow |
| `from apps.application_intelligence.adaptive_hints import *` | In Forms, Platform adapters | Intelligence hints via service interface |
| `from apps.wellfound_dom.* import *` | Outside Wellfound platform | Wellfound owns its DOM |
| `from apps.jobboards.boards.linkedin_board import *` | Outside LinkedIn platform | LinkedIn owns its workflow |
| `from apps.jobboards.boards.wellfound import *` | Outside Wellfound platform | Wellfound owns its workflow |
| `from apps.jobboards.boards.indeed import *` | Outside Indeed platform | Indeed owns its workflow |
| `import playwright.sync_api` | In Data, Intelligence, Application layers | Infrastructure only |
| `from apps.browser.manager import *` | In Data, Intelligence, Application layers | Infrastructure browser lifecycle |

---

## 4. Contract Versioning Rules

### 4.1 Shared Contract Versions

| Contract | Version Location | Update Policy |
|----------|------------------|---------------|
| JobContext | `apps.data.domain.jobs.JobContext.schema_version` | Minor: additive fields. Major: breaking. |
| ClassifiedQuestion | `apps.data.domain.questions.ClassifiedQuestion.schema_version` | Minor: additive fields. Major: breaking. |
| ValidatedAnswer | `apps.data.domain.applications.ValidatedAnswer.schema_version` | Minor: additive fields. Major: breaking. |
| ApplicationOutcome | `apps.data.domain.applications.ApplicationOutcome.schema_version` | Minor: additive fields. Major: breaking. |
| PlatformCapabilities | `apps.platforms.capabilities.PlatformCapabilities.schema_version` | Minor: additive caps. Major: breaking. |

### 4.2 Integration Contract Version

- Separate from object schema versions
- Defines compatibility between layer versions
- Format: `integration.v{major}.{minor}`
- Updated when any shared interface changes

---

## 5. Enforcement Mechanism

### 5.1 Static Analysis Test

```python
# tests/architecture/test_dependency_boundaries.py
import ast
import importlib.util
from pathlib import Path

FORBIDDEN_IMPORTS = {
    "apps.data": [
        "playwright", "apps.intelligence", "apps.application",
        "apps.platforms", "apps.forms", "apps.browser", "apps.llm",
        "apps.jobboards", "apps.discovery", "apps.wellfound_dom",
        "apps.candidate_intelligence", "apps.application_intelligence"
    ],
    "apps.intelligence": [
        "playwright.sync_api", "apps.platforms", "apps.forms",
        "apps.application", "apps.browser", "apps.jobboards",
        "apps.discovery", "apps.wellfound_dom",
        "apps.candidate_intelligence", "apps.application_intelligence"
    ],
    "apps.application": [
        "playwright.sync_api", "apps.platforms.linkedin.dom",
        "apps.platforms.wellfound.dom", "apps.platforms.indeed.dom",
        "apps.platforms.ats", "apps.forms.scanner", "apps.forms.resolver",
        "apps.forms.executor", "apps.forms.engine", "apps.browser",
        "apps.jobboards", "apps.wellfound_dom", "apps.discovery",
        "apps.forms.classifier", "apps.application_intelligence.adaptive_hints"
    ],
    "apps.platforms.linkedin": [
        "apps.platforms.wellfound", "apps.platforms.indeed",
        "apps.forms", "apps.applications.application",
        "apps.application_intelligence.adaptive_hints",
        "apps.wellfound_dom", "apps.jobboards.boards.wellfound",
        "apps.jobboards.boards.indeed"
    ],
    "apps.platforms.wellfound": [
        "apps.platforms.linkedin", "apps.platforms.indeed",
        "apps.forms", "apps.applications.application",
        "apps.application_intelligence.adaptive_hints",
        "apps.wellfound_dom", "apps.jobboards.boards.linkedin_board",
        "apps.jobboards.boards.indeed"
    ],
    "apps.platforms.indeed": [
        "apps.platforms.linkedin", "apps.platforms.wellfound",
        "apps.forms", "apps.applications.application",
        "apps.application_intelligence.adaptive_hints",
        "apps.wellfound_dom", "apps.jobboards.boards.linkedin_board",
        "apps.jobboards.boards.wellfound"
    ],
}

def check_forbidden_imports():
    violations = []
    for layer, forbidden in FORBIDDEN_IMPORTS.items():
        layer_path = Path(f"codebase/{layer.replace('.', '/')}")
        if not layer_path.exists():
            continue
        for py_file in layer_path.rglob("*.py"):
            if "__pycache__" in str(py_file):
                continue
            content = py_file.read_text()
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    module = node.module or ""
                    for name in node.names:
                        full_name = f"{module}.{name.name}" if module else name.name
                        for forbidden_pattern in forbidden:
                            if full_name.startswith(forbidden_pattern):
                                violations.append(
                                    f"{py_file}:{node.lineno} imports '{full_name}' "
                                    f"(forbidden by {layer} rules)"
                                )
    return violations
```

### 5.2 Runtime Import Validation

```python
# apps/core/architecture_guard.py
import sys
from functools import lru_cache

@lru_cache
def _get_layer(module_name: str) -> str:
    """Determine architectural layer from module name."""
    if module_name.startswith("apps.data"):
        return "data"
    elif module_name.startswith("apps.intelligence"):
        return "intelligence"
    elif module_name.startswith("apps.application"):
        return "application"
    elif module_name.startswith("apps.platforms.linkedin"):
        return "platform_linkedin"
    elif module_name.startswith("apps.platforms.wellfound"):
        return "platform_wellfound"
    elif module_name.startswith("apps.platforms.indeed"):
        return "platform_indeed"
    elif module_name.startswith("apps.platforms.ats"):
        return "platform_ats"
    elif module_name.startswith("apps.infrastructure"):
        return "infrastructure"
    return "unknown"

def validate_import(importer: str, imported: str) -> bool:
    """Validate import respects architectural boundaries."""
    importer_layer = _get_layer(importer)
    imported_layer = _get_layer(imported)

    # Data layer: nothing above
    if importer_layer == "data" and imported_layer != "data":
        return False

    # Intelligence: only data + infrastructure
    if importer_layer == "intelligence":
        if imported_layer not in ("data", "infrastructure", "intelligence"):
            return False

    # Application: data, intelligence (interfaces), infrastructure, platform capabilities
    if importer_layer == "application":
        if imported_layer.startswith("platform_") and not imported_layer.endswith(".capabilities"):
            return False
        if imported_layer in ("forms", "browser", "jobboards", "wellfound_dom", "discovery"):
            return False

    # Platforms: data, intelligence (interfaces), application (interfaces), infrastructure, own platform
    if importer_layer.startswith("platform_"):
        if imported_layer.startswith("platform_") and imported_layer != importer_layer:
            return False
        if imported_layer in ("forms", "applications.application", "application_intelligence.adaptive_hints",
                              "wellfound_dom", "jobboards"):
            return False

    return True

# Hook into import system (development only)
if __name__ == "__main__" or "pytest" in sys.modules:
    import builtins
    original_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        frame = sys._getframe(1)
        importer = frame.f_globals.get("__name__", "unknown")
        if not validate_import(importer, name):
            raise ArchitectureViolationError(
                f"Architecture violation: {importer} cannot import {name}"
            )
        return original_import(name, *args, **kwargs)

    builtins.__import__ = guarded_import
```

---

## 6. Exception Process

If a legitimate cross-layer dependency is needed:

1. **Submit Architecture Change Proposal** to `docs/architecture/proposals/`
2. **Include**: Use case, alternatives considered, contract impact, migration plan
3. **Review**: Principal Architect + affected layer owners
4. **Decision**: Approve with contract version bump, or reject with alternative
5. **Document**: Add to `docs/architecture/architecture_decisions.md`

**No silent exceptions**. Every violation must be documented and approved.

---

## 7. Validation Commands

```bash
# Static analysis
python -m pytest tests/architecture/test_dependency_boundaries.py -v

# Architecture guard (development)
python -m apps.core.architecture_guard

# Layer isolation tests
python -m pytest tests/architecture/test_layer_isolation.py -v

# Contract compatibility
python -m pytest tests/architecture/test_contract_compatibility.py -v
```

---

**Status**: DRAFT - Awaiting Wave 1 review and approval.
