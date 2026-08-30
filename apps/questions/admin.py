"""Admin registration for the question bank."""

from __future__ import annotations

from django.contrib import admin

from .models import Question, QuestionAlias, QuestionKeyword


class QuestionAliasInline(admin.TabularInline):
    model = QuestionAlias
    extra = 0


class QuestionKeywordInline(admin.TabularInline):
    model = QuestionKeyword
    extra = 0


@admin.register(QuestionAlias)
class QuestionAliasAdmin(admin.ModelAdmin):
    list_display = ("question", "alias")
    search_fields = ("alias",)


@admin.register(QuestionKeyword)
class QuestionKeywordAdmin(admin.ModelAdmin):
    list_display = ("question", "keyword")
    search_fields = ("keyword",)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = (
        "semantic_key",
        "category",
        "technology",
        "answer_status",
        "frequency",
        "confidence",
        "updated_at",
    )
    list_filter = ("answer_status", "source", "category", "technology")
    search_fields = ("semantic_key", "canonical", "question", "answer")
    ordering = ("-frequency",)
    readonly_fields = ("created_at", "updated_at")
    inlines = [QuestionAliasInline, QuestionKeywordInline]
