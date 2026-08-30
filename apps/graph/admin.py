"""Admin registration for the knowledge graph."""

from __future__ import annotations

from django.contrib import admin

from .models import CandidateEntity, CandidateFact, CandidateRelationship


class CandidateFactInline(admin.TabularInline):
    model = CandidateFact
    fk_name = "subject_entity"
    extra = 0


@admin.register(CandidateEntity)
class CandidateEntityAdmin(admin.ModelAdmin):
    list_display = ("entity_type", "name", "normalized_name", "confidence", "source")
    list_filter = ("entity_type", "source")
    search_fields = ("name", "normalized_name", "description")
    inlines = [CandidateFactInline]


@admin.register(CandidateFact)
class CandidateFactAdmin(admin.ModelAdmin):
    list_display = (
        "subject_entity",
        "predicate",
        "object_entity",
        "object_value",
        "value_type",
        "confidence",
        "source",
    )
    list_filter = ("predicate", "value_type", "source")
    search_fields = ("object_value",)


@admin.register(CandidateRelationship)
class CandidateRelationshipAdmin(admin.ModelAdmin):
    list_display = (
        "source_entity",
        "relationship_type",
        "target_entity",
        "confidence",
        "source",
    )
    list_filter = ("relationship_type", "source")
