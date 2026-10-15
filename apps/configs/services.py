"""Configuration services for JobAgent.

Django database is the single source of truth for runtime configuration.
Legacy JSON configuration is only used for migration.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from django.conf import settings

from apps.applications.services import _run_db_operation
from apps.notifications.models import PendingUserQuestion

from .models import CareerPage, JobAgentConfig, SearchKeyword


CONFIG_DIR = Path(settings.BASE_DIR) / "config"


class ConfigurationError(Exception):
    """Raised when JobAgent configuration is invalid."""


def get_jobagent_config() -> JobAgentConfig:
    """Return the singleton JobAgent configuration."""
    return JobAgentConfig.get_config()


def get_search_config() -> dict[str, Any]:
    """Return the database configuration in the format expected by the runner."""
    config = get_jobagent_config()
    return config.to_search_config_dict()


def get_enabled_keywords() -> list[str]:
    """Return enabled keywords ordered by priority."""
    return list(
        SearchKeyword.objects.filter(enabled=True)
        .order_by("-priority", "keyword")
        .values_list("keyword", flat=True)
    )


def get_career_pages() -> list[str]:
    """Return enabled career page URLs."""
    return list(
        CareerPage.objects.filter(enabled=True)
        .order_by("-created_at")
        .values_list("url", flat=True)
    )


def get_career_pages_with_comments() -> list[dict[str, Any]]:
    """Return enabled career pages with their comments."""
    return list(
        CareerPage.objects.filter(enabled=True)
        .order_by("-created_at")
        .values("url", "comment")
    )


def record_keyword_result(
    keyword: str,
    new_jobs: int = 0,
    duplicate_jobs: int = 0,
) -> None:
    """Update search statistics for a keyword."""

    def _update():
        kw, _ = SearchKeyword.objects.get_or_create(
            keyword=keyword,
            defaults={
                "enabled": True,
                "priority": 0,
            },
        )

        kw.times_used += 1
        kw.new_jobs_found += new_jobs
        kw.duplicate_jobs_found += duplicate_jobs

        kw.save(
            update_fields=[
                "times_used",
                "new_jobs_found",
                "duplicate_jobs_found",
                "updated_at",
            ]
        )

    _run_db_operation(_update)
    
def validate_search_config(config: dict[str, Any]) -> None:
    """Validate and normalize runtime JobAgent configuration."""

    # Required search fields
    keywords = config.get("keywords", [])

    if not keywords:
        raise ConfigurationError(
            "At least one search keyword is required."
        )

    location = config.get("location")
    locations = config.get("locations")
    if locations is None:
        locations = [location] if location else []
    if not isinstance(locations, list) or any(
        not isinstance(value, str) or not value.strip()
        for value in locations
    ):
        raise ConfigurationError("locations must be a list of non-empty strings.")
    locations = list(dict.fromkeys(value.strip() for value in locations))
    if not locations:
        raise ConfigurationError(
            "At least one search location is required."
        )
    config["locations"] = locations
    # Keep older board adapters working; the matrix-aware LinkedIn path
    # consumes locations directly.
    config["location"] = location.strip() if isinstance(location, str) and location.strip() else locations[0]

    # ------------------------------------------------------------
    # Job types
    # ------------------------------------------------------------

    valid_job_types = {
        "full_time",
        "part_time",
        "contract",
        "temporary",
        "internship",
        "volunteer",
        "other",
    }

    job_type_aliases = {
        "full-time": "full_time",
        "full time": "full_time",
        "part-time": "part_time",
        "part time": "part_time",
        "contract": "contract",
        "temporary": "temporary",
        "internship": "internship",
        "volunteer": "volunteer",
        "other": "other",
    }

    job_types = config.get(
        "job_types",
        config.get("job_types", []),
    )

    normalized_job_types = []

    for value in job_types:
        normalized = job_type_aliases.get(
            str(value).strip().lower(),
            str(value).strip().lower(),
        )

        if normalized not in valid_job_types:
            raise ConfigurationError(
                f"Invalid job_types: {value!r}. "
                f"Valid values: {sorted(valid_job_types)}"
            )

        normalized_job_types.append(normalized)

    config["job_types"] = normalized_job_types

    # ------------------------------------------------------------
    # Numeric validation
    # ------------------------------------------------------------

    for field in [
        "max_pages_per_keyword",
        "max_search_combinations_per_run",
        "max_applications_per_run",
        "max_applications_per_day",
        "max_applications_per_company",
        "max_jobs_per_company",
        "max_jobs_to_discover",
        "target_confirmed_applications",
        "max_attempts_per_run",
        "max_agent_steps_per_job",
    ]:
        value = config.get(field)

        if value is not None and (
            isinstance(value, bool)
            or not isinstance(value, int)
        ):
            raise ConfigurationError(
                f"{field} must be an integer."
            )

        if value is not None and value < 0:
            raise ConfigurationError(
                f"{field} cannot be negative."
            )

    # ------------------------------------------------------------
    # Salary
    # ------------------------------------------------------------

    min_salary = config.get("min_salary")

    if min_salary is not None and (
        isinstance(min_salary, bool)
        or not isinstance(min_salary, (int, float))
    ):
        raise ConfigurationError(
            "min_salary must be a number."
        )

    if min_salary is not None and min_salary < 0:
        raise ConfigurationError(
            "min_salary cannot be negative."
        )

    # ------------------------------------------------------------
    # Boolean validation
    # ------------------------------------------------------------

    for field in [
        "easy_apply_only",
        "allow_external_applications",
        "auto_submit",
        "prioritize_easy_apply",
        "skip_processed_jobs",
        "only_unseen_jobs",
        "telegram_enabled",
        "pause_on_unresolved_question",
        "use_telegram_hitl",
        "allow_ai_generated_answers",
        "use_knowledge_base_answers",
        "remote_only",
    ]:
        value = config.get(field)

        if value is not None and not isinstance(value, bool):
            raise ConfigurationError(
                f"{field} must be a boolean."
            )
            

def load_legacy_search_config() -> dict[str, Any]:
    """Load the old JSON config.

    This exists only for migration/backward compatibility.
    Runtime code should use get_search_config().
    """
    path = CONFIG_DIR / "search_config.json"

    if not path.exists():
        raise ConfigurationError(
            f"Legacy configuration file not found: {path}"
        )

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        raise ConfigurationError(
            f"Invalid JSON in {path}: {exc}"
        ) from exc

    if not isinstance(data, dict):
        raise ConfigurationError("Legacy search configuration must be a JSON object.")

    return data


def migrate_from_json() -> JobAgentConfig:
    """Migrate legacy JSON configuration into Django models."""

    data = load_legacy_search_config()

    config = JobAgentConfig.get_config()

    config.keywords = data.get("keywords", [])
    config.location = data.get("location", "India")
    config.locations = data.get("locations") or [config.location]

    config.job_types = data.get(
        "job_types",
        data.get("job_type", []),
    )

    config.min_salary = data.get("min_salary", 600000)
    config.easy_apply_only = data.get("easy_apply_only", True)
    config.allow_external_applications = data.get(
        "allow_external_applications",
        False,
    )

    config.experience_levels = data.get("experience_levels", [])
    config.date_posted = data.get("date_posted", "week") or ""
    config.workplace_types = data.get("workplace_types", [])
    config.industries = data.get("industries", [])

    config.max_pages_per_keyword = data.get(
        "max_pages_per_keyword",
        1,
    )
    config.max_search_combinations_per_run = data.get(
        "max_search_combinations_per_run",
        40,
    )
    config.max_jobs_per_company = data.get(
        "max_jobs_per_company",
        3,
    )
    config.max_jobs_to_discover = data.get(
        "max_jobs_to_discover",
        200,
    )
    config.prioritize_easy_apply = data.get(
        "prioritize_easy_apply",
        True,
    )
    config.skip_processed_jobs = data.get(
        "skip_processed_jobs",
        True,
    )
    config.only_unseen_jobs = data.get(
        "only_unseen_jobs",
        True,
    )

    config.auto_submit = data.get("auto_submit", True)
    config.max_applications_per_run = data.get(
        "max_applications_per_run",
        10,
    )
    config.max_applications_per_day = data.get(
        "max_applications_per_day",
        50,
    )
    config.max_applications_per_company = data.get(
        "max_applications_per_company",
        3,
    )
    config.target_confirmed_applications = data.get(
        "target_confirmed_applications",
        10,
    )
    config.max_attempts_per_run = data.get(
        "max_attempts_per_run",
        15,
    )

    config.telegram_enabled = data.get(
        "telegram_enabled",
        True,
    )
    config.pause_on_unresolved_question = data.get(
        "pause_on_unresolved_question",
        True,
    )
    config.use_telegram_hitl = data.get(
        "use_telegram_hitl",
        True,
    )
    config.allow_ai_generated_answers = data.get(
        "allow_ai_generated_answers",
        True,
    )
    config.use_knowledge_base_answers = data.get(
        "use_knowledge_base_answers",
        True,
    )
    config.max_agent_steps_per_job = data.get(
        "max_agent_steps_per_job",
        20,
    )
    config.remote_only = data.get(
        "remote_only",
        True,
    )

    config.save()

    # Synchronize keyword records.
    keywords = data.get("keywords", [])

    if isinstance(keywords, list):
        valid_keywords = []

        for index, keyword in enumerate(keywords):
            if not isinstance(keyword, str):
                continue

            keyword = keyword.strip()

            if not keyword:
                continue

            valid_keywords.append(keyword)

            SearchKeyword.objects.update_or_create(
                keyword=keyword,
                defaults={
                    "enabled": True,
                    "priority": len(keywords) - index,
                },
            )

        # Disable old keywords that are no longer present in JSON.
        SearchKeyword.objects.exclude(
            keyword__in=valid_keywords
        ).update(enabled=False)

    return config

def get_pending_user_question(
    application_id: int,
    question_token: str,
) -> PendingUserQuestion | None:
    return _run_db_operation(
        lambda: PendingUserQuestion.objects.filter(
            application_id=application_id,
            question_token=question_token,
            status=PendingUserQuestion.Status.PENDING,
        ).first()
    )
