"""Candidate Intelligence — Approved Answer Memory.

Stores and retrieves previously approved answers with versioning and context matching.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any, Optional

from apps.candidate_intelligence.answering.schemas import ApprovedAnswer, AnswerType
from apps.candidate_intelligence.evidence.schemas import EvidenceRepository


class ApprovedAnswerMemory:
    """Manages the approved answer database with persistence."""

    def __init__(self, storage_path: str = "/home/naman/CodeFiles/Jobagent/data/approved_answers.jsonl"):
        self.storage_path = storage_path
        self.answers: dict[str, ApprovedAnswer] = {}  # canonical_id -> ApprovedAnswer
        self._load()

    def _load(self) -> None:
        """Load approved answers from JSONL file."""
        if not os.path.exists(self.storage_path):
            return

        with open(self.storage_path, 'r') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    answer = ApprovedAnswer(**data)
                    self.answers[answer.canonical_id] = answer
                except Exception:
                    continue

    def _save(self) -> None:
        """Save all answers to JSONL file."""
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        with open(self.storage_path, 'w') as f:
            for answer in self.answers.values():
                f.write(answer.model_dump_json() + "\n")

    def add_answer(
        self,
        canonical_id: str,
        category: str,
        subcategory: str,
        approved_answer: str,
        evidence_ids: list[str],
        applicable_job_families: list[str],
        applicable_seniorities: list[str],
        answer_type: AnswerType,
        word_limit: int | None,
        char_limit: int | None,
        approved_by: str,
        source_context: str = "",
    ) -> ApprovedAnswer:
        """Add or update an approved answer."""

        existing = self.answers.get(canonical_id)
        version = (existing.version + 1) if existing else 1

        answer = ApprovedAnswer(
            canonical_id=canonical_id,
            category=category,
            subcategory=subcategory,
            approved_answer=approved_answer,
            evidence_ids=evidence_ids,
            applicable_job_families=applicable_job_families,
            applicable_seniorities=applicable_seniorities,
            answer_type=answer_type,
            word_limit=word_limit,
            char_limit=char_limit,
            approval_status="approved",
            version=version,
            approved_at=datetime.utcnow(),
            approved_by=approved_by,
            source_context=source_context,
        )

        self.answers[canonical_id] = answer
        self._save()
        return answer

    def get_answer(self, canonical_id: str) -> Optional[ApprovedAnswer]:
        """Get approved answer by canonical ID."""
        return self.answers.get(canonical_id)

    def find_applicable(
        self,
        canonical_id: str,
        job_family: str = "",
        seniority: str = "",
    ) -> Optional[ApprovedAnswer]:
        """Find approved answer matching context."""
        answer = self.answers.get(canonical_id)
        if not answer:
            return None

        if answer.matches_context(job_family, seniority):
            return answer
        return None

    def get_all_for_category(self, category: str) -> list[ApprovedAnswer]:
        """Get all approved answers for a category."""
        return [a for a in self.answers.values() if a.category == category]

    def update_approval(
        self,
        canonical_id: str,
        approved: bool,
        approved_by: str,
        modified_answer: str | None = None,
    ) -> bool:
        """Update approval status (e.g., after human review)."""
        if canonical_id not in self.answers:
            return False

        answer = self.answers[canonical_id]
        answer.approval_status = "approved" if approved else "rejected"
        answer.approved_by = approved_by
        answer.approved_at = datetime.utcnow()

        if modified_answer:
            answer.approved_answer = modified_answer
            answer.version += 1

        self._save()
        return True

    def search(self, query: str) -> list[ApprovedAnswer]:
        """Simple text search in approved answers."""
        query_lower = query.lower()
        results = []
        for answer in self.answers.values():
            if (query_lower in answer.canonical_id.lower() or
                query_lower in answer.category.lower() or
                query_lower in answer.subcategory.lower() or
                query_lower in answer.approved_answer.lower()):
                results.append(answer)
        return results

    def export_for_review(self) -> list[dict]:
        """Export all answers for human review."""
        return [
            {
                "canonical_id": a.canonical_id,
                "category": a.category,
                "subcategory": a.subcategory,
                "answer": a.approved_answer[:200] + "..." if len(a.approved_answer) > 200 else a.approved_answer,
                "evidence_ids": a.evidence_ids,
                "job_families": a.applicable_job_families,
                "seniorities": a.applicable_seniorities,
                "answer_type": a.answer_type.value,
                "word_limit": a.word_limit,
                "version": a.version,
                "approved_at": a.approved_at.isoformat() if a.approved_at else "",
                "approved_by": a.approved_by,
            }
            for a in self.answers.values()
        ]


# ============================================================
# Answer Learning from Applications
# ============================================================

class AnswerLearner:
    """Learns approved answers from completed applications."""

    def __init__(self, memory: ApprovedAnswerMemory, evidence_repo: EvidenceRepository):
        self.memory = memory
        self.evidence_repo = evidence_repo

    def learn_from_application(
        self,
        application_id: str,
        job_context: Any,  # JobContext
        questions_and_answers: list[dict],  # [{"question_id", "canonical_id", "answer", "evidence_ids", "approved"}]
        approved_by: str = "human_review",
    ) -> list[ApprovedAnswer]:
        """Extract approved answers from a completed application."""

        learned = []

        for qa in questions_and_answers:
            if not qa.get("approved", False):
                continue

            canonical_id = qa.get("canonical_id")
            if not canonical_id:
                continue

            answer_text = qa.get("answer", "")
            if not answer_text:
                continue

            evidence_ids = qa.get("evidence_ids", [])

            # Determine context
            job_families = [job_context.classification.job_family.value] if job_context and job_context.classification else []
            seniorities = [job_context.classification.seniority.value] if job_context and job_context.classification else []

            # Add to memory
            approved = self.memory.add_answer(
                canonical_id=canonical_id,
                category=qa.get("category", ""),
                subcategory=qa.get("subcategory", ""),
                approved_answer=answer_text,
                evidence_ids=evidence_ids,
                applicable_job_families=job_families,
                applicable_seniorities=seniorities,
                answer_type=AnswerType(qa.get("answer_type", "text")),
                word_limit=qa.get("word_limit"),
                char_limit=qa.get("char_limit"),
                approved_by=approved_by,
                source_context=f"application_{application_id}",
            )
            learned.append(approved)

        return learned

    def suggest_answers_for_review(self, min_confidence: float = 0.8) -> list[dict]:
        """Suggest high-confidence generated answers for human approval."""
        # This would be called after a batch of applications
        # Returns candidates that were consistently generated and validated
        return []


# ============================================================
# Convenience
# ============================================================

def create_approved_answer_memory() -> ApprovedAnswerMemory:
    return ApprovedAnswerMemory()
