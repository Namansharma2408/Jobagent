"""Question bank models.

Faithful Django ORM port of the SQLAlchemy tables in
``core/database/models.py``. Tables are ``managed = False`` and pinned to
their legacy names so Django shares the existing ``data/jobagent.db``
with the SQLAlchemy layer without ever rewriting its schema.
"""

from __future__ import annotations

from django.db import models


class Question(models.Model):
    class Meta:
        managed = False
        db_table = "questions"
        verbose_name = "question"
        verbose_name_plural = "questions"

    id = models.AutoField(primary_key=True)

    semantic_key = models.CharField(max_length=255, unique=True, db_index=True)
    canonical = models.CharField(max_length=255, null=True, blank=True)
    question = models.TextField()
    answer = models.TextField(default="", blank=True)
    answer_status = models.CharField(
        max_length=30, default="unanswered", db_index=True
    )
    source = models.CharField(max_length=100, null=True, blank=True)
    confidence = models.FloatField(default=0.0)
    category = models.CharField(max_length=100, null=True, blank=True, db_index=True)
    technology = models.CharField(max_length=100, null=True, blank=True)
    frequency = models.IntegerField(default=0, db_index=True)
    required_count = models.IntegerField(default=0)
    optional_count = models.IntegerField(default=0)
    company_count = models.IntegerField(default=0)
    question_id = models.CharField(max_length=255, null=True, blank=True)

    # Embedding
    embedding = models.BinaryField(null=True)
    embedding_model = models.CharField(max_length=100, null=True, blank=True)
    embedding_dimension = models.IntegerField(null=True)
    embedding_updated_at = models.DateTimeField(null=True, blank=True)

    # Timestamps: Python-side stamping mirrors SQLAlchemy's default/onupdate.
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.semantic_key


class QuestionAlias(models.Model):
    class Meta:
        managed = False
        db_table = "question_aliases"
        verbose_name = "question alias"
        verbose_name_plural = "question aliases"

    id = models.AutoField(primary_key=True)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        db_column="question_id",
        related_name="aliases",
    )
    alias = models.TextField()

    def __str__(self) -> str:
        return self.alias


class QuestionKeyword(models.Model):
    class Meta:
        managed = False
        db_table = "question_keywords"
        verbose_name = "question keyword"
        verbose_name_plural = "question keywords"

    id = models.AutoField(primary_key=True)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        db_column="question_id",
        related_name="keywords",
    )
    keyword = models.CharField(max_length=255)

    def __str__(self) -> str:
        return self.keyword
