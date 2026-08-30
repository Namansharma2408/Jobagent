"""Human-in-the-loop pending-question views.

Faithful port of the FastAPI ``/api/questions/pending``, ``/answer``,
``/pending/{key}`` (dismiss), and ``/index/status`` endpoints over
``config/knowledge.json``.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from apps.core.api import (
    ApiError,
    api,
    body_json,
    iso_from_timestamp,
    query_int,
)
from apps.core.layout import KNOWLEDGE_PATH, SEMANTIC_INDEX_PATH
from apps.knowledge.store import KnowledgeStore


def _load_knowledge_document() -> dict:
    """Tolerant loader — tolerates a missing or malformed file."""
    if not KNOWLEDGE_PATH.exists():
        return {}
    try:
        return json.loads(KNOWLEDGE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _atomic_write_knowledge(data: dict) -> None:
    # mirrors the tmp+replace pattern used by KnowledgeStore._save()
    tmp = KNOWLEDGE_PATH.with_suffix(KNOWLEDGE_PATH.suffix + ".tmp")
    tmp.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    tmp.replace(KNOWLEDGE_PATH)


def _normalized_question(text: str) -> str:
    return " ".join(str(text or "").lower().split())


def _resolved_answer_keys(data: dict) -> tuple[set[str], set[str]]:
    """Canonical keys + normalized question texts that already have usable answers."""
    keys: set[str] = set()
    texts: set[str] = set()
    for key, entry in data.get("answers", {}).items():
        if not isinstance(entry, dict):
            continue
        status = str(entry.get("answer_status") or "").lower()
        if status == "dismissed":
            continue
        if not str(entry.get("answer") or "").strip() or status == "unanswered":
            continue
        keys.add(key)
        text = _normalized_question(entry.get("question") or key)
        if text:
            texts.add(text)
    return keys, texts


def _metadata_of(entry: dict) -> dict:
    metadata = entry.get("metadata")
    return metadata if isinstance(metadata, dict) else {}


def _pending_question_items(data: dict) -> list[dict]:
    """Aggregate unresolved questions from knowledge.json.

    Sources merged under their canonical key:
      - unknown_questions[] recorded by the form engine at runtime
        (authoritative for ask counts / options / kind)
      - answers[] placeholder entries (empty answer or answer_status
        == 'unanswered') that have no unknown record

    Items whose question already resolves against a real answer
    (by key or normalized question text) are excluded.
    """
    resolved_keys, resolved_texts = _resolved_answer_keys(data)

    items: dict[str, dict] = {}

    # runtime-recorded unknown questions first (they carry counters)
    for key, entry in data.get("unknown_questions", {}).items():
        if not isinstance(entry, dict):
            continue
        if str(entry.get("status") or "needs_resolution").lower() == "dismissed":
            continue
        question = str(entry.get("question") or key).strip()
        normalized = _normalized_question(question)
        if key in resolved_keys or (normalized and normalized in resolved_texts):
            continue
        try:
            times_seen = int(float(entry.get("times_seen", 0) or 0))
        except (TypeError, ValueError):
            times_seen = 0
        metadata = _metadata_of(entry)
        items[key] = {
            "key": key,
            "question": question.split("|")[0].strip() or key,
            "kind": metadata.get("kind"),
            "options": [str(o) for o in metadata.get("options") or []],
            "asked_count": times_seen,
            "last_asked_at": entry.get("last_seen"),
            "suggested_answer": str(entry.get("suggested_answer") or "").strip(),
            "reason": str(metadata.get("reason") or "").strip() or None,
            "sources": ["unknown_question"],
        }

    # placeholder answers without an unknown record
    for key, entry in data.get("answers", {}).items():
        if not isinstance(entry, dict) or key in items:
            continue
        status = str(entry.get("answer_status") or "").lower()
        if status == "dismissed" or key in resolved_keys:
            continue
        question = str(entry.get("question") or key).strip()
        normalized = _normalized_question(question)
        if normalized and normalized in resolved_texts:
            continue
        metadata = _metadata_of(entry)
        items[key] = {
            "key": key,
            "question": question.split("|")[0].strip() or key,
            "kind": metadata.get("kind"),
            "options": [str(o) for o in metadata.get("options") or []],
            "asked_count": 0,
            "last_asked_at": entry.get("updated_at"),
            "suggested_answer": "",
            "reason": None,
            "sources": ["knowledge_answer"],
        }

    return sorted(
        list(items.values()),
        key=lambda i: (-i["asked_count"], str(i.get("last_asked_at") or ""), i["key"]),
    )


@api
def pending_questions(request: HttpRequest) -> JsonResponse:
    limit = query_int(request, "limit", default=200, ge=1, le=1000)
    data = _load_knowledge_document()
    items = _pending_question_items(data)
    return JsonResponse(
        {
            "count": len(items),
            "questions": items[:limit],
            "knowledge_updated_at": data.get("updated_at"),
        }
    )


def _finalize_answered_entry(canonical: str, preserved: dict) -> dict | None:
    """
    KnowledgeStore.save() owns the on-disk format; this only stamps the
    dashboard bookkeeping fields (answer_status + preserved semantic
    enrichment from any prior entry) onto the freshly saved entry.
    """
    data = _load_knowledge_document()
    entry = data.get("answers", {}).get(canonical)
    if not isinstance(entry, dict):
        return None
    entry["answer_status"] = "answered"
    entry.setdefault("semantic_key", canonical)
    for field, value in preserved.items():
        entry.setdefault(field, value)
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    _atomic_write_knowledge(data)
    return entry


@csrf_exempt
@api
def answer_pending_question(request: HttpRequest) -> JsonResponse:
    payload = body_json(request)
    if not isinstance(payload, dict):
        raise ApiError("request body must be a JSON object", status=400)

    answer = str(payload.get("answer") or "").strip()
    if not answer:
        raise ApiError("answer must not be empty", status=400)
    key = str(payload.get("key") or "").strip()
    question = str(payload.get("question") or "").strip()
    kind = payload.get("kind")
    options = payload.get("options") or []
    if not isinstance(options, list):
        options = []
    if not key and not question:
        raise ApiError("provide either 'key' or 'question'", status=400)

    data = _load_knowledge_document()
    answers = data.get("answers", {}) if isinstance(data.get("answers"), dict) else {}
    unknowns = (
        data.get("unknown_questions", {})
        if isinstance(data.get("unknown_questions"), dict)
        else {}
    )

    entry = answers.get(key) if key else None
    if not isinstance(entry, dict):
        entry = None
    if entry is None and question:
        needle = _normalized_question(question)
        entry = next(
            (
                c
                for c in answers.values()
                if isinstance(c, dict) and _normalized_question(c.get("question") or "") == needle
            ),
            None,
        )

    unknown_entry = unknowns.get(key) if key else None
    if not isinstance(unknown_entry, dict):
        unknown_entry = None
    if unknown_entry is None and question:
        needle = _normalized_question(question)
        unknown_entry = next(
            (
                c
                for c in unknowns.values()
                if isinstance(c, dict) and _normalized_question(c.get("question") or "") == needle
            ),
            None,
        )

    if entry is not None:
        question = str(entry.get("question") or question or key).strip()
    elif unknown_entry is not None:
        question = str(unknown_entry.get("question") or question or key).strip()
    if not question:
        raise ApiError(
            "pending question not found; provide 'key' or 'question'", status=404
        )

    metadata: dict = {}
    if isinstance(unknown_entry, dict) and isinstance(unknown_entry.get("metadata"), dict):
        metadata.update(unknown_entry["metadata"])
    metadata.pop("reason", None)
    if kind:
        metadata["kind"] = kind
    if options:
        metadata["options"] = options

    # save() rewrites the entry wholesale — keep semantic enrichment
    preserved = {
        f: entry[f]
        for f in ("semantic_key", "semantic_terms")
        if isinstance(entry, dict) and entry.get(f)
    }

    store = KnowledgeStore(KNOWLEDGE_PATH)
    store.save(question, answer, source="user", confidence=1.0, metadata=metadata)

    canonical = store.canonical(question)
    final = _finalize_answered_entry(canonical, preserved)
    if final is None:
        raise ApiError(f"knowledge entry missing after save: {canonical}", status=500)
    return JsonResponse({"saved": True, "key": canonical, "entry": final})


@csrf_exempt
@api
def dismiss_pending_question(request: HttpRequest, key: str) -> JsonResponse:
    """Dismiss without deleting history: mark status 'dismissed' in place."""
    data = _load_knowledge_document()
    changed = False

    unknowns = data.get("unknown_questions")
    if not isinstance(unknowns, dict):
        unknowns = {}
        data["unknown_questions"] = unknowns
    unknown_entry = unknowns.get(key)
    if isinstance(unknown_entry, dict) and str(unknown_entry.get("status") or "").lower() != "dismissed":
        unknown_entry["status"] = "dismissed"
        unknown_entry["dismissed_at"] = datetime.now(timezone.utc).isoformat()
        changed = True

    answers = data.get("answers")
    if not isinstance(answers, dict):
        answers = {}
        data["answers"] = answers
    answer_entry = answers.get(key)
    if isinstance(answer_entry, dict) and not str(answer_entry.get("answer") or "").strip():
        answer_entry["answer_status"] = "dismissed"
        changed = True

    if not changed:
        raise ApiError(f"pending question not found: {key}", status=404)
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    _atomic_write_knowledge(data)
    return JsonResponse({"dismissed": True, "key": key})


@api
def questions_index_status(request: HttpRequest) -> JsonResponse:
    """Compare config/knowledge.json freshness against the semantic index artifact."""
    knowledge_mtime = (
        KNOWLEDGE_PATH.stat().st_mtime if KNOWLEDGE_PATH.exists() else None
    )
    index_mtime = (
        SEMANTIC_INDEX_PATH.stat().st_mtime if SEMANTIC_INDEX_PATH.exists() else None
    )

    if knowledge_mtime is None:
        index_stale = False
    elif index_mtime is None:
        index_stale = True
    else:
        index_stale = knowledge_mtime > index_mtime

    return JsonResponse(
        {
            "index_exists": index_mtime is not None,
            "index_stale": index_stale,
            "last_built_at": iso_from_timestamp(index_mtime),
            "knowledge_updated_at": iso_from_timestamp(knowledge_mtime),
        }
    )
