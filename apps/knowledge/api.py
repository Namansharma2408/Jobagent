"""Management API for the knowledge layer."""

from __future__ import annotations

from django.http import JsonResponse

from apps.applications.models import Application
from apps.graph.models import CandidateEntity, CandidateFact, CandidateRelationship
from apps.questions.models import Question, QuestionAlias


def stats(request):
    """Row counts across the shared knowledge database."""
    return JsonResponse(
        {
            "questions": Question.objects.count(),
            "question_aliases": QuestionAlias.objects.count(),
            "entities": CandidateEntity.objects.count(),
            "facts": CandidateFact.objects.count(),
            "relationships": CandidateRelationship.objects.count(),
            "applications": Application.objects.count(),
        }
    )
