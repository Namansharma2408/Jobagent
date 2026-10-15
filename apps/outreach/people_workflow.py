"""Company -> People page -> extraction -> classification -> ranking
-> persistence -> review/dry-run -> connection requests.
All LinkedIn DOM specifics are behind people_parser/connect; all
pacing through apps.pacing; protection via apps.pacing.linkedin.
"""

from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import Page
from pluggy import _result

from apps.applications import application_method
from apps.core.logging import get_logger
from apps.outreach.classification import (
    CLASSIFIER_VERSION,
    RoleCategory,
    classify_profile,
    get_classification_metrics,
    reset_classification_metrics,
)
from apps.outreach.connect import (
    ConnectionState,
    ConnectOutcome,
    collect_profile_action_diagnostics,
    detect_connection_state,
    detect_connection_state_detail,
    is_actionable_state,
    send_connection_request,
    verify_profile_target,
)
from apps.outreach.people_config import (
    PeopleCampaignConfig,
    get_people_campaign_config,
)
from apps.outreach.people_parser import (
    ParseResult,
    canonical_profile_url,
    company_slug_from_url,
    normalize_company_url,
    parse_people_html,
    validate_people_page,
)
from apps.outreach.people_selectors import EMPLOYEE_PROFILE_INFO_SELECTOR
from apps.outreach.people_store import PeopleCandidateStore
from apps.outreach.ranking import (
    RankedCandidate,
    cap_targets,
    rank_candidates,
)
from apps.pacing.controller import (
    PacingAction,
    WaitOptions,
    get_pacing_controller,
)
from apps.pacing.linkedin import (
    LinkedInProtectionError,
    assert_linkedin_allowed,
    redact_secrets,
)

logger = get_logger(__name__)
_log_file_lock = threading.Lock()
_NAV_TIMEOUT_MS = 30_000
_NETWORK_RESOLUTION_FAILURE_MARKER = "ERR_NAME_NOT_RESOLVED"
_BROWSER_NETWORK_FAILURE_LIMIT = 2


class CompanyNavigationError(RuntimeError):
    """Ordinary company/people navigation failure (not protection).
    Distinct from LinkedInProtectionError, which triggers a global
    terminal halt. A CompanyNavigationError fails only the affected
    company; the campaign may continue to the next company.
    """

    def __init__(self, reason: str, url: str = "") -> None:
        self.reason = reason
        self.url = url or ""
        super().__init__(f"COMPANY_NAVIGATION_FAILED: {reason} url={url}")


@dataclass
class CompanyResult:
    company: str = ""
    company_url: str = ""
    people_page_url: str = ""
    people_discovered: int = 0
    people_included: int = 0
    people_excluded: int = 0
    people_unknown: int = 0
    employees: list[dict] = field(default_factory=list)
    classification_counts: dict[str, int] = field(default_factory=dict)
    parser_diagnostics: dict = field(default_factory=dict)
    ranked: list[dict] = field(default_factory=list)
    connection_states: dict[str, str] = field(default_factory=dict)
    actions_attempted: int = 0
    actions_completed: int = 0
    errors: list[str] = field(default_factory=list)
    dry_run: bool = True

    def to_dict(self) -> dict:
        return {
            "company": self.company,
            "company_url": self.company_url,
            "people_page_url": self.people_page_url,
            "people_discovered": self.people_discovered,
            "people_included": self.people_included,
            "people_excluded": self.people_excluded,
            "people_unknown": self.people_unknown,
            "employees": self.employees,
            "classification_counts": self.classification_counts,
            "parser_diagnostics": self.parser_diagnostics,
            "ranked": self.ranked,
            "connection_states": self.connection_states,
            "actions_attempted": self.actions_attempted,
            "actions_completed": self.actions_completed,
            "errors": self.errors,
            "dry_run": self.dry_run,
        }


class CompanyPeopleWorkflow:
    def __init__(
        self,
        page: Page,
        store: PeopleCandidateStore,
        config: PeopleCampaignConfig | None = None,
        *,
        pacing=None,
        outreach_logger=None,
    ) -> None:
        self.page = page
        self.store = store
        self.config = config or get_people_campaign_config()
        self.pacing = pacing or get_pacing_controller()
        self._log = outreach_logger or self._campaign_log

        # Global terminal halt: set when LinkedIn protection or repeated browser
        # network failure makes the campaign unsafe/unreliable. While halted, no
        # further browser navigation, profile inspection, or connection action
        # is allowed.
        self._halted = False
        self._halt_reason = ""
        self._halt_url = ""

        # A single DNS failure is isolated. Repeated failures indicate the
        # browser/network path is unusable, so stop navigation and preserve the
        # partial campaign result instead of cascading through more profiles.
        self._network_resolution_failures = 0

    # ---------------- logging ----------------

    def _event(self, event: str, **kw: Any) -> None:
        self._log(event, **kw)

    def _campaign_log(self, event: str, **kw: Any) -> None:
        _default_log(event, **kw)

        if not self.config.log_path:
            return

        path = Path(self.config.log_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = redact_secrets(
            json.dumps({"timestamp": time.time(), "event": event, **kw}, default=str)
        )

        with _log_file_lock:
            records = []

            if path.exists():
                records = json.loads(path.read_text(encoding="utf-8"))

                if not isinstance(records, list):
                    raise ValueError(
                        f"People Outreach log must contain a JSON list: {path}"
                    )

            records.append(json.loads(payload))
            temp = path.with_suffix(path.suffix + ".tmp")
            temp.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
            temp.replace(path)

    def _wait(self, action: PacingAction) -> None:
        key = {
            PacingAction.CONNECT: "connect",
            PacingAction.PROFILE_NAVIGATION: "profile_navigation",
            PacingAction.PEOPLE_SCROLL: "people_scroll",
        }.get(action)

        delay = self.config.delay_for(key) if key else None

        if delay:
            self.pacing.wait(
                self.config.provider,
                action,
                WaitOptions(min_ms=delay.min_ms, max_ms=delay.max_ms),
            )

        else:
            self.pacing.wait(self.config.provider, action)

    def _reset_navigation_health(self) -> None:
        self._network_resolution_failures = 0

    def _record_navigation_network_failure(
        self,
        exc: Exception,
        *,
        phase: str,
        url: str = "",
    ) -> bool:
        """Recognize repeated DNS failures and halt further browser navigation."""
        message = str(exc)

        if _NETWORK_RESOLUTION_FAILURE_MARKER not in message:
            self._network_resolution_failures = 0

            return False

        self._network_resolution_failures += 1

        self._event(
            "BROWSER_NETWORK_ERROR",
            phase=phase,
            error=message,
            url=url or self._safe_url(),
            consecutive=self._network_resolution_failures,
            threshold=_BROWSER_NETWORK_FAILURE_LIMIT,
        )

        if self._network_resolution_failures >= _BROWSER_NETWORK_FAILURE_LIMIT:
            self._enter_halted(
                "browser_network_unusable",
                url or self._safe_url(),
            )

        return True

    # ---------------- global halt ----------------

    @property
    def halted(self) -> bool:
        return self._halted

    @property
    def halt_reason(self) -> str:
        return self._halt_reason

    @property
    def halt_url(self) -> str:
        return self._halt_url

    def _safe_url(self) -> str:
        try:
            return self.page.url or ""

        except Exception:
            return ""

    def _enter_halted(self, reason: str, url: str = "") -> None:
        """Enter terminal HALTED state; log once, never navigate after."""
        if self._halted:
            return

        self._halted = True
        self._halt_reason = reason or "protection"
        self._halt_url = url or self._safe_url()

        self._event(
            "PEOPLE_OUTREACH_HALTED",
            reason=self._halt_reason,
            url=self._halt_url,
        )

        # Keep the legacy stop marker for existing log consumers.
        self._event(
            "CAMPAIGN_STOPPED",
            reason=self._halt_reason,
            url=self._halt_url,
        )

    def _protection_check_current(self) -> None:
        """Raise LinkedInProtectionError if the current page is protected."""
        url = self._safe_url()

        try:
            text = _body_text(self.page)

        except Exception:
            text = ""

        assert_linkedin_allowed(url=url, text=text)

    _RATE_LIMIT_MAX_RETRIES = 8
    _RATE_LIMIT_MAX_WAIT_S = 120.0

    def _retry_on_rate_limit(self, fn, *, context: str = ""):
        """Run fn(); on a rate-limit protection signal, back off
        exponentially (1s, 2s, 4s, ... capped at 120s) and retry until
        the signal clears or the retry budget is exhausted. Any
        non-rate-limit protection signal propagates immediately."""
        attempts = 0

        while True:
            try:
                return fn()

            except LinkedInProtectionError as exc:
                if exc.signal.event.value != "rate_limit":
                    raise

                attempts += 1

                if attempts > self._RATE_LIMIT_MAX_RETRIES:
                    raise

                wait_s = min(2.0 ** (attempts - 1), self._RATE_LIMIT_MAX_WAIT_S)

                self._event(
                    "RATE_LIMIT_BACKOFF",
                    context=context,
                    attempt=attempts,
                    wait_s=wait_s,
                    url=self._safe_url(),
                )

                time.sleep(wait_s)

    @staticmethod
    def _company_page_usable(current_url: str, expected_company_url: str) -> bool:
        """True when a timed-out goto actually landed on the company page."""
        try:
            if not current_url or not expected_company_url:
                return False

            expected_slug = company_slug_from_url(expected_company_url).lower()
            current_slug = company_slug_from_url(current_url).lower()

            if not expected_slug or expected_slug != current_slug:
                return False

            return "/company/" in (current_url or "").lower()

        except Exception:
            return False

    @staticmethod
    def _people_page_usable(current_url: str, expected_slug: str) -> bool:
        """True when a timed-out goto actually reached the People page."""
        try:
            if not current_url:
                return False

            lowered = current_url.lower()

            if "/company/" not in lowered:
                return False

            if expected_slug and expected_slug.lower() not in lowered:
                return False

            return "/people" in lowered

        except Exception:
            return False

    # ---------------- company people page ----------------

    def _open_company_page(self, company_url: str) -> str:
        """Open the company page with bounded timeout and safe recovery.
        Raises LinkedInProtectionError on any protection signal (global halt).

        Raises CompanyNavigationError on ordinary navigation failure
        (affected company only).
        """
        try:
            self.page.goto(
                company_url, wait_until="domcontentloaded", timeout=_NAV_TIMEOUT_MS
            )

        except LinkedInProtectionError:
            raise

        except Exception as exc:
            current_url = self._safe_url()

            try:
                self._protection_check_current()

            except LinkedInProtectionError:
                raise

            if self._company_page_usable(current_url, company_url):
                self._event(
                    "COMPANY_NAVIGATION_RECOVERED",
                    company=company_slug_from_url(company_url),
                    url=current_url,
                    reason=f"{type(exc).__name__}: {exc}",
                )

                try:
                    self._wait(PacingAction.PROFILE_NAVIGATION)

                except Exception:
                    pass

                self._protection_check_current()
                self._reset_navigation_health()

                return current_url

            self._record_navigation_network_failure(
                exc, phase="company_navigation", url=current_url
            )

            raise CompanyNavigationError(
                f"{type(exc).__name__}: {exc}", current_url
            ) from exc

        try:
            self._wait(PacingAction.PROFILE_NAVIGATION)

        except Exception:
            pass

        assert_linkedin_allowed(url=self._safe_url(), text=_body_text(self.page))
        self._reset_navigation_health()

        return self._safe_url()

    def _goto_single_people_url(self, target_url: str, expected_slug: str) -> str:
        """Single bounded navigation to a People URL (no retries).
        Raises LinkedInProtectionError on protection (global halt).

        Raises CompanyNavigationError on ordinary failure.

        Recovers when the page actually reached a usable People state
        despite the goto timeout.
        """
        try:
            self.page.goto(
                target_url, wait_until="domcontentloaded", timeout=_NAV_TIMEOUT_MS
            )

        except LinkedInProtectionError:
            raise

        except Exception as exc:
            current_url = self._safe_url()

            try:
                self._protection_check_current()

            except LinkedInProtectionError:
                raise

            if self._people_page_usable(current_url, expected_slug):
                self._event(
                    "COMPANY_NAVIGATION_RECOVERED",
                    url=current_url,
                    reason=f"{type(exc).__name__}: {exc}",
                )

                try:
                    self._wait(PacingAction.PROFILE_NAVIGATION)

                except Exception:
                    pass

                self._protection_check_current()
                self._reset_navigation_health()

                return current_url

            self._record_navigation_network_failure(
                exc, phase="people_navigation", url=current_url
            )

            raise CompanyNavigationError(
                f"{type(exc).__name__}: {exc}", current_url
            ) from exc

        try:
            self._wait(PacingAction.PROFILE_NAVIGATION)

        except Exception:
            pass

        assert_linkedin_allowed(url=self._safe_url(), text=_body_text(self.page))
        self._reset_navigation_health()

        return self._safe_url()

    def _goto_people_page(self, company_url: str) -> str | None:
        """Open the company's People tab, direct People URL first.
        Raises LinkedInProtectionError on protection (global halt).

        Raises CompanyNavigationError on ordinary navigation failure.

        Returns None only when no People URL can be determined at all.
        """
        company_url = normalize_company_url(company_url)
        slug = company_slug_from_url(company_url)

        # Fast path: go straight to the canonical People URL. The company
        # home page (heavy redirect/JS wall) is what timed out for kepler
        # in headed mode; the /people/ URL itself loads fine.
        if slug:
            canonical_first = company_url.rstrip("/") + "/people/"

            try:
                return self._goto_single_people_url(canonical_first, slug)

            except LinkedInProtectionError:
                raise

            except CompanyNavigationError as exc:
                logger.warning("direct People URL failed, trying discovery: %s", exc)
                self._event(
                    "COMPANY_NAVIGATION_RETRY",
                    company=slug,
                    reason=exc.reason,
                    url=exc.url,
                )

        # Slow path (fallback): open the company page to discover the
        # People link via on-page navigation. May raise protection (halt)
        # or CompanyNavigationError (company fail).
        self._open_company_page(company_url)
        discovered_url: str | None = None

        try:
            from apps.outreach.people_selectors import company_people_link_selector

            link = self.page.locator(
                company_people_link_selector(slug) + ":visible"
            ).first

            if link.count() > 0 and link.is_visible():
                href = link.get_attribute("href") or ""
                candidate = urljoin(company_url, href)

                if (
                    company_slug_from_url(candidate) == slug
                    and "/people" in urlsplit(candidate).path
                ):
                    discovered_url = candidate

        except Exception as exc:
            logger.warning(
                "company People link could not be read; using canonical URL: %s", exc
            )

            discovered_url = None

        if discovered_url:
            # Single bounded attempt; never retry the same URL.
            try:
                return self._goto_single_people_url(discovered_url, slug)

            except LinkedInProtectionError:
                raise

            except CompanyNavigationError as exc:
                logger.warning("discovered People URL failed: %s", exc)
                canonical = company_url.rstrip("/") + "/people/" if slug else ""

                if not canonical or canonical == discovered_url:
                    raise

                # Fall through to the single canonical fallback below.
                self._event(
                    "COMPANY_NAVIGATION_FAILED",
                    company=slug,
                    reason=exc.reason,
                    url=exc.url,
                )

        # Fallback: derive the classic people URL from the company URL
        # (only used when on-page navigation is unavailable). Note the
        # canonical URL was already attempted in the fast path above, so
        # only retry it here when discovery produced a *different* URL.
        if slug:
            canonical_url = company_url.rstrip("/") + "/people/"

            if discovered_url is None or canonical_url == discovered_url:
                # Already attempted; do not retry the same exact URL.
                raise CompanyNavigationError("PEOPLE_PAGE_NOT_FOUND", self._safe_url())

            try:
                return self._goto_single_people_url(canonical_url, slug)

            except LinkedInProtectionError:
                raise

            except CompanyNavigationError as exc:
                logger.warning("people url fallback failed: %s", exc)

                raise

        return None

    def _extract_with_loading(self, source_url: str, company_name: str) -> ParseResult:
        """Scroll/load loop with deterministic termination."""
        by_url: dict[str, Any] = {}
        attempts = 0
        stale_rounds = 0
        last_diagnostics = None

        while attempts < self.config.max_load_attempts:
            attempts += 1

            try:
                html = self.page.content()

            except Exception as exc:
                self._event("PARSER_FAILURE", error=str(exc))

                break

            result = parse_people_html(
                html, source_url=source_url, company_name=company_name
            )

            last_diagnostics = result.diagnostics
            new_records = [r for r in result.records if r.profile_url not in by_url]

            if not new_records:
                stale_rounds += 1

            else:
                stale_rounds = 0

            for r in result.records:
                by_url.setdefault(r.profile_url, r)

            self._event(
                "EMPLOYEE_EXTRACTED",
                count=len(by_url),
                new=len(new_records),
                attempt=attempts,
                max_attempts=self.config.max_load_attempts,
                stale_rounds=stale_rounds,
            )

            if stale_rounds >= 2:
                self._event(
                    "CAMPAIGN_STOPPED",
                    reason="no_new_employee_records",
                    attempts=attempts,
                    total=len(by_url),
                )

                break

            # scroll to trigger lazy loading
            try:
                for _ in range(self.config.scrolls_per_load):
                    self.page.mouse.wheel(0, self.config.scroll_pixels)
                    self._wait(PacingAction.PEOPLE_SCROLL)

                self.page.wait_for_timeout(self.config.page_settle_ms)

            except Exception as exc:
                self._event("SELECTOR_FAILURE", error=str(exc))

                break

        else:
            self._event(
                "CAMPAIGN_STOPPED",
                reason="max_load_attempts_reached",
                attempts=attempts,
                total=len(by_url),
            )

        from apps.outreach.people_parser import ParseDiagnostics

        return ParseResult(
            records=list(by_url.values()),
            diagnostics=last_diagnostics or ParseDiagnostics(),
        )

    # ---------------- pipeline ----------------

    def process_company(self, company_url: str) -> CompanyResult:
        # Strict exploration gate at the lowest exploration entry point: a
        # caller that invokes the exploration service directly (bypassing
        # run()) faces the same restriction as the public orchestration API.
        gate_may_start, gate_counts = self.store.can_start_exploration()

        if not gate_may_start:
            slug = company_slug_from_url(company_url)
            reason = (
                f"exploration_blocked_outstanding_queue: {gate_counts}"
            )

            self._event(
                "EXPLORATION_GATE_BLOCKED",
                company=slug,
                reason="previous run has outstanding queue work",
                outstanding_counts=gate_counts,
            )

            return CompanyResult(
                company=slug,
                company_url=company_url,
                errors=[f"EXPLORATION_BLOCKED: {reason}"],
                dry_run=self.config.dry_run,
            )

        if self._halted:
            slug = company_slug_from_url(company_url)

            self._event(
                "COMPANY_SKIPPED",
                company=slug,
                reason="campaign_halted",
                halt_reason=self._halt_reason,
            )

            return CompanyResult(
                company=slug,
                company_url=company_url,
                errors=[f"CAMPAIGN_HALTED: {self._halt_reason}"],
                dry_run=self.config.dry_run,
            )

        try:
            company_url = normalize_company_url(company_url)

        except ValueError as exc:
            return CompanyResult(
                company=company_slug_from_url(company_url),
                company_url=company_url,
                errors=[f"INVALID_COMPANY_URL: {exc}"],
                dry_run=self.config.dry_run,
            )

        result = CompanyResult(
            company=company_slug_from_url(company_url),
            company_url=company_url,
            dry_run=self.config.dry_run,
        )

        try:
            people_url = self._retry_on_rate_limit(
                lambda: self._goto_people_page(company_url),
                context=f"company:{company_url}",
            )

        except LinkedInProtectionError as exc:
            reason = exc.signal.event.value
            self._enter_halted(reason, self._safe_url())
            result.errors.append(reason)

            return result

        except CompanyNavigationError as exc:
            url = exc.url or self._safe_url()

            self._event(
                "COMPANY_NAVIGATION_FAILED",
                company=result.company,
                reason=exc.reason,
                url=url,
            )

            result.errors.append(f"COMPANY_NAVIGATION_FAILED: {exc.reason}")

            # Preserve the legacy marker for existing consumers.
            if "PEOPLE_PAGE_NOT_FOUND" not in exc.reason:
                result.errors.append("PEOPLE_PAGE_NOT_FOUND")

            return result

        if people_url is None:
            self._event(
                "COMPANY_NAVIGATION_FAILED",
                company=result.company,
                reason="PEOPLE_PAGE_NOT_FOUND",
                url=self._safe_url(),
            )

            result.errors.append("PEOPLE_PAGE_NOT_FOUND")

            return result

        result.people_page_url = people_url
        self._event("PEOPLE_PAGE_OPENED", company=result.company, url=people_url)

        # People cards are rendered asynchronously after the People URL is
        # reported loaded; validation must see the card DOM, not the skeleton.
        try:
            self.page.wait_for_selector(
                EMPLOYEE_PROFILE_INFO_SELECTOR,
                state="attached",
                timeout=5000,
            )

        except Exception:
            pass

        try:
            self.page.mouse.wheel(0, 0)
            self.page.wait_for_timeout(self.config.page_settle_ms)

        except Exception:
            pass

        try:
            def _assert_people_allowed():
                html = self.page.content()
                assert_linkedin_allowed(url=people_url, text=_body_text(self.page))
                return html

            html = self._retry_on_rate_limit(
                _assert_people_allowed, context=f"company:{people_url}"
            )

        except LinkedInProtectionError as exc:
            reason = exc.signal.event.value
            self._enter_halted(reason, self._safe_url() or people_url)
            result.errors.append(reason)
            self._event("AUTH_REQUIRED", error=str(exc))

            return result

        validation = validate_people_page(
            html, url=people_url, expected_company_slug=result.company
        )

        if validation:
            result.errors.extend(validation)
            self._event("PARSER_FAILURE", errors=validation)

            return result

        self._event("PEOPLE_DOM_VALIDATED", url=people_url)
        parse_result = self._extract_with_loading(people_url, result.company)
        records = parse_result.records
        result.parser_diagnostics = {
            "source_url": parse_result.diagnostics.source_url,
            "url_matches_company_people": parse_result.diagnostics.url_matches_company_people,
            "markers_found": parse_result.diagnostics.markers_found,
            "person_anchor_count": parse_result.diagnostics.person_anchor_count,
            "ignored_anchor_count": parse_result.diagnostics.ignored_anchor_count,
            "card_count": parse_result.diagnostics.card_count,
            "duplicate_count": parse_result.diagnostics.duplicate_count,
            "errors": parse_result.diagnostics.errors,
        }

        result.people_discovered = len(records)

        if not records:
            self._event(
                "NO_PUBLIC_PROFILES",
                company=result.company,
                url=result.people_page_url,
                reason="People page loaded successfully but no publicly parseable employee profiles were available",
            )

            return result

        self.store.upsert_discovery(
            [r.to_dict() for r in records],
            company=result.company,
            company_url=company_url,
            source_page=people_url,
        )

        included = excluded = unknown = 0
        classification_counts: dict[str, int] = {}
        classified_records = []

        classifier_mode = (
            getattr(self.config, "classifier_mode", "rules_only") or "rules_only"
        )
        min_confidence = getattr(self.config, "local_model_min_confidence", None)
        ambiguous_review = (
            getattr(self.config, "ambiguous_requires_review", True) is not False
        )

        for rec in records:
            title = rec.title or rec.headline
            stored = self.store.get(rec.profile_url)
            outcome = classify_profile(
                title,
                rec.headline,
                rec.company_name,
                stored=stored,
                classifier_version=CLASSIFIER_VERSION,
                classifier_mode=classifier_mode,
                min_confidence=min_confidence,
            )
            classification = outcome.classification

            category_name = classification.category.value
            classification_counts[category_name] = (
                classification_counts.get(category_name, 0) + 1
            )

            result.employees.append(
                {
                    **rec.to_dict(),
                    "category": category_name,
                    "classification_reason": classification.reason,
                    "classification_confidence": classification.confidence,
                }
            )

            status = (
                "excluded"
                if classification.category.value == "EXCLUDED"
                else (
                    "unknown"
                    if classification.category.value == "UNKNOWN"
                    else "classified"
                )
            )

            if not outcome.used_cache:
                # Fresh classification: persist category, method (RULE /
                # LOCAL_MODEL), evidence, classifier version, and the
                # evidence hash used for change detection.
                self.store.upsert_classification(
                    rec.profile_url,
                    category=classification.category.value,
                    score=0,
                    reason=classification.reason,
                    confidence=classification.confidence,
                    status=status,
                    exclusion_reason=classification.reason if status == "excluded" else "",
                    method=outcome.method,
                    evidence=classification.evidence,
                    classifier_version=outcome.classifier_version,
                    evidence_hash=outcome.evidence_hash,
                )

            if classification.category.value == "EXCLUDED":
                excluded += 1

                self._event(
                    "ROLE_EXCLUDED",
                    profile=rec.profile_url,
                    name=rec.name,
                    reason=classification.reason,
                )

            elif classification.category.value == "UNKNOWN":
                unknown += 1

                self._event(
                    "ROLE_UNKNOWN",
                    profile=rec.profile_url,
                    name=rec.name,
                    reason=classification.reason,
                )

                if (
                    ambiguous_review
                    and not outcome.used_cache
                    and classification.evidence
                ):
                    self._event(
                        "ROLE_REVIEW_REQUIRED",
                        profile=rec.profile_url,
                        name=rec.name,
                        reason=classification.reason,
                    )

            else:
                included += 1

                classified_records.append(
                    {**rec.to_dict(), "classification": classification}
                )

                self._event(
                    "ROLE_CLASSIFIED",
                    profile=rec.profile_url,
                    name=rec.name,
                    category=classification.category.value,
                )

        self._event(
            "CLASSIFICATION_METRICS",
            company=result.company,
            **get_classification_metrics().snapshot(),
        )

        ranked = rank_candidates(classified_records)
        ranked = cap_targets(ranked, self.config.max_targets_per_company)
        result.ranked = [r.to_dict() for r in ranked]
        result.people_included = len(ranked)
        result.people_excluded = excluded
        result.people_unknown = unknown
        result.classification_counts = classification_counts

        # Persist ranked candidates as queued. Failed candidates are
        # retryable: a fresh ranking re-queues them for another attempt.
        # Terminal states (processed/connected/pending/requested/excluded/
        # unknown) are never resurrected here.
        for cand in ranked:
            stored = self.store.get(cand.profile_url)

            if stored and stored["status"] in {"classified", "queued", "failed"}:
                self.store.set_status(cand.profile_url, "queued")

            self._event(
                "CANDIDATE_RANKED",
                profile=cand.profile_url,
                name=cand.name,
                score=cand.score,
                reason=cand.reason,
            )

        return result

    def run(self, company_urls: list[str]) -> dict:
        """Run one exploration cycle behind the strict gate and run lock.

        Order (all enforced in this service layer, never only in the CLI):

        1. CHECK_EXISTING_QUEUE: refuse to explore while any candidate is in
           a non-terminal (actionable) queue state.
        2. Acquire the database-level exploration lock so competing requests
           cannot launch overlapping explorations.
        3. EXPLORE -> PERSIST -> FINALIZE -> PROCESS_NEW_QUEUE -> VERIFY.
        4. Release the lock exactly once, in a finally block.
        """
        summary: dict[str, Any] = {
            "companies": [],
            "errors": [],
            "contacted": 0,
            "halted": False,
            "halt_reason": None,
            "halt_url": None,
            "processed_companies": 0,
            "failed_companies": 0,
        }

        # 1. Strict exploration gate: no new exploration while the previous
        # queue still holds outstanding work.
        gate_may_start, gate_counts = self.store.can_start_exploration()

        if not gate_may_start:
            self._event(
                "EXPLORATION_GATE_BLOCKED",
                reason="previous run has outstanding queue work",
                outstanding_counts=gate_counts,
            )

            summary["errors"].append(
                f"Exploration blocked: previous run has outstanding queue "
                f"work. Counts by state: {gate_counts}. Resolve or skip "
                f"outstanding candidates before starting a new run."
            )
            summary["halted"] = True
            summary["halt_reason"] = "exploration_blocked_outstanding_queue"
            summary["halt_url"] = self._safe_url() or ""

            return summary

        # 2. Database-level single-run lock.
        owner = f"exploration:{threading.get_ident()}:{int(time.time() * 1000)}"
        acquired, lock_message = self.store.acquire_exploration_lock(owner)

        if not acquired:
            self._event(
                "EXPLORATION_LOCK_HELD",
                reason=lock_message,
            )

            summary["errors"].append(f"Exploration blocked: {lock_message}")
            summary["halted"] = True
            summary["halt_reason"] = "exploration_already_running"
            summary["halt_url"] = self._safe_url() or ""

            return summary

        try:
            return self._run_exploration(company_urls, summary=summary)
        finally:
            # 4. Always release, including on exceptions, so a crash never
            # leaves the campaign locked until the TTL expires.
            self.store.release_exploration_lock(owner)

    def _run_exploration(
        self,
        company_urls: list[str],
        *,
        summary: dict[str, Any] | None = None,
    ) -> dict:
        # Fresh terminal state per run; a halted instance must not leak
        # across runs, but once halted within a run nothing may navigate.
        self._halted = False
        self._halt_reason = ""
        self._halt_url = ""
        self._reset_navigation_health()
        reset_classification_metrics()

        # --- Exploration Gate (defense in depth) ---
        # The public run() checks the gate first; callers reaching this method
        # directly must face the same restriction.
        summary = summary or {
            "companies": [],
            "errors": [],
            "contacted": 0,
            "halted": False,
            "halt_reason": None,
            "halt_url": None,
            "processed_companies": 0,
            "failed_companies": 0,
        }

        gate_may_start, gate_counts = self.store.can_start_exploration()
        if not gate_may_start:
            halt_reason = "exploration_blocked_outstanding_queue"
            self._event(
                "EXPLORATION_GATE_BLOCKED",
                reason="previous run has outstanding queue work",
                outstanding_counts=gate_counts,
            )
            summary["errors"].append(
                f"Exploration blocked: previous run has outstanding queue work. "
                f"Counts by state: {gate_counts}. "
                f"Resolve or skip outstanding candidates before starting a new run."
            )
            summary["halted"] = True
            summary["halt_reason"] = halt_reason
            summary["halt_url"] = self._safe_url() or ""
            return summary
        # -------------------------------------------

        ranked_targets: list[RankedCandidate] = []
        inspected: set[str] = set()
        inspected_count = 0

        for url in company_urls[: self.config.max_companies_per_run]:
            if self._halted:
                self._event(
                    "COMPANY_SKIPPED",
                    company=company_slug_from_url(url),
                    reason="campaign_halted",
                    halt_reason=self._halt_reason,
                )

                break

            try:
                company = self._retry_on_rate_limit(
                    lambda: self.process_company(url),
                    context=f"run:{url}",
                )

            except LinkedInProtectionError as exc:
                reason = exc.signal.event.value
                self._enter_halted(reason, self._safe_url())

                summary["errors"].append(reason)

                break

            except CompanyNavigationError as exc:
                nav_url = exc.url or self._safe_url()

                self._event(
                    "COMPANY_NAVIGATION_FAILED",
                    company=company_slug_from_url(url),
                    reason=exc.reason,
                    url=nav_url,
                )

                company = CompanyResult(
                    company=company_slug_from_url(url),
                    company_url=url,
                    errors=[f"COMPANY_NAVIGATION_FAILED: {exc.reason}"],
                    dry_run=self.config.dry_run,
                )

            except Exception as exc:
                nav_url = self._safe_url()

                self._event(
                    "COMPANY_NAVIGATION_FAILED",
                    company=company_slug_from_url(url),
                    reason=f"{type(exc).__name__}: {exc}",
                    url=nav_url,
                )

                company = CompanyResult(
                    company=company_slug_from_url(url),
                    company_url=url,
                    errors=[f"{type(exc).__name__}: {exc}"],
                    dry_run=self.config.dry_run,
                )

            summary["companies"].append(company.to_dict())

            if company.errors:
                summary["errors"].extend(company.errors)

                summary["failed_companies"] += 1

            else:
                summary["processed_companies"] += 1

            if self._halted:
                # Protection during this company: terminal halt, no further
                # companies and no post-processing navigation.
                break

            for row in company.ranked:
                candidate = RankedCandidate(
                    name=row["name"],
                    profile_url=canonical_profile_url(row["profile_url"]),
                    title=row["title"],
                    category=RoleCategory(row["category"]),
                    score=row["score"],
                    reason=row["reason"],
                    confidence=row["confidence"],
                    company=row.get("company", ""),
                    evidence=row.get("evidence", ""),
                    source=row.get("source", ""),
                    current_role=row.get("current_role", ""),
                )

                if candidate.profile_url not in inspected:
                    inspected.add(candidate.profile_url)
                    ranked_targets.append(candidate)

        summary["halted"] = self._halted
        summary["halt_reason"] = self._halt_reason or None
        summary["halt_url"] = self._halt_url or None

        if self._halted:
            self._event(
                "POST_PROCESSING_SKIPPED",
                reason="campaign_halted",
                halt_reason=self._halt_reason,
                halt_url=self._halt_url,
            )

            summary["profiles_inspected"] = 0

            return summary

        if self.config.dry_run:
            states, inspect_errors, inspected_count = self.inspect_connection_states(
                ranked_targets,
                max_profiles=self.config.max_profiles_to_visit_per_run,
            )

            summary["connection_states"] = states

            summary["errors"].extend(inspect_errors)

            for company in summary["companies"]:
                company_urls = {
                    candidate["profile_url"] for candidate in company.get("ranked", [])
                }

                company["connection_states"] = {
                    url: state for url, state in states.items() if url in company_urls
                }

            if self._halted:
                summary["halted"] = True
                summary["halt_reason"] = self._halt_reason or None
                summary["halt_url"] = self._halt_url or None

                self._event(
                    "POST_PROCESSING_SKIPPED",
                    reason="campaign_halted",
                    halt_reason=self._halt_reason,
                    halt_url=self._halt_url,
                )

        elif self.config.review_mode:
            self._event("CAMPAIGN_STOPPED", reason="review_mode_enabled")
            summary["review_required"] = True

        else:
            summary["connection_results"] = self.send_connection_requests(
                ranked_targets,
                dry_run=False,
                send_without_note=self.config.connection_send_without_note,
            )

            if self._halted:
                summary["halted"] = True
                summary["halt_reason"] = self._halt_reason or None
                summary["halt_url"] = self._halt_url or None

        # --- FINALIZE_EXPLORATION ---
        # Persist every discovered candidate as a durable queue entry.
        # Ensure no candidate is lost because the process ended, the browser
        # crashed, or the process exited.
        self._finalize_exploration()
        # --------------------------------

        # --- PROCESS_NEW_QUEUE ---
        # Transition new queue entries to appropriate states and process them.
        self._process_new_queue()
        # ---------------------------

        # --- VERIFY_QUEUE_EMPTY ---
        # Verify that the queue is empty (all resolved or skipped) before
        # considering the run complete. If outstanding work remains, the gate
        # will block the next exploration run.
        queue_empty = not self.store.has_outstanding_work()
        summary["queue_empty"] = queue_empty
        if not queue_empty:
            self._event(
                "QUEUE_NOT_EMPTY_AFTER_RUN",
                reason="some candidates remain in non-terminal queue states",
            )
        # ---------------------------

        summary["profiles_inspected"] = inspected_count

        return summary

    def inspect_connection_states(
        self,
        targets: list[RankedCandidate],
        *,
        max_profiles: int,
    ) -> tuple[dict[str, str], list[str], int]:
        """Read visible connection states without opening any Connect UI."""
        states: dict[str, str] = {}
        errors: list[str] = []
        visited = 0

        if self._halted:
            self._event(
                "POST_PROCESSING_SKIPPED",
                reason="campaign_halted",
                halt_reason=self._halt_reason,
                halt_url=self._halt_url,
            )

            return states, errors, visited

        for cand in targets:
            if self._halted:
                self._event(
                    "POST_PROCESSING_SKIPPED",
                    reason="campaign_halted",
                    halt_reason=self._halt_reason,
                    halt_url=self._halt_url,
                )

                break

            if visited >= max_profiles:
                self._event(
                    "CAMPAIGN_STOPPED", reason="profile_visit_limit", limit=max_profiles
                )

                break

            current = self.store.get(cand.profile_url)

            # Terminal/no-revisit states: requested/pending/connected are
            # final; processed/excluded are intentionally never retried.
            # "failed" is deliberately NOT skipped: it is a technical failure
            # and remains retryable, so it is re-inspected fresh each run.
            # "unknown" stays terminal for actions but its observation error
            # metadata may still be refreshed via record_observation_error.
            if current and current["status"] in {
                "requested",
                "pending",
                "connected",
                "processed",
                "excluded",
            }:
                state = current.get("connection_state") or "UNKNOWN"
                states[cand.profile_url] = state

                continue

            self._event("PROFILE_OPENED", profile=cand.profile_url, name=cand.name)

            def _profile_goto():
                self.page.goto(
                    cand.profile_url,
                    wait_until="domcontentloaded",
                    timeout=_NAV_TIMEOUT_MS,
                )

                try:
                    self._wait(PacingAction.PROFILE_NAVIGATION)

                except Exception:
                    pass

                text = _body_text(self.page)
                assert_linkedin_allowed(url=self._safe_url(), text=text)

            try:
                self._retry_on_rate_limit(
                    _profile_goto, context=f"inspect:{cand.profile_url}"
                )

            except LinkedInProtectionError as exc:
                reason = exc.signal.event.value
                self._enter_halted(reason, self._safe_url() or cand.profile_url)
                errors.append(reason)

                break

            except Exception as exc:
                try:
                    self._retry_on_rate_limit(
                        self._protection_check_current,
                        context="inspect:protection_check",
                    )

                except LinkedInProtectionError as pexc:
                    reason = pexc.signal.event.value
                    self._enter_halted(reason, self._safe_url() or cand.profile_url)
                    errors.append(reason)

                    break

                errors.append(f"PROFILE_NAVIGATION_ERROR: {type(exc).__name__}: {exc}")
                is_network_error = self._record_navigation_network_failure(
                    exc,
                    phase="profile_navigation",
                    url=self._safe_url() or cand.profile_url,
                )

                if current and current.get("status") == "unknown":
                    self.store.record_observation_error(
                        cand.profile_url, last_error=str(exc)
                    )

                else:
                    self.store.set_status(
                        cand.profile_url, "failed", last_error=str(exc)
                    )

                if is_network_error and self._halted:
                    break

                continue

            visited += 1
            ok, detail = verify_profile_target(
                self.page, expected_url=cand.profile_url, expected_name=cand.name
            )

            if not ok:
                errors.append(f"PROFILE_VALIDATION_ERROR: {detail}")

                if current and current.get("status") == "unknown":
                    self.store.record_observation_error(
                        cand.profile_url, last_error=detail
                    )

                else:
                    self.store.set_status(cand.profile_url, "failed", last_error=detail)

                continue

            try:
                action_diag = collect_profile_action_diagnostics(
                    self.page, cand.name, cand.profile_url
                )
            except Exception as exc:
                action_diag = {"diagnostics_error": f"{type(exc).__name__}: {exc}"}
            self._event(
                "PROFILE_ACTION_DIAGNOSTICS",
                profile=cand.profile_url,
                name=cand.name,
                diagnostics=action_diag,
            )

            try:
                detail = self._retry_on_rate_limit(
                    lambda: detect_connection_state_detail(self.page),
                    context="inspect:state",
                )
                state = detail.state

            except LinkedInProtectionError as exc:
                reason = exc.signal.event.value
                self._enter_halted(reason, self._safe_url() or cand.profile_url)
                errors.append(reason)

                break

            states[cand.profile_url] = state.value

            if state is ConnectionState.UNKNOWN:
                self._event(
                    "PROFILE_STATE_UNKNOWN",
                    profile=cand.profile_url,
                    name=cand.name,
                    reason=detail.evidence,
                    source=detail.source,
                )

            else:
                self._event(
                    "PROFILE_STATE_DETECTED",
                    profile=cand.profile_url,
                    name=cand.name,
                    state=state.value,
                    evidence=detail.evidence,
                    source=detail.source,
                )

            if current and current["status"] == "unknown":
                # A previous UNKNOWN is terminal for actions. Record fresh
                # visible evidence, but do not promote it into an actionable
                # lifecycle state automatically.
                self.store.set_status(
                    cand.profile_url,
                    "unknown",
                    connection_state=state.value,
                    last_error="",
                )

            elif state is ConnectionState.CONNECTED:
                self.store.set_status(
                    cand.profile_url, "connected", connection_state=state.value
                )

            elif state is ConnectionState.PENDING:
                self.store.set_status(
                    cand.profile_url, "pending", connection_state=state.value
                )

            elif state is ConnectionState.UNKNOWN:
                self.store.set_status(
                    cand.profile_url, "unknown", connection_state=state.value
                )

            elif state is ConnectionState.NOT_CONNECTED:
                self.store.set_status(
                    cand.profile_url, "queued", connection_state=state.value
                )

            elif state in (ConnectionState.MESSAGE_ONLY, ConnectionState.FOLLOW_ONLY):
                # Explicit non-connection relationships: observed, persisted,
                # never actionable.
                self.store.set_status(
                    cand.profile_url, "processed", connection_state=state.value
                )

            else:
                self.store.set_status(
                    cand.profile_url, "processed", connection_state=state.value
                )

        return states, errors, visited

    # ---------------- connection requests ----------------

    def send_connection_requests(
        self,
        targets: list[RankedCandidate],
        *,
        dry_run: bool | None = None,
        send_without_note: bool = True,
    ) -> list[dict]:
        """Open candidate profiles and process connection requests safely."""
        dry_run = self.config.dry_run if dry_run is None else dry_run
        outcomes: list[dict] = []

        if self._halted:
            self._event(
                "POST_PROCESSING_SKIPPED",
                reason="campaign_halted",
                halt_reason=self._halt_reason,
                halt_url=self._halt_url,
            )

            return outcomes

        for cand in targets[: self.config.max_profiles_to_visit_per_run]:
            if self._halted:
                self._event(
                    "POST_PROCESSING_SKIPPED",
                    reason="campaign_halted",
                    halt_reason=self._halt_reason,
                    halt_url=self._halt_url,
                )

                break

            current = self.store.get(cand.profile_url)

            if current and current["status"] in {
                "unknown",
                "excluded",
            }:
                outcomes.append(
                    {
                        "profile_url": cand.profile_url,
                        "action": "blocked_terminal_state",
                        "state": current["status"],
                    }
                )
                continue

            if self.store.already_processed(cand.profile_url):
                outcomes.append(
                    {
                        "profile_url": cand.profile_url,
                        "action": "already_processed",
                    }
                )

                continue

            self._event(
                "PROFILE_OPENED",
                profile=cand.profile_url,
                name=cand.name,
            )

            # -----------------------------------------------------------
            # Open candidate profile
            # -----------------------------------------------------------

            def _send_goto():
                self.page.goto(
                    cand.profile_url,
                    wait_until="domcontentloaded",
                    timeout=_NAV_TIMEOUT_MS,
                )

                try:
                    self._wait(PacingAction.PROFILE_NAVIGATION)

                except Exception:
                    pass

                text = _body_text(self.page)

                assert_linkedin_allowed(
                    url=cand.profile_url,
                    text=text,
                )

            try:
                self._retry_on_rate_limit(
                    _send_goto, context=f"send:{cand.profile_url}"
                )

            except LinkedInProtectionError as exc:
                reason = exc.signal.event.value

                self._enter_halted(
                    reason,
                    self._safe_url() or cand.profile_url,
                )

                self._event(
                    "RATE_LIMIT_DETECTED",
                    error=str(exc),
                )

                self.store.set_status(
                    cand.profile_url,
                    "failed",
                    last_error=str(exc),
                )

                outcomes.append(
                    {
                        "profile_url": cand.profile_url,
                        "action": "stopped",
                        "error": str(exc),
                    }
                )

                break

            except Exception as exc:
                # Check whether the navigation failure actually indicates
                # a LinkedIn protection/challenge condition.
                try:
                    self._retry_on_rate_limit(
                        self._protection_check_current,
                        context="send:protection_check",
                    )

                except LinkedInProtectionError as pexc:
                    reason = pexc.signal.event.value

                    self._enter_halted(
                        reason,
                        self._safe_url() or cand.profile_url,
                    )

                    self.store.set_status(
                        cand.profile_url,
                        "failed",
                        last_error=str(pexc),
                    )

                    outcomes.append(
                        {
                            "profile_url": cand.profile_url,
                            "action": "stopped",
                            "error": str(pexc),
                        }
                    )

                    break

                # Handle repeated browser/network resolution failures.
                is_network_error = self._record_navigation_network_failure(
                    exc,
                    phase="profile_navigation",
                    url=self._safe_url() or cand.profile_url,
                )

                if is_network_error and self._halted:
                    outcomes.append(
                        {
                            "profile_url": cand.profile_url,
                            "action": "stopped",
                            "error": str(exc),
                        }
                    )

                    break

                self.store.set_status(
                    cand.profile_url,
                    "failed",
                    last_error=str(exc),
                )

                outcomes.append(
                    {
                        "profile_url": cand.profile_url,
                        "action": "failed",
                        "error": str(exc),
                    }
                )

                continue

            # -----------------------------------------------------------
            # Verify that the opened page is actually the target profile.
            # -----------------------------------------------------------

            ok, detail = verify_profile_target(
                self.page,
                expected_url=cand.profile_url,
                expected_name=cand.name,
            )

            if not ok:
                self.store.set_status(
                    cand.profile_url,
                    "failed",
                    last_error=detail,
                )

                outcomes.append(
                    {
                        "profile_url": cand.profile_url,
                        "action": "failed",
                        "error": detail,
                    }
                )

                continue

            # -----------------------------------------------------------
            # Detect state and optionally send connection request.
            # Read-only diagnostics first (never clicks), then the
            # action-scoped send which may inspect the target More menu.
            # -----------------------------------------------------------

            try:
                send_diag = collect_profile_action_diagnostics(
                    self.page, cand.name, cand.profile_url
                )
            except Exception as exc:
                send_diag = {"diagnostics_error": f"{type(exc).__name__}: {exc}"}
            self._event(
                "PROFILE_ACTION_DIAGNOSTICS",
                profile=cand.profile_url,
                name=cand.name,
                phase="pre_send",
                diagnostics=send_diag,
            )

            try:
                outcome: ConnectOutcome = self._retry_on_rate_limit(
                    lambda: send_connection_request(
                        self.page,
                        profile_name=cand.name,
                        profile_url=cand.profile_url,
                        dry_run=dry_run,
                        send_without_note=send_without_note,
                    ),
                    context=f"send:request:{cand.profile_url}",
                )

            except LinkedInProtectionError as exc:
                reason = exc.signal.event.value

                self._enter_halted(
                    reason,
                    self._safe_url() or cand.profile_url,
                )

                self.store.set_status(
                    cand.profile_url,
                    "failed",
                    last_error=str(exc),
                )

                outcomes.append(
                    {
                        "profile_url": cand.profile_url,
                        "action": "stopped",
                        "error": str(exc),
                    }
                )

                break

            # -----------------------------------------------------------
            # Persist observable outcome.
            # -----------------------------------------------------------

            self._event(
                "CONNECTION_REQUEST_RESULT",
                profile=cand.profile_url,
                state=outcome.state.value,
                action=outcome.action,
            )

            if outcome.action == "sent":
                self.store.set_status(
                    cand.profile_url,
                    "requested",
                    connection_state="PENDING",
                    request_timestamp=time.time(),
                )

            elif outcome.action == "already_connected":
                self.store.set_status(
                    cand.profile_url,
                    "connected",
                    connection_state=outcome.state.value,
                )

            elif outcome.action == "pending":
                self.store.set_status(
                    cand.profile_url,
                    "pending",
                    connection_state=outcome.state.value,
                )

            elif outcome.action == "blocked":
                self.store.set_status(
                    cand.profile_url,
                    "processed",
                    connection_state=outcome.state.value,
                )

            elif outcome.action == "dry_run":
                self.store.set_status(
                    cand.profile_url,
                    "queued",
                    connection_state=outcome.state.value,
                )

            elif outcome.action == "unknown":
                self.store.set_status(
                    cand.profile_url,
                    "unknown",
                    last_error=outcome.detail,
                )

            else:
                self.store.set_status(
                    cand.profile_url,
                    "failed",
                    last_error=outcome.detail,
                )

            outcomes.append(
                {
                    "profile_url": cand.profile_url,
                    "action": outcome.action,
                    "state": outcome.state.value,
                    "detail": outcome.detail,
                }
            )

            # -----------------------------------------------------------
            # Centralized pacing between connection operations.
            # -----------------------------------------------------------

            try:
                self._wait(PacingAction.CONNECT)

            except Exception:
                pass

        return outcomes

    def _finalize_exploration(self) -> None:
        """Persist every discovered candidate as a durable queue entry.

        Ensures no candidate is lost because the process ended, the browser
        crashed, or the process exited. Every candidate that was discovered
        during exploration must end the run in an explicit queue state:

        - ``discovered`` -> ``classified``  (promoted, never left raw)
        - ``classified`` -> ``queued``      (durable queue entry created)

        Terminal states (excluded / unknown / resolved / skipped / requested /
        pending / connected / processed) are never modified here: resolving an
        item must never silently revive it, and the gate already treats
        non-terminal states as outstanding work.
        """
        for candidate in self.store.candidates_by_status("discovered"):
            self.store.safe_transition(candidate["profile_url"], "classified")

        for candidate in self.store.candidates_by_status("classified"):
            self.store.safe_transition(candidate["profile_url"], "queued")

    def _process_new_queue(self) -> None:
        """Process new queue entries after exploration.

        Transitions ``queued`` entries to ``in_review`` so the user can review
        each candidate before any manual outreach action. Items already in a
        later state are left untouched.
        """
        for candidate in self.store.candidates_by_status("queued"):
            self.store.safe_transition(candidate["profile_url"], "in_review")


# ---------------------------------------------------------------------------
# Offline persisted-queue processing (no browser, no discovery, no outreach).
# ---------------------------------------------------------------------------

#: States that ``--people-queue-resume`` drains, in first-seen order.
RESUME_SOURCE_STATES: tuple[str, ...] = ("classified", "queued", "failed")


def process_persisted_queue(
    store: PeopleCandidateStore,
    *,
    batch_size: int = 25,
    limit: int | None = None,
    from_states: tuple[str, ...] = RESUME_SOURCE_STATES,
    logger=None,
) -> dict[str, Any]:
    """Advance already-persisted candidates toward manual review, offline.

    Genuine per-candidate work (not a blind status flip):

    - ``discovered`` leftovers are never processed here; callers should have
      finalized them via ``_finalize_exploration`` first. This function drains
      ``classified`` -> ``queued`` -> ``in_review`` and ``failed`` ->
      ``in_review`` so every item lands in front of a human reviewer.
    - Every transition goes through ``PeopleCandidateStore.safe_transition``
      (the validated state machine), preserving name/title/category/score/
      evidence/connection_state/last_error. No column is ever nulled.
    - Batches of ``batch_size`` rows are read in stable
      (``discovered_at``, ``rowid``) order with ``LIMIT``/``OFFSET``; each
      ``safe_transition`` commits immediately, so killing the process
      mid-run loses nothing and a later resume simply skips rows that have
      already advanced (idempotent, resume-safe).
    - Per-candidate failures are recorded in the summary and processing
      continues with the next candidate; the run never aborts early and
      never touches the network, a browser page, or connection requests.
      No automated retries are attempted: a failed item stays visible in
      ``in_review``/``error`` for a human to decide.

    Returns a summary dict with batch counts and per-candidate errors.
    """
    if batch_size <= 0:
        raise ValueError("batch_size must be > 0")
    if limit is not None and limit <= 0:
        raise ValueError("limit must be > 0 or None")

    log = logger or (lambda event, **kw: None)
    summary: dict[str, Any] = {
        "scanned": 0,
        "moved_to_review": 0,
        "promoted_classified_to_queued": 0,
        "requeued_failed_to_review": 0,
        "already_settled": 0,
        "errors": [],
        "batches": 0,
    }
    processed_total = 0
    offset = 0
    while True:
        if limit is not None and processed_total >= limit:
            break
        size = batch_size
        if limit is not None:
            size = min(size, limit - processed_total)
        batch = store.fetch_queue_batch(from_states, limit=size, offset=offset)
        if not batch:
            break
        summary["batches"] += 1
        # OFFSET-based paging over a shrinking source set would skip rows as
        # earlier rows leave the source states. Because every successfully
        # processed row leaves ``from_states``, the next batch always starts
        # at offset 0 over the *remaining* rows; rows that errored stay in
        # the source set, so advance past them explicitly to avoid a loop.
        errors_in_batch = 0
        for candidate in batch:
            if limit is not None and processed_total >= limit:
                break
            profile_url = candidate.get("profile_url", "")
            summary["scanned"] += 1
            processed_total += 1
            try:
                current = store.get(profile_url)
                if current is None:
                    summary["already_settled"] += 1
                    continue
                status = current.get("status")
                if status not in set(from_states):
                    # Another pass (or the user) already advanced it.
                    summary["already_settled"] += 1
                    continue
                if status == "classified":
                    err = store.safe_transition(profile_url, "queued")
                    if err:
                        summary["errors"].append(
                            {"profile_url": profile_url, "error": err}
                        )
                        errors_in_batch += 1
                        continue
                    summary["promoted_classified_to_queued"] += 1
                elif status == "failed":
                    err = store.safe_transition(profile_url, "in_review")
                    if err:
                        summary["errors"].append(
                            {"profile_url": profile_url, "error": err}
                        )
                        errors_in_batch += 1
                        continue
                    summary["requeued_failed_to_review"] += 1
                    summary["moved_to_review"] += 1
                    log(
                        "QUEUE_CANDIDATE_REVIEW_READY",
                        profile=profile_url,
                        previous_status=status,
                    )
                    continue
                # status is now queued (directly, or just promoted above).
                err = store.safe_transition(profile_url, "in_review")
                if err:
                    summary["errors"].append(
                        {"profile_url": profile_url, "error": err}
                    )
                    errors_in_batch += 1
                    continue
                summary["moved_to_review"] += 1
                log(
                    "QUEUE_CANDIDATE_REVIEW_READY",
                    profile=profile_url,
                    previous_status=status,
                )
            except Exception as exc:  # per-candidate isolation: never abort
                summary["errors"].append(
                    {
                        "profile_url": profile_url,
                        "error": f"{type(exc).__name__}: {exc}",
                    }
                )
                errors_in_batch += 1
        log(
            "QUEUE_RESUME_BATCH",
            batch=summary["batches"],
            moved_to_review=summary["moved_to_review"],
            errors=len(summary["errors"]),
        )
        if errors_in_batch:
            # Errored rows stay in the source states; step past this window
            # so the next batch makes progress instead of re-reading them.
            offset += len(batch)
        # On a clean batch every row left the source states, so offset stays
        # 0 and the next read sees the following window of remaining rows.
        if limit is not None and processed_total >= limit:
            break
    return summary


def _body_text(page) -> str:
    try:
        return page.locator("body").inner_text(timeout=3_000) or ""

    except Exception:
        return ""


def _default_log(event: str, **kw: Any) -> None:
    logger.info("event=%s %s", event, json.dumps(kw, default=str))
