# Platform Isolation Policy

**Date**: 2026-11-03
**Version**: 1.0
**Status**: DRAFT - For Wave 1 Review
**Purpose**: Define the isolation requirements and autonomy guarantees for each platform adapter.

---

## 1. Core Principle: Platform Autonomy

> **Each platform owns its complete automation stack.** No platform is forced to use another platform's DOM logic, selectors, workflow, or form handling.

This is the single most important architectural rule. Violations are architecture bugs.

---

## 2. What Platforms MUST Own Completely

### 2.1 DOM & Selectors

| Platform | Owns | Must NOT Use |
|----------|------|--------------|
| **LinkedIn** | Easy Apply modal selectors, job card selectors, navigation selectors, challenge detection | Wellfound selectors, Indeed selectors, generic form scanner |
| **Wellfound** | Modal flow selectors, job card selectors, application step selectors, DOM parsing logic | LinkedIn selectors, Indeed selectors, generic form scanner |
| **Indeed** | SERP parsing (fixture-based), session classification, authorized browser detection | LinkedIn selectors, Wellfound selectors, generic form scanner |
| **ATS Providers** | Provider-specific page structures, auth flows, form structures | Other ATS selectors, job board selectors |

### 2.2 Session Management

| Platform | Session Strategy | Isolation |
|----------|------------------|-----------|
| **LinkedIn** | Fixed, verified JobAgent Chrome profile | Shared fixed profile; account verification runs before workflow |
| **Wellfound** | Fixed, verified JobAgent Chrome profile; site may be logged out | Shared fixed profile; no per-board profile |
| **Indeed** | Fixed, verified JobAgent Chrome profile; manual site login only | Shared fixed profile; CDP attach removed |
| **ATS** | Provider-specific authentication within the managed context | Shared fixed profile for browser workflows |

### 2.3 Navigation & Workflow

| Platform | Workflow | Must NOT Follow |
|----------|----------|-----------------|
| **LinkedIn** | Jobs page → Search → Job detail → Easy Apply → Modal steps → Submit | Wellfound step sequence, Indeed flow, generic state machine |
| **Wellfound** | Role search → Job card → Apply CTA → Modal steps → Submit/Review | LinkedIn Easy Apply sequence, generic state machine |
| **Indeed** | Authorized browser → Discovery only (default) → External ATS handoff | LinkedIn application flow, Wellfound modal flow |
| **ATS** | Provider-native application flow | Job board workflows |

### 2.4 Form Handling

| Platform | Form Strategy | Must NOT Use |
|----------|---------------|--------------|
| **LinkedIn** | Easy Apply modal scanning, LinkedIn-specific control mapping | Shared FormEngine, Wellfound form logic |
| **Wellfound** | Modal form scanning, Wellfound-specific field mapping | Shared FormEngine, LinkedIn form logic |
| **Indeed** | Discovery-only parsing; external ATS handoff | Any form filling for Indeed Apply |
| **ATS** | Provider-specific form scanning and filling | Shared FormEngine, job board form logic |

### 2.5 Error Handling & Recovery

| Platform | Error Types | Recovery |
|----------|-------------|----------|
| **LinkedIn** | `CHALLENGE`, `AUTHWALL`, `RATE_LIMITED`, `LOGIN_REQUIRED` | Pause for manual resolution, persistent profile survives |
| **Wellfound** | Login wall, modal not found, step stuck, submit failed | Retry with backoff, logged-out fallback |
| **Indeed** | `IndeedAccessBlocked`, `IndeedSessionBlocked`, `IndeedBrowserClosed` | Fail-closed, operator intervention required |
| **ATS** | Provider-specific (CAPTCHA, auth expiry, rate limit) | Provider-specific recovery |

---

## 3. What Platforms SHARE (Semantic Contracts Only)

### 3.1 Intelligence Services (Read-Only Access)

Platforms **consume** intelligence services via interfaces:

```python
# Platform adapter code
from apps.intelligence.job import JobIntelligenceService
from apps.intelligence.questions import QuestionIntelligenceService
from apps.intelligence.candidate import CandidateIntelligenceService

job_context = job_intelligence.extract(raw_jd, platform_metadata)
questions = question_intelligence.classify(raw_questions, job_context)
answers = candidate_intelligence.generate(questions, job_context)
```

**Platform provides**: Raw observations (JD text, DOM questions, options)
**Intelligence returns**: Semantic objects (JobContext, ClassifiedQuestion, ValidatedAnswer)
**Platform converts**: Semantic answer → native control action

### 3.2 Application Services (Coordination Only)

Platforms **participate** in application lifecycle via capability interfaces:

```python
# Platform implements capability interface
class LinkedInAdapter(PlatformAdapter):
    capabilities = PlatformCapabilities(
        platform=Platform.LINKEDIN,
        job_discovery=True,
        job_detail_extraction=True,
        native_application=True,
        external_ats_handoff=True,
        form_scanning=True,
        human_review=True,
        application_status_verification=True,
        linkedin_easy_apply=True,
    )

    def apply(self, job: JobObservation, intelligence: IntelligenceServices) -> ApplicationOutcome:
        # LinkedIn owns the ENTIRE application flow
        pass
```

**Orchestrator calls**: `platform.apply(job, intelligence)`
**Platform returns**: `ApplicationOutcome` (semantic summary + platform extensions)

### 3.3 Data Repositories (Persistence Only)

Platforms **persist** via repository interfaces:

```python
# Platform uses repository interface
from apps.data.repositories import ApplicationRepository, DiscoveredJobRepository

application_repo.create(application)
discovered_job_repo.upsert(discovered_job)
```

**No direct Django ORM imports in platform adapters** (use repository interfaces).

### 3.4 Infrastructure Utilities (Neutral Only)

Platforms **use** neutral infrastructure:

```python
# Allowed
from apps.infrastructure.browser import BrowserLifecycle, PageContext
from apps.infrastructure.llm import LLMProvider
from apps.infrastructure.logging import get_logger
from apps.infrastructure.config import get_config

# NOT allowed - business logic in infrastructure
from apps.infrastructure.browser import LinkedInFormFiller  # FORBIDDEN - doesn't exist
```

---

## 4. Capability-Based Integration

### 4.1 Platform Capability Declaration

```python
@dataclass
class PlatformCapabilities:
    schema_version: str = "1.0"
    platform: Platform

    # Core capabilities
    job_discovery: bool
    job_detail_extraction: bool
    native_application: bool
    external_ats_handoff: bool
    form_scanning: bool
    resume_upload: bool
    human_review: bool
    application_status_verification: bool

    # Platform-specific capabilities
    linkedin_easy_apply: bool = False
    wellfound_modal_flow: bool = False
    indeed_authorized_browser: bool = False
    indeed_authorized_apply: bool = False

    # Restrictions
    restrictions: list[Restriction] = field(default_factory=list)
```

### 4.2 Orchestrator Uses Capabilities

```python
class WorkflowOrchestrator:
    def apply_to_job(self, job: JobObservation) -> ApplicationOutcome:
        platform = self.platform_registry.get(job.platform)

        # Check capability - don't assume!
        if not platform.capabilities.native_application:
            if platform.capabilities.external_ats_handoff:
                return self.handoff_to_ats(job, platform)
            return ApplicationOutcome(final_state=ApplicationFinalState.SKIPPED, ...)

        # Get intelligence (shared service)
        intelligence = self.intelligence_services

        # Platform owns the flow
        return platform.apply(job, intelligence)
```

### 4.3 Capability Restrictions

| Platform | Restriction | Enforcement |
|----------|-------------|-------------|
| **Indeed** | `JOBAGENT_INDEED_AUTHORIZED_BROWSER=1` required for discovery | `assert_live_indeed_access_authorized()` in board |
| **Indeed** | `JOBAGENT_INDEED_AUTHORIZED_APPLY=1` required for submission | `assert_indeed_apply_authorized()` - separate gate |
| **LinkedIn** | Rate limits, checkpoint detection | `apps.pacing.linkedin` protection |
| **Wellfound** | Logged-out browsing allowed | Native flow handles both states |
| **All** | `--dry-run` overrides `--auto-submit` | Orchestrator policy |

---

## 5. Platform Adapter Interface

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class PlatformAdapter(ABC):
    """Abstract base for platform adapters."""

    capabilities: PlatformCapabilities
    platform: Platform

    @abstractmethod
    def discover_jobs(self, criteria: DiscoveryCriteria) -> Iterator[JobObservation]:
        """Discover jobs matching criteria."""
        pass

    @abstractmethod
    def extract_job_details(self, job: JobObservation) -> JobObservation:
        """Extract full job details (JD, metadata)."""
        pass

    @abstractmethod
    def apply(self, job: JobObservation, intelligence: IntelligenceServices) -> ApplicationOutcome:
        """Execute native application workflow.

        Platform owns the COMPLETE flow:
        - Navigation
        - Form interaction
        - Intelligence integration (at boundaries)
        - Submission/verification
        - Error handling
        """
        pass

    @abstractmethod
    def verify_submission(self, outcome: ApplicationOutcome) -> SubmissionVerification:
        """Verify submission outcome (platform-specific)."""
        pass

    def get_session(self) -> BrowserSession:
        """Get or create platform session."""
        pass

    def close_session(self) -> None:
        """Clean up session."""
        pass
```

---

## 6. Intelligence Integration Boundaries

### 6.1 Job Intelligence Boundary

```
Platform Adapter                          Intelligence Service
────────────────────────────────────────────────────────────────
extract_job_details()
    │
    ├──► raw_jd_text = page.extract_jd()
    │
    ├──► job_context = job_intelligence.extract(
    │       raw_text=raw_jd_text,
    │       source_url=job.url,
    │       platform=Platform.LINKEDIN,
    │       platform_metadata={...}
    │   )
    │
    ◄─── JobContext (semantic, platform-agnostic)
```

### 6.2 Question Intelligence Boundary

```
Platform Adapter                          Intelligence Service
────────────────────────────────────────────────────────────────
scan_form()
    │
    ├──► raw_questions = dom_scanner.extract_questions(page)
    │       # Platform-specific DOM extraction
    │
    ├──► classified = question_intelligence.classify(
    │       raw_questions=raw_questions,
    │       job_context=job_context,
    │       platform=Platform.LINKEDIN
    │   )
    │
    ◄─── list[ClassifiedQuestion] (semantic)
```

### 6.3 Answer Integration Boundary

```
Platform Adapter                          Intelligence Service
────────────────────────────────────────────────────────────────
fill_form(classified_questions)
    │
    ├──► For each question:
    │       answer = candidate_intelligence.generate(
    │           question=classified_question,
    │           job_context=job_context,
    │           platform=Platform.LINKEDIN
    │       )
    │
    ◄─── ValidatedAnswer (semantic)
    │
    ├──► Platform converts: answer → native control action
    │       # LinkedIn: modal input.fill(), select_option()
    │       # Wellfound: modal input.fill(), checkbox.check()
    │       # ATS: provider-specific
    │
    └──► Platform verifies fill (platform-specific verification)
```

---

## 7. Prohibited Cross-Platform Patterns

| Pattern | Why Forbidden | Correct Approach |
|---------|---------------|------------------|
| `if platform == LINKEDIN: use_linkedin_selector()` in shared code | Couples all platforms to LinkedIn | Each platform owns its selectors |
| `FormEngine.scan()` used by all platforms | Forces common DOM model | Platform owns scanning |
| `DeterministicApplicationAgent` used by LinkedIn | Forces common state machine | Platform owns workflow |
| `wellfound_dom.pipeline` imported by LinkedIn | Cross-platform DOM dependency | Each platform owns DOM |
| Shared `QuestionClassifier` with platform branching | Platform logic in shared code | Intelligence classifies semantic questions |
| Shared `FieldKind` enum for all platforms | Forces common field model | Platform uses native field types |

---

## 8. Testing Isolation Requirements

### 8.1 Unit Tests (No Browser)

```python
# Each platform tests its own logic with fixtures
def test_linkedin_easy_apply_detection():
    html = load_fixture("linkedin/easy_apply_modal.html")
    assert LinkedInDOMParser.is_easy_apply_open(html)

def test_wellfound_modal_steps():
    html = load_fixture("wellfound/application_modal_step1.html")
    steps = WellfoundDOMParser.extract_steps(html)
    assert len(steps) == 3
```

### 8.2 Integration Tests (With Browser)

```python
# Platform-specific, no cross-platform dependencies
@pytest.mark.live
def test_linkedin_discovery():
    board = LinkedInBoard(ctx)
    jobs = list(board.stream_jobs(["python"], "remote"))
    assert len(jobs) > 0

@pytest.mark.live
def test_wellfound_application():
    board = WellfoundBoard(ctx)
    result = board.apply_to_job(test_job)
    assert result.status in ("applied", "dry_run", "needs_review")
```

### 8.3 Architecture Boundary Tests

```python
# Enforced by dependency_rules.md
def test_data_layer_no_platform_imports():
    assert not imports_any("apps.data", ["apps.platforms", "playwright", "apps.forms"])

def test_intelligence_layer_no_browser():
    assert not imports_any("apps.intelligence", ["playwright.sync_api", "Page", "Frame"])

def test_platform_no_other_platform_imports():
    assert not imports_any("apps.platforms.linkedin", ["apps.platforms.wellfound", "apps.platforms.indeed"])
```

---

## 9. Migration Compatibility

During transition (Waves 2-4):

| Legacy Component | Migration Path |
|------------------|----------------|
| `apps.forms.engine.FormEngine` | Deprecated. Platforms implement own form handling. |
| `apps.applications.application.DeterministicApplicationAgent` | Deprecated. LinkedIn migrates to own workflow. |
| `apps.wellfound_dom.orchestrator` | Migrates to `apps.platforms.wellfound.workflow` |
| `apps.jobboards.boards.linkedin_board` | Migrates to `apps.platforms.linkedin` |
| `apps.jobboards.boards.wellfound` | Migrates to `apps.platforms.wellfound` |
| `apps.jobboards.boards.indeed` | Migrates to `apps.platforms.indeed` |
| `apps.application_intelligence.adaptive_hints` | Removed. Intelligence hints via service interface. |

**No Big Bang**: Platforms migrate one at a time. Legacy components remain until replacement is validated.

---

## 10. Acceptance Criteria

- [ ] LinkedIn adapter imports zero Wellfound/Indeed/ATS modules
- [ ] Wellfound adapter imports zero LinkedIn/Indeed/ATS modules
- [ ] Indeed adapter imports zero LinkedIn/Wellfound/ATS modules
- [ ] No platform imports `apps.forms.engine`, `apps.forms.scanner`, `apps.forms.resolver`
- [ ] No platform imports `apps.applications.application.DeterministicApplicationAgent`
- [ ] No platform imports `apps.application_intelligence.adaptive_hints`
- [ ] Each platform has own test fixtures (HTML, DOM snapshots)
- [ ] Each platform has own integration tests
- [ ] Capability model used for all platform selection
- [ ] Intelligence services accessed via interfaces only
- [ ] Data persistence via repository interfaces only
- [ ] Infrastructure utilities are neutral (no platform logic)

---

**Status**: DRAFT - Awaiting Wave 1 review and approval.
