"""Question bank JSON API (Django ORM port of the FastAPI endpoints).

Covers ``GET /api/questions/meta``, ``GET /api/questions``,
``POST /api/questions``, ``PUT /api/questions/{id}``,
``DELETE /api/questions/{id}``` with the same filtering, sorting,
pagination, semantic-key conflict handling, and embedding invalidation
as the original.
"""

from __future__ import annotations

from django.db import transaction
from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from apps.core.api import ApiError, api, body_json, query_int, query_str
from apps.questions.models import Question, QuestionAlias, QuestionKeyword


def _question_to_dict(q: Question) -> dict:
    return {
        "id": q.id,
        "semantic_key": q.semantic_key,
        "canonical": q.canonical,
        "question": q.question,
        "answer": q.answer,
        "answer_status": q.answer_status,
        "source": q.source,
        "confidence": q.confidence,
        "category": q.category,
        "technology": q.technology,
        "frequency": q.frequency,
        "required_count": q.required_count,
        "optional_count": q.optional_count,
        "company_count": q.company_count,
        "question_id": q.question_id,
        "has_embedding": q.embedding is not None,
        "aliases": [a.alias for a in q.aliases.all()],
        "keywords": [k.keyword for k in q.keywords.all()],
        "created_at": q.created_at.isoformat() if q.created_at else None,
        "updated_at": q.updated_at.isoformat() if q.updated_at else None,
    }


@api
def questions_meta(request: HttpRequest) -> JsonResponse:
    categories = list(
        Question.objects.filter(category__isnull=False)
        .values_list("category", flat=True)
        .distinct()
        .order_by("category")
    )
    status_counts = {
        row["answer_status"]: row["total"]
        for row in Question.objects.values("answer_status")
        .annotate(total=models_count())
    }
    total = Question.objects.count()
    return JsonResponse(
        {"total": total, "status_counts": status_counts, "categories": categories}
    )


def models_count():
    from django.db.models import Count

    return Count("id")


@api
def list_questions(request: HttpRequest) -> JsonResponse:
    q = query_str(request, "q")
    status = query_str(request, "status")
    category = query_str(request, "category")
    sort = request.GET.get("sort") or "frequency"
    if sort not in ("frequency", "recent", "alpha"):
        raise ApiError("sort must be one of frequency|recent|alpha", status=400)
    limit = query_int(request, "limit", default=200, ge=1, le=1000)
    offset = query_int(request, "offset", default=0, ge=0)

    qs = Question.objects.prefetch_related("aliases", "keywords")
    if status:
        qs = qs.filter(answer_status=status)
    if category:
        qs = qs.filter(category=category)

    rows = list(qs)
    needle = q.lower() if q else None
    if needle:

        def _matches(row: Question) -> bool:
            haystack = " ".join(
                [
                    row.semantic_key or "",
                    row.canonical or "",
                    row.question or "",
                    row.answer or "",
                    row.category or "",
                    row.technology or "",
                    *[a.alias for a in row.aliases.all()],
                    *[k.keyword for k in row.keywords.all()],
                ]
            ).lower()
            return needle in haystack

        rows = [row for row in rows if _matches(row)]

    total = len(rows)
    if sort == "frequency":
        rows.sort(key=lambda r: (-r.frequency, -(r.required_count + r.optional_count)))
    elif sort == "recent":
        rows.sort(key=lambda r: r.updated_at or r.created_at, reverse=True)
    else:
        rows.sort(key=lambda r: (r.question or "").lower())

    rows = rows[offset : offset + limit]
    return JsonResponse(
        {
            "count": len(rows),
            "total": total,
            "questions": [_question_to_dict(r) for r in rows],
        }
    )


def _validated_payload(payload: dict) -> tuple[str, str]:
    semantic_key = str(payload.get("semantic_key") or "").strip()
    question = str(payload.get("question") or "").strip()
    if not semantic_key or not question:
        raise ApiError("semantic_key and question are required", status=400)
    return semantic_key, question


@csrf_exempt
@api
def create_question(request: HttpRequest) -> JsonResponse:
    payload = body_json(request)
    if not isinstance(payload, dict):
        raise ApiError("request body must be a JSON object", status=400)
    semantic_key, question_text = _validated_payload(payload)

    if Question.objects.filter(semantic_key=semantic_key).exists():
        raise ApiError(f"semantic_key already exists: {semantic_key}", status=409)

    answer = str(payload.get("answer") or "").strip()
    with transaction.atomic():
        question = Question.objects.create(
            semantic_key=semantic_key,
            canonical=str(payload.get("canonical") or "").strip() or semantic_key,
            question=question_text,
            answer=answer,
            answer_status="answered" if answer else "unanswered",
            source="dashboard",
            confidence=1.0 if answer else 0.0,
            category=str(payload.get("category") or "").strip() or None,
            technology=str(payload.get("technology") or "").strip() or None,
        )
        aliases = [
            QuestionAlias(question=question, alias=a.strip())
            for a in payload.get("aliases") or []
            if str(a).strip()
        ]
        keywords = [
            QuestionKeyword(question=question, keyword=k.strip())
            for k in payload.get("keywords") or []
            if str(k).strip()
        ]
        if aliases:
            QuestionAlias.objects.bulk_create(aliases)
        if keywords:
            QuestionKeyword.objects.bulk_create(keywords)

    return JsonResponse(_question_to_dict(question), status=201)


@csrf_exempt
@api
def update_question(request: HttpRequest, qid: int) -> JsonResponse:
    payload = body_json(request)
    if not isinstance(payload, dict):
        raise ApiError("request body must be a JSON object", status=400)
    semantic_key, question_text = _validated_payload(payload)

    try:
        question = Question.objects.get(pk=qid)
    except Question.DoesNotExist:
        raise ApiError(f"question not found: {qid}", status=404)

    duplicate = (
        Question.objects.filter(semantic_key=semantic_key).exclude(pk=qid).exists()
    )
    if duplicate:
        raise ApiError(f"semantic_key already exists: {semantic_key}", status=409)

    answer = str(payload.get("answer") or "").strip()
    text_changed = question_text != question.question
    with transaction.atomic():
        question.semantic_key = semantic_key
        question.canonical = str(payload.get("canonical") or "").strip() or semantic_key
        question.question = question_text
        question.answer = answer
        question.answer_status = "answered" if answer else "unanswered"
        question.source = "dashboard"
        question.category = str(payload.get("category") or "").strip() or None
        question.technology = str(payload.get("technology") or "").strip() or None

        # question text drives the embedding — invalidate it so the next
        # migration/embedding run rebuilds it
        if text_changed:
            question.embedding = None
            question.embedding_model = None
            question.embedding_dimension = None
            question.embedding_updated_at = None

        # replace aliases/keywords wholesale (mirrors clear()+recreate)
        question.aliases.all().delete()
        question.keywords.all().delete()
        aliases = [
            QuestionAlias(question_id=qid, alias=a.strip())
            for a in payload.get("aliases") or []
            if str(a).strip()
        ]
        keywords = [
            QuestionKeyword(question_id=qid, keyword=k.strip())
            for k in payload.get("keywords") or []
            if str(k).strip()
        ]
        if aliases:
            QuestionAlias.objects.bulk_create(aliases)
        if keywords:
            QuestionKeyword.objects.bulk_create(keywords)

        question.save()

    return JsonResponse(_question_to_dict(Question.objects.get(pk=qid)))


@csrf_exempt
@api
def delete_question(request: HttpRequest, qid: int) -> JsonResponse:
    try:
        question = Question.objects.get(pk=qid)
    except Question.DoesNotExist:
        raise ApiError(f"question not found: {qid}", status=404)
    semantic_key = question.semantic_key
    question.delete()
    return JsonResponse({"deleted": qid, "semantic_key": semantic_key})
