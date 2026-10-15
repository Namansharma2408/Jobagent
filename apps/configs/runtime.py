from __future__ import annotations

from typing import Any

from .models import JobAgentConfig


def get_runtime_config() -> dict[str, Any]:
    """
    Return the canonical JobAgent configuration in the dictionary
    format currently expected by main.py and run_board().
    """

    config = JobAgentConfig.get_config()

    return {
        "keywords": list(config.keywords or []),
        "location": config.location or "",
        "locations": list(getattr(config, "locations", []) or [config.location]),

        "job_types": list(config.job_types or []),
        "min_salary": config.min_salary or 0,

        "easy_apply_only": bool(
            config.easy_apply_only
        ),

        "experience_levels": list(
            config.experience_levels or []
        ),

        "date_posted": (
            config.date_posted
            if config.date_posted
            else None
        ),

        "workplace_types": list(
            config.workplace_types or []
        ),

        "industries": list(
            config.industries or []
        ),

        "max_pages_per_keyword": (
            config.max_pages_per_keyword
        ),

        "max_search_combinations_per_run": (
            getattr(config, "max_search_combinations_per_run", 40)
        ),

        "max_jobs_per_company": (
            config.max_jobs_per_company
        ),

        "max_jobs_to_discover": (
            config.max_jobs_to_discover
        ),

        "target_confirmed_applications": (
            config.target_confirmed_applications
        ),

        "max_attempts_per_run": (
            config.max_attempts_per_run
        ),

        "max_applications_per_run": (
            config.max_applications_per_run
        ),

        "max_applications_per_day": (
            config.max_applications_per_day
        ),

        "max_applications_per_company": (
            config.max_applications_per_company
        ),

        "skip_processed_jobs": bool(
            getattr(config, "skip_processed_jobs", True)
        ),

        "only_unseen_jobs": bool(
            getattr(config, "only_unseen_jobs", True)
        ),

        "auto_submit": bool(
            config.auto_submit
        ),

        "telegram_enabled": bool(
            config.telegram_enabled
        ),

        "pause_on_unresolved_question": bool(
            config.pause_on_unresolved_question
        ),

        "use_telegram_hitl": bool(
            config.use_telegram_hitl
        ),

        "allow_ai_generated_answers": bool(
            config.allow_ai_generated_answers
        ),

        "use_knowledge_base_answers": bool(
            config.use_knowledge_base_answers
        ),

        "max_agent_steps_per_job": (
            config.max_agent_steps_per_job
        ),

        "remote_only": bool(
            config.remote_only
        ),
    }
