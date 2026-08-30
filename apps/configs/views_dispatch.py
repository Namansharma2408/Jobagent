"""Method-dispatching views for endpoints that mix GET and mutations.

Django paths are method-agnostic, so these small dispatchers route
PUT/DELETE to the implementations in ``views.py`` while keeping the
legacy URL shapes (``PUT /api/config/search`` etc.).
"""

from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from . import views as v


@csrf_exempt
@require_http_methods(["PUT"])
def put_search_config(request: HttpRequest) -> HttpResponse:
    return v.put_search_config(request)


@csrf_exempt
@require_http_methods(["PUT"])
def put_ats_config(request: HttpRequest) -> HttpResponse:
    return v.put_ats_config(request)


@csrf_exempt
@require_http_methods(["PUT"])
def put_profile(request: HttpRequest) -> HttpResponse:
    return v.put_profile(request)


@csrf_exempt
@require_http_methods(["POST"])
def post_career_pages(request: HttpRequest) -> HttpResponse:
    return v.add_career_page(request)


@csrf_exempt
@require_http_methods(["DELETE"])
def delete_career_pages(request: HttpRequest) -> HttpResponse:
    return v.delete_career_page(request)


@csrf_exempt
@require_http_methods(["PUT"])
def put_knowledge(request: HttpRequest) -> HttpResponse:
    return v.upsert_knowledge(request)


@csrf_exempt
@require_http_methods(["DELETE"])
def delete_knowledge(request: HttpRequest) -> HttpResponse:
    return v.delete_knowledge(request)
