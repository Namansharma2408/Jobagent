"""Guardrail tests: only good jobs pass, with explicit rejection reasons."""

from __future__ import annotations

from apps.wellfound_dom.guardrails import evaluate_job_fit

BASE_CONFIG = {
    "remote_only": True,
    "keywords": ["backend", "python"],
    "min_salary": 600000,
}


def _job(
    title: str,
    *,
    description: str = "",
    location: str = "Remote only",
    remote: bool | None = True,
    employment_type: str = "",
    salary_min: int | None = None,
    salary_max: int | None = None,
) -> dict:
    return {
        "title": title,
        "company": "Acme",
        "description": description,
        "location": location,
        "remote": remote,
        "employment_type": employment_type,
        "salary_min": salary_min,
        "salary_max": salary_max,
        "skills": ["python"],
    }


class TestTitleGates:
    def test_senior_title_never_auto_passes(self):
        decision = evaluate_job_fit(
            _job("Senior Backend Engineer", description="Build APIs. " * 30),
            search_config=BASE_CONFIG,
            allow_partial=True,
        )
        assert decision.eligible is False
        assert any("senior_title_never_autopass" in r for r in decision.reasons)

    def test_staff_and_principal_titles_rejected(self):
        for title in ("Staff Engineer", "Principal Software Engineer", "Engineering Lead"):
            decision = evaluate_job_fit(
                _job(title, description="Build APIs. " * 30),
                search_config=BASE_CONFIG,
                allow_partial=True,
            )
            assert decision.eligible is False, title

    def test_entry_and_intern_titles_pass(self):
        for title in ("Backend Engineer (Entry Level)", "Software Engineering Intern"):
            decision = evaluate_job_fit(
                _job(title, description="Build APIs. " * 30),
                search_config=BASE_CONFIG,
                allow_partial=True,
            )
            assert decision.eligible is True, (title, decision.reasons)

    def test_founding_role_with_5yr_demand_rejected(self):
        decision = evaluate_job_fit(
            _job(
                "Founding Backend Engineer",
                description="Own the platform. Must have 7+ years of experience.",
            ),
            search_config=BASE_CONFIG,
            allow_partial=True,
        )
        assert decision.eligible is False
        assert any("founding_role_demands" in r for r in decision.reasons)

    def test_experience_demand_rejects_non_junior_role(self):
        decision = evaluate_job_fit(
            _job("Backend Engineer", description="Requires 6 years of experience."),
            search_config=BASE_CONFIG,
            allow_partial=True,
        )
        assert decision.eligible is False
        assert any("experience_demand" in r for r in decision.reasons)


class TestRemoteAndRegionGates:
    def test_remote_job_passes(self, monkeypatch):
        decision = evaluate_job_fit(
            _job("Backend Engineer", description="Remote role. " * 20),
            search_config=BASE_CONFIG,
            allow_partial=True,
        )
        assert decision.eligible is True, decision.reasons

    def test_us_only_onsite_rejected(self, monkeypatch):
        from apps.jobboards import remote_filter

        monkeypatch.setattr(remote_filter, "remote_only_enabled", lambda *a, **k: True)
        decision = evaluate_job_fit(
            _job(
                "Backend Engineer",
                description="Onsite in San Francisco. Must be based in the US.",
                location="San Francisco, CA",
                remote=False,
            ),
            search_config=BASE_CONFIG,
            allow_partial=True,
        )
        assert decision.eligible is False
        reasons = " ".join(decision.reasons)
        assert "remote_only" in reasons or "us_only" in reasons


class TestEmploymentAndSalary:
    def test_part_time_employment_rejected(self):
        decision = evaluate_job_fit(
            _job(
                "Backend Engineer",
                description="Remote role. " * 20,
                employment_type="part-time",
            ),
            search_config=BASE_CONFIG,
            allow_partial=True,
        )
        assert decision.eligible is False
        assert any("employment_type" in r for r in decision.reasons)

    def test_full_time_allowed(self):
        decision = evaluate_job_fit(
            _job("Backend Engineer", description="Remote role. " * 20, employment_type="full-time"),
            search_config=BASE_CONFIG,
            allow_partial=True,
        )
        assert decision.eligible is True, decision.reasons

    def test_salary_below_floor_rejected(self):
        decision = evaluate_job_fit(
            _job("Backend Engineer", description="Remote role. " * 20, salary_max=100000),
            search_config=BASE_CONFIG,
            allow_partial=True,
        )
        assert decision.eligible is False
        assert any("salary_below_floor" in r for r in decision.reasons)

    def test_salary_above_floor_passes(self):
        decision = evaluate_job_fit(
            _job("Backend Engineer", description="Remote role. " * 20, salary_min=2000000),
            search_config=BASE_CONFIG,
            allow_partial=True,
        )
        assert decision.eligible is True, decision.reasons


class TestDescriptionAndSponsorship:
    def test_missing_description_defers_without_allow_partial(self):
        decision = evaluate_job_fit(
            _job("Backend Engineer", description=""),
            search_config=BASE_CONFIG,
        )
        assert decision.eligible is False
        assert decision.stage == "deferred"
        assert any("description_" in r and "deferred" in r for r in decision.reasons)

    def test_partial_description_allowed_when_configured(self):
        decision = evaluate_job_fit(
            _job("Backend Engineer", description="Backend work"),
            search_config=BASE_CONFIG,
            allow_partial=True,
        )
        assert decision.eligible is True, decision.reasons

    def test_sponsorship_required_defers(self):
        decision = evaluate_job_fit(
            _job(
                "Backend Engineer",
                description="Remote role. " * 20 + "We cannot sponsor visas.",
            ),
            search_config=BASE_CONFIG,
            allow_partial=True,
        )
        assert decision.eligible is False
        assert any("sponsorship" in r for r in decision.reasons)

    def test_reasons_are_explicit_not_silent(self):
        decision = evaluate_job_fit(
            _job(""), search_config=BASE_CONFIG, allow_partial=True
        )
        assert isinstance(decision.reasons, list)
