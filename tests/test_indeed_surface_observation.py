"""The Indeed application-surface observation (read-only) and its
integration with the ontology / answer-source system.

The committed fixture ``tests/fixtures/indeed_application_surface.json``
holds the sanitized result of four live, read-only inspections
(2026-10-19/20). These tests pin:

* the fixture is sanitized (no visitor/session tokens),
* the observed apply surfaces are classified correctly,
* the listing page carries **no** application questions (they live
  behind the apply control, which this repository never enters),
* an observed question maps to an ontology concept and that concept's
  answer source, and
* the coverage record states the gap explicitly instead of hiding it.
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
    ApplyControl,
    FormControl,
    IndeedSurfaceObservation,
    provider_coverage,
    question_rows,
    sanitize_url,
)

FIXTURE = REPO / "tests" / "fixtures" / "indeed_application_surface.json"


def _observations() -> list[IndeedSurfaceObservation]:
    """Rebuild observations from the sanitized fixture."""
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    result = []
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


# ---------------------------------------------------------------------
# The fixture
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
        assert token not in text, f"the fixture must not contain {token!r}"


def test_fixture_records_the_read_only_method():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert "NEVER clicked" in data["method"]
    assert "no form is submitted" in data["method"]


# ---------------------------------------------------------------------
# Surface classification
# ---------------------------------------------------------------------


def test_one_native_and_three_external_surfaces_were_observed():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    surfaces = [entry["apply_surface"] for entry in data["observations"]]
    assert surfaces.count(SURFACE_NATIVE) == 1
    assert surfaces.count(SURFACE_EXTERNAL) == 3


def test_native_surface_points_at_a_separate_origin():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    native = [
        entry for entry in data["observations"]
        if entry["apply_surface"] == SURFACE_NATIVE
    ]
    assert native
    for entry in native:
        assert entry["apply_target_host"] == "smartapply.indeed.com"
        assert entry["listing_fields"].get("directApply") is True
        assert entry["apply_controls"], "the native apply control was observed"


def test_external_surface_has_no_target_url_in_the_dom():
    """'Apply on company site' leaves Indeed; the target is not in the DOM."""
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    external = [
        entry for entry in data["observations"]
        if entry["apply_surface"] == SURFACE_EXTERNAL
    ]
    assert external
    for entry in external:
        assert entry["apply_target_host"] == ""
        assert entry["listing_fields"].get("directApply") is False


def test_listing_pages_carry_no_application_questions():
    """The application question surface is not rendered on the listing."""
    for observation in _observations():
        assert observation.application_questions == []
        # Only the site's own search inputs are rendered.
        assert len(observation.form_controls) == 2
        labels = {control.label.lower() for control in observation.form_controls}
        assert labels == {"what", "where"}


def test_a_site_search_input_is_not_counted_as_an_application_question():
    """The exclusion is by the observed label *and* by the placeholder."""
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


# ---------------------------------------------------------------------
# Ontology / answer-source integration
# ---------------------------------------------------------------------


def _observation_with(questions: list[tuple[str, str]]) -> IndeedSurfaceObservation:
    return IndeedSurfaceObservation(
        job_id="fixture-question",
        requested_url="https://www.indeed.com/viewjob?jk=fixture",
        landed_url="https://www.indeed.com/viewjob?jk=fixture",
        title="fixture",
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
            for label, control_type, required in (
                (label, control_type, required)
                for label, control_type, required in questions
            )
        ],
    )


def test_observed_questions_map_to_concepts_and_answer_sources():
    observation = _observation_with(
        [
            ("How many years of Python experience do you have?", "text", True),
            ("What is your full name?", "text", True),
            ("Are you legally authorized to work in the United States?", "radio", True),
            ("How soon can you join?", "text", False),
        ]
    )
    rows = question_rows(observation)
    assert len(rows) == 4
    by_question = {row["question"]: row for row in rows}

    skill = by_question["How many years of Python experience do you have?"]
    assert skill["canonical_concept"] == "skill_experience"
    assert skill["answer_source_key"] == "skill_experience_years"
    assert skill["answer_source_type"] == "PROFILE_FIELD"
    assert skill["canonical_fact_keys"] == ["skill.python"]
    assert skill["answer_mode"] in {"AUTO_FILL", "VERIFY"}

    name = by_question["What is your full name?"]
    assert name["canonical_fact_keys"] == ["identity.full_name"]
    assert name["answer_mode"] == "AUTO_FILL"

    authorization = by_question[
        "Are you legally authorized to work in the United States?"
    ]
    assert authorization["canonical_concept"] == "work_authorization"
    assert authorization["answer_source_key"] == "work_authorized"

    start = by_question["How soon can you join?"]
    assert start["canonical_concept"] == "earliest_start_days"


def test_an_unmatched_question_stays_unresolved():
    observation = _observation_with(
        [("Which is your favourite colour of the rainbow?", "text", False)]
    )
    rows = question_rows(observation)
    assert rows
    assert rows[0]["unresolved"] is True
    assert rows[0]["canonical_concept"] == ""
    assert rows[0]["answer_source"] == []


def test_live_observations_produce_no_question_rows():
    """Honest emptiness: nothing was observed, so nothing is claimed."""
    for observation in _observations():
        assert question_rows(observation) == []


def test_provider_coverage_states_the_gap_explicitly():
    coverage = provider_coverage(_observations())
    assert coverage["provider"] == "indeed"
    assert coverage["observations"] == 4
    assert "never" in coverage["question_observation_policy"]
    native = coverage["surfaces"][SURFACE_NATIVE]
    assert native["application_questions_observed"] == 0
    assert native["question_coverage"] == "not_observed"
    assert "not entered" in native["note"]
    external = coverage["surfaces"][SURFACE_EXTERNAL]
    assert external["question_coverage"] == "not_observed"
    assert "employer" in external["note"]


# ---------------------------------------------------------------------
# Sanitization
# ---------------------------------------------------------------------


def test_sanitize_url_redacts_volatile_parameters():
    url = (
        "https://smartapply.indeed.com/beta/indeedapply/"
        "applybyapplyablejobid?indeedApplyableJobId=abc-123"
        "&iaUid=1k5autd83i00k801&pingbackUrl=https%3A%2F%2Fx&spn=0"
    )
    sanitized = sanitize_url(url)
    assert "1k5autd83i00k801" not in sanitized
    assert "abc-123" not in sanitized
    assert "spn=0" in sanitized
    assert "<redacted>" in sanitized


@pytest.mark.parametrize(
    "key",
    ["iauid", "vjtk", "mvj", "indeedapplyablejobid", "pingbackurl", "sessionid"],
)
def test_every_volatile_parameter_is_redacted(key):
    sanitized = sanitize_url(f"https://example.com/x?{key}=secret-value")
    assert "secret-value" not in sanitized
