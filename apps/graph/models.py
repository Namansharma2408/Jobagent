"""Knowledge graph models.

Port of ``candidate_entities`` / ``candidate_facts`` /
``candidate_relationships`` from ``core/database/models.py``, including
the original UniqueConstraints.
"""

from __future__ import annotations

from django.db import models


class CandidateEntity(models.Model):
    class Meta:
        managed = False
        db_table = "candidate_entities"
        verbose_name = "candidate entity"
        verbose_name_plural = "candidate entities"
        constraints = [
            models.UniqueConstraint(
                fields=["entity_type", "normalized_name"],
                name="uq_entity_type_normalized_name",
            ),
        ]

    id = models.AutoField(primary_key=True)
    entity_type = models.CharField(max_length=50, db_index=True)
    name = models.TextField()
    normalized_name = models.CharField(max_length=255, db_index=True)
    description = models.TextField(null=True, blank=True)
    metadata_json = models.TextField(default="{}")
    confidence = models.FloatField(default=1.0)
    source = models.CharField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.entity_type}:{self.name}"


class CandidateFact(models.Model):
    class Meta:
        managed = False
        db_table = "candidate_facts"
        verbose_name = "candidate fact"
        verbose_name_plural = "candidate facts"

    id = models.AutoField(primary_key=True)
    subject_entity = models.ForeignKey(
        CandidateEntity,
        on_delete=models.CASCADE,
        db_column="subject_entity_id",
        related_name="facts_as_subject",
    )
    predicate = models.CharField(max_length=100, db_index=True)
    object_entity = models.ForeignKey(
        CandidateEntity,
        on_delete=models.SET_NULL,
        db_column="object_entity_id",
        related_name="facts_as_object",
        null=True,
        blank=True,
    )
    object_value = models.TextField(null=True, blank=True)
    value_type = models.CharField(max_length=30, default="text")
    confidence = models.FloatField(default=1.0)
    source = models.CharField(max_length=100, null=True, blank=True)
    source_reference = models.TextField(null=True, blank=True)
    valid_from = models.DateTimeField(null=True, blank=True)
    valid_to = models.DateTimeField(null=True, blank=True)
    metadata_json = models.TextField(default="{}")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        target = self.object_entity or self.object_value
        return f"{self.subject_entity_id} --{self.predicate}--> {target}"


class CandidateRelationship(models.Model):
    class Meta:
        managed = False
        db_table = "candidate_relationships"
        verbose_name = "candidate relationship"
        verbose_name_plural = "candidate relationships"
        constraints = [
            models.UniqueConstraint(
                fields=["source_entity", "relationship_type", "target_entity"],
                name="uq_relationship_triple",
            ),
        ]

    id = models.AutoField(primary_key=True)
    source_entity = models.ForeignKey(
        CandidateEntity,
        on_delete=models.CASCADE,
        db_column="source_entity_id",
        related_name="relationships_out",
    )
    relationship_type = models.CharField(max_length=100, db_index=True)
    target_entity = models.ForeignKey(
        CandidateEntity,
        on_delete=models.CASCADE,
        db_column="target_entity_id",
        related_name="relationships_in",
    )
    confidence = models.FloatField(default=1.0)
    source = models.CharField(max_length=100, null=True, blank=True)
    metadata_json = models.TextField(default="{}")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return (
            f"{self.source_entity_id} --{self.relationship_type}-->"
            f" {self.target_entity_id}"
        )
