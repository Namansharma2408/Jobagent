"""Config CRUD: search, ATS, profile, career pages, knowledge base.

Faithful port of the FastAPI ``/api/config/*`` endpoints, including the
unknown-key preservation on PUT, provider whitelists, the
comment-preserving career_pages.txt editor, and knowledge.json
upsert/delete semantics.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods

from apps.core.api import ApiError, api, backup_and_write, body_json, query_str
from apps.core.layout import CONFIG_DIR, VALID_JOB_TYPES

VALID_PROVIDERS = ["greenhouse", "lever", "ashby", "workable"]


def _read_json_config(name: str) -> dict:
    path = CONFIG_DIR / name
    if not path.exists():
        raise ApiError(f"{name} not found", status=404)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ApiError(f"{name} is invalid JSON: {exc}", status=500)


def _write_json_config(name: str, data: dict) -> JsonResponse:
    backup = backup_and_write(
        CONFIG_DIR / name,
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
    )
    return JsonResponse({"saved": True, "file": f"config/{name}", "backup": backup})


# ---- search config ----


@require_GET
@api
def get_search_config(request: HttpRequest) -> JsonResponse:
    from apps.core.layout import AVAILABLE_BOARDS

    cfg = _read_json_config("search_config.json")
    return JsonResponse(
        {
            "config": cfg,
            "available_boards": AVAILABLE_BOARDS,
            "valid_job_types": VALID_JOB_TYPES,
        }
    )


SEARCH_MANAGED_KEYS = [
    "keywords",
    "location",
    "locations",
    "job_types",
    "min_salary",
    "easy_apply_only",
    "allow_external_applications",
    "auto_submit",
    "max_applications_per_run",
    "max_pages_per_keyword",
    "max_search_combinations_per_run",
    "max_agent_steps_per_job",
    "skip_processed_jobs",
    "only_unseen_jobs",
]


@csrf_exempt
@require_http_methods(["PUT"])
@api
def put_search_config(request: HttpRequest) -> JsonResponse:
    payload = body_json(request)
    if not isinstance(payload, dict):
        raise ApiError("request body must be a JSON object", status=400)

    current = _read_json_config("search_config.json")

    keywords = payload.get("keywords")
    if not isinstance(keywords, list) or not keywords:
        raise ApiError("keywords cannot be empty", status=400)
    location = payload.get("location")
    if not isinstance(location, str):
        raise ApiError("location is required", status=400)
    locations = payload.get(
        "locations",
        current.get("locations") or [location],
    )
    if not isinstance(locations, list) or any(
        not isinstance(value, str) or not value.strip()
        for value in locations
    ):
        raise ApiError("locations must be a list of non-empty strings", status=400)
    locations = list(dict.fromkeys(value.strip() for value in locations)) or [location]

    data: dict = {
        "keywords": keywords,
        "location": location,
        "locations": locations,
        "job_types": payload.get("job_types") or [],
        "min_salary": payload.get("min_salary", 0),
        "easy_apply_only": payload.get("easy_apply_only", True),
        "allow_external_applications": payload.get("allow_external_applications", False),
        "auto_submit": payload.get("auto_submit", True),
        "max_applications_per_run": payload.get("max_applications_per_run", 5),
        "max_pages_per_keyword": payload.get("max_pages_per_keyword", 3),
        "max_search_combinations_per_run": payload.get(
            "max_search_combinations_per_run",
            current.get("max_search_combinations_per_run", 40),
        ),
        "max_agent_steps_per_job": payload.get("max_agent_steps_per_job", 15),
    }
    # preserve keys we don't manage from the UI
    for key, value in current.items():
        if key not in data and key not in {
            "max_outreach_per_run",
            "outreach_role",
            "outreach_companies",
        }:
            data[key] = value

    max_outreach = payload.get("max_outreach_per_run")
    if max_outreach is not None:
        data["max_outreach_per_run"] = max_outreach
    outreach_role = payload.get("outreach_role")
    if outreach_role is not None:
        data["outreach_role"] = outreach_role
    outreach_companies = payload.get("outreach_companies")
    if outreach_companies is not None:
        data["outreach_companies"] = outreach_companies

    return _write_json_config("search_config.json", data)


# ---- ATS config ----


@require_GET
@api
def get_ats_config(request: HttpRequest) -> JsonResponse:
    return JsonResponse(
        {
            "config": _read_json_config("ats_config.json"),
            "valid_providers": VALID_PROVIDERS,
        }
    )


@csrf_exempt
@require_http_methods(["PUT"])
@api
def put_ats_config(request: HttpRequest) -> JsonResponse:
    payload = body_json(request)
    if not isinstance(payload, dict):
        raise ApiError("request body must be a JSON object", status=400)
    current = _read_json_config("ats_config.json")
    merged = {**current, **payload}
    providers = merged.get("enabled_providers", [])
    bad = [p for p in providers if p not in VALID_PROVIDERS]
    if bad:
        raise ApiError(f"unknown providers: {bad}", status=400)
    return _write_json_config("ats_config.json", merged)


# ---- profile ----


@require_GET
@api
def get_profile(request: HttpRequest) -> JsonResponse:
    data = _read_json_config("profile.json")
    # Database-first read-back: canonical DB values overlay the legacy file
    # so dashboard edits are immediately visible to the application.
    try:
        from apps.profile.models import ApplicantFact

        overlay = {}
        for f in ApplicantFact.objects.filter(applicant_id="default", status="active"):
            overlay[f.canonical_key] = f.python_value()
        if overlay:
            data = {**data, "_canonical_overlay": overlay}
    except Exception:
        pass
    return JsonResponse({"config": data})


def _sync_profile_to_canonical(payload: dict) -> dict:
    """Dual-write dashboard profile edits into canonical DB facts."""
    summary: dict = {"written": 0, "skipped": [], "errors": []}
    try:
        from apps.profile.importer import PROFILE_TYPES, flatten_profile
        from apps.profile.services import set_fact
        from apps.profile.validation import FactValidationError
    except Exception as exc:
        return {"written": 0, "skipped": [], "errors": [str(exc)]}
    try:
        flat = flatten_profile(payload)
    except Exception as exc:
        return {"written": 0, "skipped": [], "errors": [str(exc)]}
    for key, value in flat.items():
        if value is None or (isinstance(value, str) and value.strip() == ""):
            summary["skipped"].append(key)
            continue
        short = key.rsplit(".", 1)[-1]
        # Full-key exact types first (avoids short-name collisions such as
        # skills.experience_years dict vs experience.total_years integer).
        if key == "skills.experience_years":
            vtype = "dict"
        elif key == "skills.list":
            vtype = "list"
        elif key == "declarations.consent_policies":
            vtype = "dict"
        else:
            vtype = PROFILE_TYPES.get(short)
        if vtype is None:
            vtype = "boolean" if isinstance(value, bool) else (
                "integer" if isinstance(value, int) else (
                    "list" if isinstance(value, list) else (
                        "dict" if isinstance(value, dict) else "string"))
        )
        try:
            set_fact(applicant_id="default", key=key, value=value, value_type=vtype,
                     provenance="dashboard", confidence=1.0,
                     changed_by="dashboard", reason="dashboard put_profile",
                     allow_overwrite_verified=True)
            summary["written"] += 1
            try:
                from apps.profile.services import invalidate_dependent_cache

                invalidate_dependent_cache(key)
            except Exception:
                pass
        except FactValidationError as exc:
            summary["skipped"].append(key)
        except Exception as exc:
            summary["errors"].append(f"{key}: {exc}")
    return summary


@csrf_exempt
@require_http_methods(["PUT"])
@api
def put_profile(request: HttpRequest) -> JsonResponse:
    payload = body_json(request)
    if not isinstance(payload, dict):
        raise ApiError("profile must be a JSON object", status=400)
    if not payload.get("email"):
        raise ApiError("profile.email is required", status=400)
    resp = _write_json_config("profile.json", payload)
    sync = _sync_profile_to_canonical(payload)
    data = json.loads(resp.content.decode("utf-8")) if hasattr(resp, "content") else {}
    data["canonical_sync"] = sync
    return JsonResponse(data)


# ---- career pages (career_pages.txt) ----


def _parse_career_pages() -> list[dict]:
    """Return entries preserving comments: [{type: comment|url|blank, text}]."""
    path = CONFIG_DIR / "career_pages.txt"
    entries: list[dict] = []
    if not path.exists():
        return entries
    pending_comment: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if stripped.startswith("#"):
            pending_comment.append(stripped.lstrip("# ").strip())
            continue
        if not stripped:
            entries.append({"type": "blank"})
            continue
        entries.append(
            {
                "type": "url",
                "url": stripped,
                "comment": pending_comment[-1] if pending_comment else None,
            }
        )
        pending_comment = []
    return entries


@require_GET
@api
def get_career_pages(request: HttpRequest) -> JsonResponse:
    entries = _parse_career_pages()
    pages = [e for e in entries if e["type"] == "url"]
    return JsonResponse({"pages": pages, "count": len(pages), "raw_entries": entries})


@csrf_exempt
@require_http_methods(["POST"])
@api
def add_career_page(request: HttpRequest) -> JsonResponse:
    payload = body_json(request)
    if not isinstance(payload, dict):
        raise ApiError("request body must be a JSON object", status=400)
    url = str(payload.get("url") or "").strip()
    if not url.startswith(("http://", "https://")):
        raise ApiError("URL must start with http:// or https://", status=400)
    comment = payload.get("comment")
    existing = {
        e["url"].rstrip("/") for e in _parse_career_pages() if e["type"] == "url"
    }
    if url.rstrip("/") in existing:
        raise ApiError("This career page already exists", status=409)
    path = CONFIG_DIR / "career_pages.txt"
    block = ""
    if comment:
        block += f"# {comment}\n"
    block += f"{url}\n"
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    if current and not current.endswith("\n"):
        current += "\n"
    backup_and_write(path, current + "\n" + block)
    return JsonResponse({"added": url})


@csrf_exempt
@require_http_methods(["DELETE"])
@api
def delete_career_page(request: HttpRequest) -> JsonResponse:
    url = request.GET.get("url")
    if not url:
        raise ApiError("url query parameter is required", status=400)
    target = url.rstrip("/")
    path = CONFIG_DIR / "career_pages.txt"
    if not path.exists():
        raise ApiError("career_pages.txt not found", status=404)
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    kept: list[str] = []
    removed = False
    pending_comments: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            pending_comments.append(line)
            kept.append(line)
            continue
        if stripped and stripped.rstrip("/") == target:
            removed = True
            # also drop the comment lines directly above this URL
            while kept and kept[-1] in pending_comments:
                kept.pop()
                pending_comments.pop()
            continue
        pending_comments = []
        kept.append(line)
    if not removed:
        raise ApiError(f"URL not found: {url}", status=404)
    backup_and_write(path, "".join(kept))
    return JsonResponse({"removed": url})


# ---- knowledge base (knowledge.json answers) ----


@require_GET
@api
def get_knowledge(request: HttpRequest) -> JsonResponse:
    q = query_str(request, "q")
    data = _read_json_config("knowledge.json")
    answers = data.get("answers", {})
    items = []
    needle = q.lower() if q else None
    for key, entry in answers.items():
        question = str(entry.get("question", "")) if isinstance(entry, dict) else ""
        answer = str(entry.get("answer", "")) if isinstance(entry, dict) else ""
        if (
            needle
            and needle not in question.lower()
            and needle not in answer.lower()
            and needle not in key.lower()
        ):
            continue
        items.append(
            {
                "key": key,
                "question": question.split("|")[0].strip(),
                "answer": answer,
                "source": entry.get("source") if isinstance(entry, dict) else None,
                "answer_status": (
                    entry.get("answer_status") if isinstance(entry, dict) else None
                ),
            }
        )
    return JsonResponse(
        {
            "count": len(items),
            "total": len(answers),
            "entries": sorted(items, key=lambda e: e["key"]),
            "updated_at": data.get("updated_at"),
        }
    )


@csrf_exempt
@require_http_methods(["PUT"])
@api
def upsert_knowledge(request: HttpRequest) -> JsonResponse:
    payload = body_json(request)
    if not isinstance(payload, dict):
        raise ApiError("request body must be a JSON object", status=400)
    key = str(payload.get("key") or "").strip()
    question = str(payload.get("question") or "").strip()
    answer = str(payload.get("answer") or "").strip()
    if not key or not question:
        raise ApiError("key and question are required", status=400)

    data = _read_json_config("knowledge.json")
    answers = data.setdefault("answers", {})
    existing = answers.get(key, {})
    if not isinstance(existing, dict):
        existing = {}
    semantic_terms = existing.get("semantic_terms") or [
        key.replace("_", " "),
        question.lower(),
    ]
    answers[key] = {
        **existing,
        "canonical": key,
        "question": question,
        "answer": answer,
        "source": "manual",
        "confidence": 1.0,
        "semantic_key": key,
        "answer_status": "answered",
        "semantic_terms": semantic_terms,
    }
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    resp = _write_json_config("knowledge.json", data)
    # Dual-write: dashboard knowledge edits also land in canonical DB facts.
    try:
        from apps.profile.aliases import canonicalize as _canon
        from apps.profile.services import invalidate_dependent_cache, set_fact

        if answer.strip():
            set_fact(applicant_id="default", key=_canon(key), value=answer,
                     value_type="string", provenance="dashboard", confidence=1.0,
                     changed_by="dashboard", reason=f"knowledge upsert:{key}",
                     allow_overwrite_verified=True)
            invalidate_dependent_cache(key)
    except Exception:
        pass
    return resp


@csrf_exempt
@require_http_methods(["DELETE"])
@api
def delete_knowledge(request: HttpRequest) -> JsonResponse:
    key = request.GET.get("key")
    if not key:
        raise ApiError("key query parameter is required", status=400)
    data = _read_json_config("knowledge.json")
    answers = data.get("answers", {})
    if key not in answers:
        raise ApiError(f"knowledge key not found: {key}", status=404)
    del answers[key]
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    return _write_json_config("knowledge.json", data)
