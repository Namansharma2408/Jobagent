"""Tests for Indeed application-surface observation and classification.

The committed fixture contains sanitized, read-only listing observations.
These tests verify conservative Smart Apply eligibility, application-question
filtering, ontology integration, and explicit coverage reporting.

No browser is launched and no application is submitted by these tests.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from apps.jobboards.boards.indeed_surface import (  # noqa: E402
    SURFACE_EXTERNAL,
    SURFACE_NATIVE,
    SURFACE_UNKNOWN,
    ApplyControl,
    FormControl,
    IndeedSurfaceObservation,
    provider_coverage,
    question_rows,
    sanitize_url,
)

FIXTURE = REPO / "tests" / "fixtures" / "indeed_application_surface.json"


# ---------------------------------------------------------------------
# Fixture helpers
# ---------------------------------------------------------------------


def _observations() -> list[IndeedSurfaceObservation]:
    """Rebuild observations from the sanitized fixture."""
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    result: list[IndeedSurfaceObservation] = []

    for entry in data["observations"]:
        result.append(
            IndeedSurfaceObservation(
                job_id=entry["job_id"],
                requested_url=entry["requested_url"],
                landed_url=entry["landed_url"],
                title=entry["title"],
                listing_fields=entry.get("listing_fields", {}),
                jsonld_keys=entry.get("jsonld_keys", []),
                apply_controls=[
                    ApplyControl(
                        selector=item.get("selector", ""),
                        text=item.get("text", ""),
                        href=item.get("href", ""),
                        aria_label=item.get("aria_label", ""),
                        testid=item.get("testid", ""),
                    )
                    for item in entry.get("apply_controls", [])
                ],
                form_controls=[
                    FormControl(
                        tag=item.get("tag", ""),
                        control_type=item.get("control_type", ""),
                        name=item.get("name", ""),
                        element_id=item.get("element_id", ""),
                        placeholder=item.get("placeholder", ""),
                        aria_label=item.get("aria_label", ""),
                        required=bool(item.get("required")),
                        sensitive=bool(item.get("sensitive")),
                    )
                    for item in entry.get("form_controls", [])
                ],
                iframes=entry.get("iframes", []),
                body_excerpt=entry.get("body_excerpt", ""),
            )
        )

    return result


def _surface_with_apply_control(
    *,
    text: str = "",
    href: str = "",
    aria_label: str = "",
    listing_fields: dict | None = None,
    body_excerpt: str = "",
) -> IndeedSurfaceObservation:
    """Build a small observation for isolated route-classification tests."""
    return IndeedSurfaceObservation(
        job_id="surface-regression",
        requested_url="https://www.indeed.com/viewjob?jk=fixture",
        landed_url="https://www.indeed.com/viewjob?jk=fixture",
        title="Regression fixture",
        listing_fields=listing_fields or {},
        apply_controls=[
            ApplyControl(
                selector="text:apply",
                text=text,
                href=href,
                aria_label=aria_label,
            )
        ],
        body_excerpt=body_excerpt,
    )


def _observation_with(
    questions: list[tuple[str, str, bool]],
) -> IndeedSurfaceObservation:
    """Build an observation containing applicant-facing question controls."""
    return IndeedSurfaceObservation(
        job_id="fixture-question",
        requested_url="https://www.indeed.com/viewjob?jk=fixture",
        landed_url="https://www.indeed.com/viewjob?jk=fixture",
        title="Question fixture",
        form_controls=[
            FormControl(
                tag="input",
                control_type=control_type,
                name="",
                element_id="",
                placeholder="",
                aria_label=label,
                required=required,
            )
            for label, control_type, required in questions
        ],
    )


# ---------------------------------------------------------------------
# Fixture integrity
# ---------------------------------------------------------------------


def test_fixture_exists_and_has_observations():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))

    assert data["observations"], "the fixture must carry live observations"
    assert len(data["observations"]) >= 4


def test_fixture_carries_no_visitor_or_session_tokens():
    text = FIXTURE.read_text(encoding="utf-8")

    for token in (
        "iaUid=",
        "iauid=1",
        "vjtk=",
        "mvj=",
        "indeedApplyableJobId=f8a9533c",
        "1k5autd",
        "cookie",
        "Authorization",
    ):
        assert token not in text, (
            f"the fixture must not contain {token!r}"
        )


def test_fixture_records_the_read_only_method():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))

    assert "NEVER clicked" in data["method"]
    assert "no form is submitted" in data["method"]


def test_sanitize_url_removes_sensitive_parameters():
    url = (
        "https://www.indeed.com/viewjob"
        "?jk=fixture&vjtk=secret-token&iaUid=secret-user"
    )

    sanitized = sanitize_url(url)

    assert "secret-token" not in sanitized
    assert "secret-user" not in sanitized
    assert "jk=fixture" in sanitized


# ---------------------------------------------------------------------
# Existing fixture surface classification
# ---------------------------------------------------------------------


def test_one_native_and_three_external_surfaces_were_observed():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    surfaces = [
        entry["apply_surface"]
        for entry in data["observations"]
    ]

    assert surfaces.count(SURFACE_NATIVE) == 1
    assert surfaces.count(SURFACE_EXTERNAL) == 3


def test_native_surface_points_at_a_separate_origin():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    native = [
        entry
        for entry in data["observations"]
        if entry["apply_surface"] == SURFACE_NATIVE
    ]

    assert native

    for entry in native:
        assert entry["apply_target_host"] == "smartapply.indeed.com"
        assert entry["listing_fields"].get("directApply") is True
        assert entry["apply_controls"], (
            "the native apply control was observed"
        )


def test_external_surface_has_no_target_url_in_the_dom():
    """'Apply on company site' can leave the target absent from the DOM."""
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    external = [
        entry
        for entry in data["observations"]
        if entry["apply_surface"] == SURFACE_EXTERNAL
    ]

    assert external

    for entry in external:
        assert entry["apply_target_host"] == ""
        assert entry["listing_fields"].get("directApply") is False


# ---------------------------------------------------------------------
# Smart Apply route-classification regression tests
# ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "href"),
    [
        (
            "Apply on company site",
            (
                "https://www.indeed.com/onboarding"
                "?continue=%2Fthirdpartysignin"
            ),
        ),
        (
            "Apply via company",
            "https://careers.example.com/jobs/123",
        ),
    ],
)
def test_company_site_apply_is_external(text, href):
    observation = _surface_with_apply_control(
        text=text,
        href=href,
    )

    assert observation.apply_surface == SURFACE_EXTERNAL


@pytest.mark.parametrize(
    "href",
    [
        (
            "https://www.indeed.com/onboarding"
            "?continue=%2Fthirdpartysignin"
        ),
        "https://www.indeed.com/thirdpartysignin?jk=fixture",
        "https://indeed.com/auth/login",
        "https://www.indeed.com/login",
    ],
)
def test_indeed_intermediary_routes_are_not_native(href):
    observation = _surface_with_apply_control(
        text="Apply now",
        href=href,
        listing_fields={"directApply": True},
    )

    # An intermediary route must not qualify, even if listing metadata
    # suggests direct application support.
    assert observation.apply_surface == SURFACE_UNKNOWN


def test_generic_apply_now_without_route_evidence_is_unknown():
    observation = _surface_with_apply_control(
        text="Apply now",
    )

    assert observation.apply_surface == SURFACE_UNKNOWN


def test_missing_apply_metadata_is_unknown():
    observation = IndeedSurfaceObservation(
        job_id="unknown-route",
        requested_url="https://www.indeed.com/viewjob?jk=fixture",
        landed_url="https://www.indeed.com/viewjob?jk=fixture",
        title="Unknown route",
    )

    assert observation.apply_surface == SURFACE_UNKNOWN


def test_explicit_smartapply_origin_is_native():
    observation = _surface_with_apply_control(
        text="Apply now",
        href=(
            "https://smartapply.indeed.com/"
            "beta/indeedapply/form"
        ),
    )

    assert observation.apply_surface == SURFACE_NATIVE


def test_explicit_indeed_apply_label_is_native_without_intermediary():
    observation = _surface_with_apply_control(
        text="Indeed Apply",
    )

    assert observation.apply_surface == SURFACE_NATIVE


def test_easy_apply_label_is_native_without_intermediary():
    observation = _surface_with_apply_control(
        text="Easy Apply",
    )

    assert observation.apply_surface == SURFACE_NATIVE


def test_direct_apply_metadata_requires_an_apply_control():
    observation = IndeedSurfaceObservation(
        job_id="direct-apply-no-control",
        requested_url="https://www.indeed.com/viewjob?jk=fixture",
        landed_url="https://www.indeed.com/viewjob?jk=fixture",
        title="No apply control",
        listing_fields={"directApply": True},
    )

    assert observation.apply_surface == SURFACE_UNKNOWN


def test_company_site_label_overrides_smartapply_url():
    observation = _surface_with_apply_control(
        text="Apply on company site",
        href=(
            "https://smartapply.indeed.com/"
            "beta/indeedapply/form"
        ),
    )

    # Explicit external intent takes precedence over the URL.
    assert observation.apply_surface == SURFACE_EXTERNAL


def test_company_site_text_in_body_is_external():
    observation = _surface_with_apply_control(
        text="Apply now",
        body_excerpt="Apply on company site",
    )

    assert observation.apply_surface == SURFACE_EXTERNAL


def test_non_indeed_destination_is_external():
    observation = _surface_with_apply_control(
        text="Apply now",
        href="https://careers.example.com/jobs/123",
    )

    assert observation.apply_surface == SURFACE_EXTERNAL


# ---------------------------------------------------------------------
# Application-question detection
# ---------------------------------------------------------------------


def test_listing_pages_carry_no_application_questions():
    """Applicant questions are not present on the listing surface."""
    for observation in _observations():
        assert observation.application_questions == []

        # Only Indeed's own search inputs are rendered in the fixture.
        assert len(observation.form_controls) == 2
        labels = {
            control.label.lower()
            for control in observation.form_controls
        }
        assert labels == {"what", "where"}


def test_a_site_search_input_is_not_counted_as_an_application_question():
    """Indeed's search inputs are not applicant-facing questions."""
    observation = IndeedSurfaceObservation(
        job_id="fixture",
        requested_url="https://www.indeed.com/viewjob?jk=fixture",
        landed_url="https://www.indeed.com/viewjob?jk=fixture",
        title="fixture",
        form_controls=[
            FormControl(
                tag="input",
                control_type="text",
                name="",
                element_id="",
                placeholder="Job title, keywords, or company",
                aria_label="What",
                required=False,
            ),
            FormControl(
                tag="input",
                control_type="text",
                name="",
                element_id="",
                placeholder='City, state, zip code, or "remote"',
                aria_label="Where",
                required=False,
            ),
        ],
    )

    assert len(observation.form_controls) == 2
    assert observation.application_questions == []


def test_an_applicant_question_is_not_excluded_as_site_search():
    observation = _observation_with(
        [
            ("What is your full name?", "text", True),
        ]
    )

    assert len(observation.application_questions) == 1
    assert observation.application_questions[0].label == (
        "What is your full name?"
    )


# ---------------------------------------------------------------------
# Ontology / answer-source integration
# ---------------------------------------------------------------------


def test_observed_question_maps_to_question_row():
    observation = _observation_with(
        [
            ("What is your full name?", "text", True),
        ]
    )

    rows = question_rows(observation)

    assert len(rows) == 1

    row = rows[0]
    assert row["job_id"] == "fixture-question"
    assert row["question"] == "What is your full name?"
    assert row["required"] is True
    assert "canonical_concept" in row
    assert "answer_source_type" in row
    assert "answer_source_key" in row
    assert "canonical_fact_keys" in row
    assert "answer_mode" in row
    assert "unresolved" in row


def test_question_row_does_not_contain_an_applicant_answer():
    observation = _observation_with(
        [
            ("What is your full name?", "text", True),
        ]
    )

    rows = question_rows(observation)

    assert len(rows) == 1
    assert "answer" not in rows[0]
    assert "applicant_answer" not in rows[0]


def test_unmatched_question_is_reported_as_unresolved():
    observation = _observation_with(
        [
            (
                "What is the secret code for this fictional job?",
                "text",
                True,
            ),
        ]
    )

    rows = question_rows(observation)

    assert len(rows) == 1
    if rows[0]["canonical_concept"] or rows[0]["canonical_fact_keys"]:
        # The ontology may acquire a mapping in the future. If so, the
        # question is no longer unresolved and this remains valid.
        assert rows[0]["unresolved"] is False
    else:
        assert rows[0]["unresolved"] is True


# ---------------------------------------------------------------------
# Provider coverage reporting
# ---------------------------------------------------------------------


def test_coverage_reports_unobserved_native_application_questions():
    coverage = provider_coverage(_observations())

    assert coverage["provider"] == "indeed"
    assert coverage["observations"] == 4

    native = coverage["surfaces"][SURFACE_NATIVE]

    assert native["application_questions_observed"] == 0
    assert native["question_coverage"] == "not_observed"
    assert "not observed" in native["note"].lower()


def test_coverage_reports_unobserved_external_application_questions():
    coverage = provider_coverage(_observations())

    external = coverage["surfaces"][SURFACE_EXTERNAL]

    assert external["application_questions_observed"] == 0
    assert external["question_coverage"] == "not_observed"
    assert "employer" in external["note"].lower()


def test_coverage_explains_read_only_observation_policy():
    coverage = provider_coverage(_observations())

    policy = coverage["question_observation_policy"].lower()

    assert "read-only" in policy
    assert "never" in policy
    assert "no form is ever submitted" in policy


def test_coverage_counts_observations_by_surface():
    coverage = provider_coverage(_observations())

    assert (
        coverage["surfaces"][SURFACE_NATIVE]["listings_observed"] == 1
    )
    assert (
        coverage["surfaces"][SURFACE_EXTERNAL]["listings_observed"] == 3
    )