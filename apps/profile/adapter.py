"""Adapter: reconstruct legacy profile-dict views from canonical DB facts.

Transitional helper so call sites that still pass ``profile: dict`` around
resolve the same canonical values. New code should call the fact service
directly. No hardcoded paths; uses Django settings database.
"""

from __future__ import annotations

from typing import Any

REVERSE_MAP: dict[str, list[str]] = {
    "personal.first_name": ["first_name"],
    "personal.last_name": ["last_name"],
    "identity.full_name": ["name"],
    "contact.email": ["email"],
    "contact.phone": ["phone"],
    "contact.phone_country_code": ["phone_country_code"],
    "contact.linkedin": ["linkedin"],
    "contact.github": ["github"],
    "contact.portfolio": ["portfolio"],
    "contact.resume_path": ["resume_path"],
    "location.current_city": ["current_city"],
    "location.current_state": ["current_state"],
    "location.current_country": ["current_country", "location"],
    "education.degree": ["degree"],
    "education.university": ["university"],
    "education.graduation_year": ["graduation_year"],
    "education.cgpa": ["cgpa"],
    "experience.total_years": ["experience_years"],
    "employment.current_role": ["current_role"],
    "employment.current_company": ["current_company"],
    "authorization.work_authorized": ["work_authorized"],
    "authorization.sponsorship_required": ["sponsorship_required"],
    "availability.notice_period_days": ["notice_period_days"],
    "availability.serving_notice_period": ["serving_notice_period"],
    "preferences.remote_work": ["remote_work"],
    "sourcing.job_source": ["job_source"],
    "sourcing.referral_source": ["referral_source"],
}


def profile_dict_from_db(applicant_id: str = "default") -> dict[str, Any]:
    from apps.profile.models import ApplicantFact

    out: dict[str, Any] = {}
    for f in ApplicantFact.objects.filter(applicant_id=applicant_id, status="active"):
        for legacy in REVERSE_MAP.get(f.canonical_key, []):
            out.setdefault(legacy, f.python_value())
    return out


def overlay_canonical(profile: dict[str, Any], applicant_id: str = "default") -> dict[str, Any]:
    """Return profile dict with canonical DB values winning over file values."""
    try:
        db_vals = profile_dict_from_db(applicant_id)
    except Exception:
        return profile
    return {**profile, **db_vals}
