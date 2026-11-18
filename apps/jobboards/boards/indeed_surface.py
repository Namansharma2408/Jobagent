"""Read-only observation of the Indeed *application surface*.

This module describes **what an Indeed listing page exposes** without
interacting with it:

* the route the page landed on (requested -> observed),
* the listing structure the page publishes as JSON-LD ``JobPosting``,
* the apply control (native Indeed Apply vs. "Apply on company site"),
* every applicant-facing form control the page renders.

Hard rules (enforced by the code below, not by convention):

* it never clicks Apply, or anything else,
* it never types into a field,
* it never submits a form,
* it never reads cookies, tokens or credentials,
* it never invents a field it did not observe.

The result is a *structure* description. Questions that are only rendered
after the apply control is activated are therefore **not** observed —
they are behind the apply route, which this repository deliberately does
not enter (see ``docs/knowledge_graph/SAFETY_AND_POLICIES.md`` S8b).

The observations are integrated with the existing ontology and
answer-source system by :func:`question_rows`, which maps every observed
applicant-facing control to canonical fact keys and an answer mode using
the same machinery the other providers use.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse


TAG = "[indeed-surface]"

#: Apply controls, by selector (structural discovery).
APPLY_SELECTORS = (
    "#indeedApplyButton",
    "div.jobsearch-IndeedApplyButton button",
    "div.jobsearch-IndeedApplyButton a",
    "button[id*='applyButton']",
    "a[href*='smartapply.indeed.com']",
    "a[href*='/jobs/apply']",
)

#: The apply control is often a plain button whose label says what it
#: does ("Apply now", "Apply on company site", ...).
APPLY_TEXT_PATTERN = re.compile(
    r"^\s*(apply( now| on company site)?|apply via (indeed|company)|"
    r"easy apply)\s*$",
    re.I,
)

#: Controls whose content could carry applicant data are reduced to a
#: marker; nothing that could hold personal content is ever stored.
_SENSITIVE_HINT = re.compile(
    r"(resume|cv|upload|file|photo|password|ssn|social.security)", re.I
)

FORM_SELECTORS = ("input", "textarea", "select", "label")

#: The listing page's own search box. Its controls are not application
#: questions (observed on every inspected listing, 2026-10-19/20).
SITE_SEARCH_LABELS = frozenset(
    {"what", "where", "search", "find jobs", "job title, keywords, or company"}
)

SITE_SEARCH_PLACEHOLDERS = frozenset(
    {
        "job title, keywords, or company",
        'city, state, zip code, or "remote"',
    }
)

#: Surface families.
SURFACE_NATIVE = "indeed_native"
SURFACE_EXTERNAL = "external_ats"
SURFACE_UNKNOWN = "unknown"

#: Query parameters that carry a session/visitor token. They are
#: replaced by a placeholder in the sanitized fixture so the artifact
#: can be committed without carrying a live token.
_VOLATILE_PARAMS = (
    "iauid",
    "vjtk",
    "mvj",
    "pingbackurl",
    "indeedapplyablejobid",
    "uuid",
    "token",
    "sessionid",
)

_SENSITIVE_QUERY_KEY = re.compile(
    r"(uid|token|session|key|signature|secret)", re.I
)


# ============================================================
# Observation
# ============================================================


@dataclass(frozen=True)
class ApplyControl:
    """One observed apply control."""

    selector: str
    text: str
    href: str
    aria_label: str
    testid: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "selector": self.selector,
            "text": self.text,
            "href": self.href,
            "aria_label": self.aria_label,
            "testid": self.testid,
        }


@dataclass(frozen=True)
class FormControl:
    """One observed form control (structure only, never a value)."""

    tag: str
    control_type: str
    name: str
    element_id: str
    placeholder: str
    aria_label: str
    required: bool
    sensitive: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "tag": self.tag,
            "control_type": self.control_type,
            "name": self.name,
            "element_id": self.element_id,
            "placeholder": self.placeholder,
            "aria_label": self.aria_label,
            "required": self.required,
            "sensitive": self.sensitive,
        }

    @property
    def label(self) -> str:
        """The best observed label for this control."""
        return (self.aria_label or self.placeholder or self.name or "").strip()


@dataclass(frozen=True)
class IndeedSurfaceObservation:
    """The observed application surface of one Indeed listing."""

    job_id: str
    requested_url: str
    landed_url: str
    title: str
    listing_fields: dict[str, Any] = field(default_factory=dict)
    jsonld_keys: list[str] = field(default_factory=list)
    apply_controls: list[ApplyControl] = field(default_factory=list)
    form_controls: list[FormControl] = field(default_factory=list)
    iframes: list[dict[str, str]] = field(default_factory=list)
    body_excerpt: str = ""

    # -- derived -----------------------------------------------------

    @property
    def apply_surface(self) -> str:
        """Classify the route conservatively for Smart Apply eligibility.

        External labels always win. A generic "Apply now" label is not
        proof of native Indeed application support. Indeed intermediary
        authentication/onboarding routes remain unknown until there is
        positive evidence of a native application route.
        """
        labels = " ".join(
            f"{control.text} {control.aria_label}"
            for control in self.apply_controls
        )

        external_label = re.compile(
            r"apply on company site|apply via (the )?company",
            re.IGNORECASE,
        )
        explicit_native_label = re.compile(
            r"\b(?:indeed apply|easy apply)\b",
            re.IGNORECASE,
        )
        intermediary_path = re.compile(
            r"^/(?:onboarding|thirdpartysignin|auth|login)(?:/|$)",
            re.IGNORECASE,
        )

        # An explicit company-site label is decisive even if Indeed hosts
        # the initial redirect URL.
        if external_label.search(labels) or external_label.search(
            self.body_excerpt or ""
        ):
            return SURFACE_EXTERNAL

        routes: list[tuple[str, str]] = []
        for control in self.apply_controls:
            if not control.href:
                continue
            try:
                parsed = urlparse(control.href)
            except Exception:
                continue

            host = (parsed.hostname or "").lower()
            path = parsed.path or "/"
            if host:
                routes.append((host, path))

        def is_smartapply_host(host: str) -> bool:
            return (
                host == "smartapply.indeed.com"
                or host.endswith(".smartapply.indeed.com")
            )

        def is_indeed_host(host: str) -> bool:
            return host == "indeed.com" or host.endswith(".indeed.com")

        # A known Smart Apply origin is positive route evidence.
        if any(is_smartapply_host(host) for host, _ in routes):
            return SURFACE_NATIVE

        # Do not mistake an Indeed-hosted login/onboarding intermediary
        # for the actual application form.
        if any(
            is_indeed_host(host) and intermediary_path.search(path)
            for host, path in routes
        ):
            return SURFACE_UNKNOWN

        # A destination outside Indeed is an external application route.
        if any(not is_indeed_host(host) for host, _ in routes):
            return SURFACE_EXTERNAL

        # Explicit native labels are stronger evidence than generic
        # "Apply now", provided no intermediary route was detected.
        if explicit_native_label.search(labels):
            return SURFACE_NATIVE

        # Schema.org directApply is useful positive evidence, but only
        # when an apply control was actually observed.
        if self.listing_fields.get("directApply") is True and self.apply_controls:
            return SURFACE_NATIVE

        # Generic labels and missing/ambiguous metadata must not qualify.
        return SURFACE_UNKNOWN

    @property
    def apply_target_host(self) -> str:
        """Host of the observed apply target ("" when there is none)."""
        for control in self.apply_controls:
            if not control.href:
                continue
            try:
                host = urlparse(control.href).netloc.lower()
            except Exception:
                continue
            if host:
                return host
        return ""

    @property
    def application_questions(self) -> list[FormControl]:
        """Observed applicant-facing controls.

        The listing page's *site search* inputs are not application
        questions; they are identified by their observed labels and
        placeholders and are excluded, so the count is honest.
        """
        result: list[FormControl] = []
        for control in self.form_controls:
            label = control.label.lower()
            placeholder = (control.placeholder or "").lower()
            if label in SITE_SEARCH_LABELS:
                continue
            if placeholder in SITE_SEARCH_PLACEHOLDERS:
                continue
            result.append(control)
        return result


# ============================================================
# DOM helpers (read-only)
# ============================================================


def _jsonld_posting(page: Any) -> dict[str, Any]:
    """Return the DOM-embedded ``JobPosting`` object, when present."""
    try:
        raw = page.evaluate(
            """
            () => {
                const out = [];
                for (const s of document.querySelectorAll(
                    "script[type='application/ld+json']"
                )) {
                    try { out.push(JSON.parse(s.textContent || '{}')); }
                    catch (e) { /* ignore malformed blocks */ }
                }
                return out;
            }
            """
        )
    except Exception:
        return {}
    if not isinstance(raw, list):
        return {}

    def walk(node: Any) -> dict[str, Any] | None:
        if isinstance(node, dict):
            if node.get("@type") == "JobPosting":
                return node
            for value in node.values():
                found = walk(value)
                if found:
                    return found
        elif isinstance(node, list):
            for item in node:
                found = walk(item)
                if found:
                    return found
        return None

    for item in raw:
        found = walk(item)
        if found:
            return found
    return {}


def _observe_apply_controls(page: Any) -> list[ApplyControl]:
    found: list[ApplyControl] = []
    for selector in APPLY_SELECTORS:
        try:
            locator = page.locator(selector)
            count = min(locator.count(), 6)
        except Exception:
            continue
        for index in range(count):
            try:
                node = locator.nth(index)
                if not node.is_visible():
                    continue
                control = ApplyControl(
                    selector=selector,
                    text=(node.inner_text(timeout=1500) or "").strip()[:120],
                    href=(node.get_attribute("href", timeout=1500) or "").strip()[:600],
                    aria_label=(
                        node.get_attribute("aria-label", timeout=1500) or ""
                    ).strip()[:120],
                    testid=(
                        node.get_attribute("data-testid", timeout=1500) or ""
                    ).strip()[:80],
                )
            except Exception:
                continue
            if control not in found:
                found.append(control)

    # Label-based discovery (read-only).
    try:
        nodes = page.locator("a, button, [role='button']")
        count = min(nodes.count(), 80)
    except Exception:
        count = 0
    for index in range(count):
        try:
            node = nodes.nth(index)
            if not node.is_visible():
                continue
            text = (node.inner_text(timeout=1000) or "").strip()
            if not text or not APPLY_TEXT_PATTERN.match(text):
                continue
            control = ApplyControl(
                selector="text:apply",
                text=text[:120],
                href=(node.get_attribute("href", timeout=1000) or "").strip()[:600],
                aria_label=(
                    node.get_attribute("aria-label", timeout=1000) or ""
                ).strip()[:120],
                testid=(
                    node.get_attribute("data-testid", timeout=1000) or ""
                ).strip()[:80],
            )
        except Exception:
            continue
        if control not in found:
            found.append(control)
    return found


def _observe_form_controls(page: Any) -> list[FormControl]:
    controls: list[FormControl] = []
    for selector in FORM_SELECTORS:
        try:
            locator = page.locator(selector)
            count = min(locator.count(), 50)
        except Exception:
            continue
        for index in range(count):
            try:
                node = locator.nth(index)
                tag = (node.get_attribute("type", timeout=1000) or "").strip()
                name = (node.get_attribute("name", timeout=1000) or "").strip()
                element_id = (node.get_attribute("id", timeout=1000) or "").strip()
                placeholder = (
                    node.get_attribute("placeholder", timeout=1000) or ""
                ).strip()
                aria_label = (
                    node.get_attribute("aria-label", timeout=1000) or ""
                ).strip()
                required = bool(node.get_attribute("required", timeout=1000))
            except Exception:
                continue
            haystack = " ".join((name, element_id, placeholder, aria_label))
            sensitive = bool(_SENSITIVE_HINT.search(haystack))
            controls.append(
                FormControl(
                    tag=selector,
                    control_type=tag[:40],
                    name=name[:80],
                    element_id=element_id[:80],
                    placeholder=placeholder[:120],
                    aria_label=aria_label[:120],
                    required=required,
                    sensitive=sensitive,
                )
            )
    return controls


def _observe_iframes(page: Any) -> list[dict[str, str]]:
    frames: list[dict[str, str]] = []
    try:
        locator = page.locator("iframe")
        count = min(locator.count(), 10)
    except Exception:
        return frames
    for index in range(count):
        try:
            node = locator.nth(index)
            frames.append(
                {
                    "src": (node.get_attribute("src", timeout=1000) or "").strip()[:400],
                    "title": (node.get_attribute("title", timeout=1000) or "").strip()[:120],
                }
            )
        except Exception:
            continue
    return frames


def observe_surface(
    page: Any,
    *,
    job_id: str = "",
    requested_url: str = "",
) -> IndeedSurfaceObservation:
    """Observe the currently rendered Indeed listing page (read-only).

    The page must already be on the listing. This function never clicks,
    types or submits.
    """
    try:
        landed = page.url or ""
    except Exception:
        landed = ""
    try:
        title = (page.title() or "")[:200]
    except Exception:
        title = ""
    try:
        body = (page.locator("body").inner_text(timeout=5_000) or "")[:600]
    except Exception:
        body = ""

    posting = _jsonld_posting(page)
    listing_fields = {
        "employmentType": posting.get("employmentType"),
        "directApply": posting.get("directApply"),
        "hiringOrganization": (
            (posting.get("hiringOrganization") or {}).get("name")
            if isinstance(posting.get("hiringOrganization"), dict)
            else None
        ),
        "jobLocationType": posting.get("jobLocationType"),
        "applicantLocationRequirements": posting.get(
            "applicantLocationRequirements"
        ),
        "validThrough": posting.get("validThrough"),
        "baseSalary": posting.get("baseSalary"),
    }
    listing_fields = {
        key: value for key, value in listing_fields.items() if value not in (None, "")
    }

    return IndeedSurfaceObservation(
        job_id=job_id,
        requested_url=requested_url or landed,
        landed_url=landed,
        title=title,
        listing_fields=listing_fields,
        jsonld_keys=sorted(posting.keys()),
        apply_controls=_observe_apply_controls(page),
        form_controls=_observe_form_controls(page),
        iframes=_observe_iframes(page),
        body_excerpt=body.strip(),
    )


# ============================================================
# Sanitization
# ============================================================


def sanitize_url(url: str) -> str:
    """Strip volatile/session parameters from a URL."""
    if not url:
        return ""
    try:
        parsed = urlparse(url)
    except Exception:
        return ""
    if not parsed.scheme:
        return url
    kept: list[str] = []
    for part in (parsed.query or "").split("&"):
        if not part:
            continue
        key = part.split("=", 1)[0].lower()
        if key in _VOLATILE_PARAMS or _SENSITIVE_QUERY_KEY.search(key):
            kept.append(f"{key}=<redacted>")
        else:
            kept.append(part)
    return parsed._replace(query="&".join(kept)).geturl()


def sanitize_observation(
    observation: IndeedSurfaceObservation,
) -> dict[str, Any]:
    """Return a committable, sanitized description of one observation."""
    return {
        "job_id": observation.job_id,
        "requested_url": sanitize_url(observation.requested_url),
        "landed_url": sanitize_url(observation.landed_url),
        "title": observation.title,
        "apply_surface": observation.apply_surface,
        "apply_target_host": observation.apply_target_host,
        "listing_fields": observation.listing_fields,
        "jsonld_keys": list(observation.jsonld_keys),
        "apply_controls": [
            {
                **control.to_dict(),
                "href": sanitize_url(control.href),
            }
            for control in observation.apply_controls
        ],
        "form_controls": [
            control.to_dict() for control in observation.form_controls
        ],
        "application_questions": [
            control.to_dict() for control in observation.application_questions
        ],
        "iframes": [
            {
                "src": sanitize_url(frame.get("src", "")),
                "title": frame.get("title", ""),
            }
            for frame in observation.iframes
        ],
        "body_excerpt": observation.body_excerpt[:300],
    }


# ============================================================
# Ontology / answer-source integration
# ============================================================


def question_rows(
    observation: IndeedSurfaceObservation,
) -> list[dict[str, Any]]:
    """Map the observed applicant-facing controls to the ontology.

    Every row carries:

    * the compiled-ontology **concept** the question matches and that
      concept's **answer source** (``source_type`` / ``source_key``),
    * the canonical **fact keys** the question resolves to (the fact
      layer used by the resolver), and
    * the **answer mode** it would be answered with.

    Nothing is answered here: the row only says *where* the answer
    would come from. An unmatched question stays ``unresolved`` and is
    therefore never auto-filled.
    """
    from apps.knowledge.answering_policy import classify_answer_mode
    from apps.knowledge.question_mapping import (
        map_question_to_concept,
        map_question_to_facts,
    )

    rows: list[dict[str, Any]] = []
    for control in observation.application_questions:
        label = control.label
        if not label:
            continue
        try:
            fact_keys, mapping_reason = map_question_to_facts(label)
        except Exception:
            fact_keys, mapping_reason = [], "mapping failed"
        try:
            concept, source_type, source_key = map_question_to_concept(label)
        except Exception:
            concept, source_type, source_key = "", "", ""
        try:
            mode, mode_reason = classify_answer_mode(
                label,
                field_kind=control.control_type or control.tag,
                required=control.required,
            )
        except Exception:
            mode, mode_reason = None, "answer-mode classification failed"
        rows.append(
            {
                "job_id": observation.job_id,
                "question": label[:300],
                "control_type": control.control_type or control.tag,
                "required": control.required,
                "canonical_concept": concept,
                "answer_source_type": source_type,
                "answer_source_key": source_key,
                "canonical_fact_keys": list(fact_keys),
                "mapping_reason": mapping_reason,
                "answer_source": list(fact_keys) or ([source_key] if source_key else []),
                "answer_mode": getattr(mode, "value", "") or "",
                "answer_reason": mode_reason,
                "unresolved": not concept and not fact_keys,
            }
        )
    return rows


def provider_coverage(
    observations: list[IndeedSurfaceObservation],
) -> dict[str, Any]:
    """Summarise what is known about Indeed's application surfaces.

    The record is explicit about what was observed and what was *not*
    observed (and why), so a gap is visible instead of silent.
    """
    by_surface: dict[str, list[IndeedSurfaceObservation]] = {}
    for observation in observations:
        by_surface.setdefault(observation.apply_surface, []).append(observation)

    surfaces: dict[str, Any] = {}
    for surface, group in by_surface.items():
        questions = [
            row
            for observation in group
            for row in question_rows(observation)
        ]
        surfaces[surface] = {
            "listings_observed": len(group),
            "example_job_ids": [o.job_id for o in group][:5],
            "apply_target_hosts": sorted(
                {o.apply_target_host for o in group if o.apply_target_host}
            ),
            "application_questions_observed": len(questions),
            "question_coverage": (
                "observed" if questions else "not_observed"
            ),
        }

    native = surfaces.get(SURFACE_NATIVE)
    if native and not native["application_questions_observed"]:
        native["note"] = (
            "Indeed's native apply surface is a separate origin "
            "(smartapply.indeed.com) reached through the apply control. "
            "It is not entered by this repository, so its questions are "
            "not observed."
        )
    external = surfaces.get(SURFACE_EXTERNAL)
    if external and not external["application_questions_observed"]:
        external["note"] = (
            "'Apply on company site' leaves Indeed; the questions live on "
            "the employer's own application form (ATS), which is not "
            "rendered on the Indeed listing page."
        )
    return {
        "provider": "indeed",
        "observations": len(observations),
        "surfaces": surfaces,
        "question_observation_policy": (
            "read-only listing inspection only; the apply route is never "
            "entered and no form is ever submitted"
        ),
    }
