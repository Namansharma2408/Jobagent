"""Safe import/reconcile of file facts into canonical DB facts.

Modes: audit (read-only scan), dry_run (preview, no writes), apply
(transactional, idempotent), verify (row counts + coverage + spot checks).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from django.db import transaction

from .aliases import PROFILE_KEY_MAP, canonicalize
from .models import ApplicantFact, FactConflict
from .services import DEFAULT_APPLICANT, get_fact, set_fact
from .validation import FactValidationError, validate_value

SECRET_KEYS = {"generated_credentials", "password", "secret", "token", "api_key"}

# profile.json key -> (value_type, provenance, confidence)
PROFILE_TYPES: dict[str, str] = {
    "first_name": "string", "last_name": "string", "name": "string",
    "email": "email", "phone": "phone", "phone_country_code": "string",
    "linkedin": "url", "github": "url", "resume_link": "url",
    "current_city": "string", "current_state": "string", "current_country": "string",
    "location": "string", "nationality": "string", "citizenship": "string",
    "permanent_address": "string", "permanent_city": "string",
    "permanent_state": "string", "permanent_country": "string",
    "birth_city": "string", "birth_state": "string", "birth_country": "string",
    "timezone": "string", "date_of_birth": "date", "dob": "date", "language": "string",
    "degree": "string", "field_of_study": "string", "education": "string",
    "university": "string", "university_short": "string", "university_location": "string",
    "graduation_year": "string", "cgpa": "string", "degree_completed": "boolean",
    "experience_years": "integer", "current_role": "string", "current_company": "string",
    "current_role_start": "string", "currently_employed": "boolean",
    "work_authorized": "boolean", "sponsorship_required": "boolean",
    "notice_period_days": "integer", "serving_notice_period": "string",
    "remote_work": "boolean", "onsite_work": "boolean", "hybrid_work": "boolean",
    "willing_to_relocate": "boolean", "willing_to_travel": "boolean",
    "current_ctc": "string", "expected_ctc": "string",
    "confirm_information_accuracy": "boolean", "marketing_communications": "boolean",
    "referral_source": "string", "skills": "list",
}


def _is_secret_key(key: str) -> bool:
    low = key.lower()
    return any(s in low for s in SECRET_KEYS)


def _infer_type(value: Any, declared: str | None) -> str:
    if declared in {"string", "text", "integer", "float", "boolean", "date",
                    "datetime", "url", "email", "phone", "list", "dict", "json"}:
        return declared
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "float"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "dict"
    return "string"


def flatten_profile(profile: dict) -> dict[str, Any]:
    """Flatten nested profile.json into canonical-key candidates."""
    flat: dict[str, Any] = {}
    for k, v in profile.items():
        if _is_secret_key(k):
            continue
        if k in PROFILE_KEY_MAP and not isinstance(v, (dict, list)):
            flat[PROFILE_KEY_MAP[k]] = v
    # nested application_preferences
    ap = profile.get("application_preferences") or {}
    if isinstance(ap, dict):
        if ap.get("job_source"):
            flat["sourcing.job_source"] = ap["job_source"]
        if "requires_sponsorship" in ap and isinstance(ap["requires_sponsorship"], bool):
            flat.setdefault("authorization.sponsorship_required", ap["requires_sponsorship"])
        if "decline_demographic_questions" in ap and isinstance(ap["decline_demographic_questions"], bool):
            flat["declarations.decline_demographic_questions"] = ap["decline_demographic_questions"]
        if "confirm_information_accuracy" in ap and isinstance(ap["confirm_information_accuracy"], bool):
            flat["declarations.confirm_information_accuracy"] = ap["confirm_information_accuracy"]
        if "marketing_communications" in ap and isinstance(ap["marketing_communications"], bool):
            flat["declarations.marketing_communications"] = ap["marketing_communications"]
    legal = profile.get("legal") or {}
    if isinstance(legal, dict):
        if isinstance(legal.get("work_authorized_in_india"), bool):
            flat.setdefault("authorization.work_authorized", legal["work_authorized_in_india"])
    if isinstance(profile.get("skill_experience_years"), dict):
        # Keep dict as-is; numeric strings stay strings (validated on write path
        # by questionnaire; import quarantines ambiguous numerics).
        flat["skills.experience_years"] = dict(profile["skill_experience_years"])
    if isinstance(profile.get("consent_policies"), dict) and profile["consent_policies"]:
        flat["declarations.consent_policies"] = dict(profile["consent_policies"])
    return flat


def _norm(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False)
    except Exception:
        return str(value)


def reconcile_candidates(
    candidates: list[dict], applicant_id: str = DEFAULT_APPLICANT
) -> dict[str, Any]:
    """Compare candidates against DB. No writes. Returns preview report."""
    report: dict[str, Any] = {
        "examined": 0, "new": [], "unchanged": [], "updatable": [],
        "conflicts": [], "aliases": [], "invalid": [], "needs_review": [],
    }
    for cand in candidates:
        raw_key = cand.get("key", "")
        key = canonicalize(raw_key)
        if key != raw_key:
            report["aliases"].append({"from": raw_key, "to": key})
        report["examined"] += 1
        value = cand.get("value")
        declared = cand.get("value_type")
        vtype = _infer_type(value, declared)
        if declared and declared != vtype and declared in {"string", "text"} and vtype in {"list", "dict"}:
            report["invalid"].append({"key": key, "error": f"declared {declared} but value is {vtype}", "source": cand.get("provenance")})
            continue
        # Empty scalar = needs review, never import as verified.
        if value is None or (isinstance(value, str) and value.strip() == ""):
            report["needs_review"].append({"key": key, "reason": "empty/missing; kept unresolved", "source": cand.get("provenance")})
            continue
        try:
            validate_value(value, vtype)
        except FactValidationError as exc:
            report["invalid"].append({"key": key, "error": str(exc), "source": cand.get("provenance")})
            continue
        existing = get_fact(applicant_id, key, cand.get("context", ""))
        if existing is None:
            report["new"].append({"key": key, "value_type": vtype, "provenance": cand.get("provenance")})
        elif _norm(existing.python_value()) == _norm(value):
            report["unchanged"].append({"key": key})
        else:
            from .services import PROVENANCE_PRIORITY

            old_p = PROVENANCE_PRIORITY.get(existing.provenance, 0)
            new_p = PROVENANCE_PRIORITY.get(cand.get("provenance", "unknown"), 0)
            if existing.verification_status == "verified" and new_p < old_p:
                report["conflicts"].append({"key": key, "canonical": existing.python_value(), "candidate": value,
                                            "reason": "verified canonical beats lower-priority import"})
            else:
                report["updatable"].append({"key": key, "from_provenance": existing.provenance, "to_provenance": cand.get("provenance")})
    return report


def load_candidates(profile_path: Path, facts_path: Path, knowledge_path: Path) -> list[dict]:
    candidates: list[dict] = []
    if profile_path.exists():
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        for k, v in flatten_profile(profile).items():
            vtype = PROFILE_TYPES.get(k.rsplit(".", 1)[-1], None)
            if vtype is None:
                vtype = _infer_type(v, None)
            # skill_experience_years dict stays dict
            if k == "skills.experience_years":
                vtype = "dict"
            candidates.append({"key": k, "value": v, "value_type": vtype,
                               "provenance": "verified_profile", "source_reference": "config/profile.json"})
    if facts_path.exists():
        facts = json.loads(facts_path.read_text(encoding="utf-8")).get("facts", {})
        for k, f in facts.items():
            if not isinstance(f, dict):
                continue
            prov = f.get("provenance", {})
            src = prov.get("source", "unknown") if isinstance(prov, dict) else str(prov)
            candidates.append({"key": k, "value": f.get("value"), "value_type": f.get("value_type"),
                               "provenance": src if src != "verified_profile" else "verified_profile",
                               "context": f.get("context", "") or "",
                               "source_reference": f.get("source_reference") or "config/facts.json",
                               "valid_from": f.get("valid_from"), "valid_to": f.get("valid_to")})
    if knowledge_path.exists():
        data = json.loads(knowledge_path.read_text(encoding="utf-8"))
        for k, e in (data.get("answers") or {}).items():
            if not isinstance(e, dict):
                continue
            ans = e.get("answer")
            if ans is None or (isinstance(ans, str) and ans.strip() == ""):
                continue
            if str(e.get("source", "")) == "ollama" and float(e.get("confidence", 0) or 0) < 0.9:
                continue  # AI candidates never become facts silently
            candidates.append({"key": k, "value": ans, "value_type": "string",
                               "provenance": "verified_knowledge" if e.get("source") in {"manual", "user", "profile"} else "knowledge_base",
                               "source_reference": "config/knowledge.json"})
    return candidates


@transaction.atomic
def apply_candidates(candidates: list[dict], applicant_id: str = DEFAULT_APPLICANT, changed_by: str = "import") -> dict[str, Any]:
    outcome: dict[str, Any] = {"created": 0, "updated": 0, "unchanged": 0, "conflicts": 0, "invalid": []}
    for cand in candidates:
        value = cand.get("value")
        if value is None or (isinstance(value, str) and value.strip() == ""):
            continue
        vtype = _infer_type(value, cand.get("value_type"))
        try:
            _, result = set_fact(
                applicant_id=applicant_id, key=cand["key"], value=value, value_type=vtype,
                context=cand.get("context", "") or "", provenance=cand.get("provenance", "import"),
                confidence=1.0 if cand.get("provenance") in {"dashboard", "user", "verified_profile"} else 0.8,
                source_reference=cand.get("source_reference"),
                valid_from=cand.get("valid_from"), valid_to=cand.get("valid_to"),
                changed_by=changed_by, reason=f"import:{cand.get('source_reference', '')}",
            )
        except FactValidationError as exc:
            outcome["invalid"].append({"key": cand.get("key"), "error": str(exc)})
            continue
        if result == "created":
            outcome["created"] += 1
        elif result == "updated":
            outcome["updated"] += 1
        elif result == "conflict_queued":
            outcome["conflicts"] += 1
        else:
            outcome["unchanged"] += 1
    return outcome
