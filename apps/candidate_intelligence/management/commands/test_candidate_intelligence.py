"""Management command to test candidate intelligence system."""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.candidate_intelligence import (
    create_orchestrator,
    JobContextFixtureAdapter,
    ClassifiedQuestionFixtureAdapter,
)
from apps.candidate_intelligence.answering.schemas import AnswerType


class Command(BaseCommand):
    help = "Test candidate intelligence system with fixtures"

    def add_arguments(self, parser):
        parser.add_argument(
            "--job-type",
            choices=["backend", "ai", "fullstack", "all"],
            default="all",
            help="Job fixture type to test",
        )
        parser.add_argument(
            "--questions",
            choices=["all", "personal", "technical", "behavioral", "motivation"],
            default="all",
            help="Question categories to test",
        )
        parser.add_argument(
            "--resume",
            action="store_true",
            help="Generate tailored resume",
        )
        parser.add_argument(
            "--output-dir",
            default="/tmp/candidate_intelligence_test",
            help="Output directory for results",
        )
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="Verbose output",
        )

    def handle(self, *args, **options):
        job_type = options["job_type"]
        question_filter = options["questions"]
        test_resume = options["resume"]
        output_dir = options["output_dir"]
        verbose = options["verbose"]

        import os
        os.makedirs(output_dir, exist_ok=True)

        self.stdout.write("Initializing Candidate Intelligence Orchestrator...")
        orchestrator = create_orchestrator()

        # Test profile loading
        self.stdout.write("\n=== CANDIDATE PROFILE ===")
        profile_summary = orchestrator.get_profile_summary()
        for key, value in profile_summary.items():
            self.stdout.write(f"  {key}: {value}")

        # Test evidence repository
        self.stdout.write("\n=== EVIDENCE REPOSITORY ===")
        evidence_summary = orchestrator.get_evidence_summary()
        for key, value in evidence_summary.items():
            self.stdout.write(f"  {key}: {value}")

        # Select job fixtures
        job_fixtures = []
        if job_type in ("backend", "all"):
            job_fixtures.append(("Backend Engineer", JobContextFixtureAdapter.create_backend_engineer_job()))
        if job_type in ("ai", "all"):
            job_fixtures.append(("AI Engineer", JobContextFixtureAdapter.create_ai_engineer_job()))
        if job_type in ("fullstack", "all"):
            job_fixtures.append(("Full Stack Engineer", JobContextFixtureAdapter.create_fullstack_job()))

        # Select question fixtures
        question_adapter = ClassifiedQuestionFixtureAdapter.create_standard_application()
        all_questions = question_adapter.get_all_questions()

        filtered_questions = self._filter_questions(all_questions, question_filter)

        # Test each job type
        for job_name, job_adapter in job_fixtures:
            self.stdout.write(f"\n{'='*60}")
            self.stdout.write(f"TESTING: {job_name}")
            self.stdout.write(f"{'='*60}")

            job_context = job_adapter.job_context

            # Generate answers
            self.stdout.write("\n--- Answer Generation ---")
            answers = []

            for q in filtered_questions:
                self.stdout.write(f"\n  Q: {q.original_question[:80]}...")
                self.stdout.write(f"     Category: {q.category}/{q.subcategory}")
                self.stdout.write(f"     Field Kind: {q.field_kind}, Required: {q.required}")
                if q.options:
                    self.stdout.write(f"     Options: {q.options}")

                # Map field_kind to AnswerType
                field_kind_map = {
                    "text": AnswerType.TEXT,
                    "email": AnswerType.EMAIL,
                    "textarea": AnswerType.TEXTAREA,
                    "number": AnswerType.NUMBER,
                    "radio": AnswerType.RADIO,
                    "select": AnswerType.SELECT,
                    "checkbox": AnswerType.CHECKBOX,
                }
                answer_type = field_kind_map.get(q.field_kind, AnswerType.TEXT)

                try:
                    answer = orchestrator.generate_answer(
                        question_id=q.question_id,
                        canonical_question_id=q.canonical_question_id,
                        question_text=q.original_question,
                        question_category=q.category,
                        question_subcategory=q.subcategory,
                        answer_type=answer_type,
                        required=q.required,
                        options=q.options,
                        max_length=q.max_length,
                        job_context=job_context,
                    )

                    answers.append(answer)

                    self.stdout.write(f"     Strategy: {answer.answer_strategy.value}")
                    self.stdout.write(f"     Validation: {answer.validation_status.value}")
                    self.stdout.write(f"     Confidence: {answer.confidence:.2f}")
                    self.stdout.write(f"     Evidence IDs: {answer.evidence_ids}")
                    self.stdout.write(f"     Answer: {answer.answer_text[:200]}...")

                    if answer.requires_human_review:
                        self.stdout.write(f"     ⚠ NEEDS HUMAN REVIEW: {answer.review_reason}")

                except Exception as e:
                    self.stdout.write(f"     ✗ ERROR: {e}")
                    if verbose:
                        import traceback
                        traceback.print_exc()

            # Summary
            ready = sum(1 for a in answers if a.validation_status.value == "ready")
            needs_review = sum(1 for a in answers if a.validation_status.value == "needs_human_review")
            blocked = sum(1 for a in answers if a.validation_status.value == "blocked")
            insufficient = sum(1 for a in answers if a.validation_status.value == "insufficient_evidence")

            self.stdout.write(f"\n  Summary: {len(answers)} answers")
            self.stdout.write(f"    Ready: {ready}, Needs Review: {needs_review}, Blocked: {blocked}, Insufficient: {insufficient}")

            # Save answers
            self._save_answers(output_dir, job_name, answers)

            # Test resume tailoring
            if test_resume:
                self.stdout.write("\n--- Resume Tailoring ---")
                try:
                    tailored = orchestrator.create_tailored_resume(job_context)
                    self.stdout.write(f"  Resume ID: {tailored.resume_id}")
                    self.stdout.write(f"  Fact Score: {tailored.fact_preservation_score:.0%}")
                    self.stdout.write(f"  ATS Score: {tailored.ats_compatibility_score:.0%}")
                    self.stdout.write(f"  Relevance: {tailored.relevance_score:.0%}")
                    self.stdout.write(f"  Evidence Used: {len(tailored.evidence_ids_used)}")
                    self.stdout.write(f"  Verification: {tailored.verification_report[:200]}...")

                    # Save resume
                    resume_path = os.path.join(output_dir, f"resume_{job_name.lower().replace(' ', '_')}.txt")
                    with open(resume_path, 'w') as f:
                        f.write(tailored.full_text)
                    self.stdout.write(f"  Saved to: {resume_path}")

                except Exception as e:
                    self.stdout.write(f"  ✗ RESUME ERROR: {e}")
                    if verbose:
                        import traceback
                        traceback.print_exc()

        self.stdout.write(f"\n{'='*60}")
        self.stdout.write("TEST COMPLETE")
        self.stdout.write(f"Results saved to: {output_dir}")

    def _filter_questions(self, questions, filter_type: str):
        if filter_type == "all":
            return questions

        category_map = {
            "personal": ["PERSONAL_INFO", "LOCATION", "EDUCATION"],
            "technical": ["TECHNICAL_EXPERIENCE", "PROJECT_EXPERIENCE"],
            "behavioral": ["BEHAVIORAL"],
            "motivation": ["MOTIVATION", "PREFERENCES", "COMPENSATION"],
        }

        allowed_categories = category_map.get(filter_type, [])
        return [q for q in questions if q.category in allowed_categories]

    def _save_answers(self, output_dir: str, job_name: str, answers: list):
        import json
        import os

        filepath = os.path.join(output_dir, f"answers_{job_name.lower().replace(' ', '_')}.json")

        data = []
        for a in answers:
            data.append({
                "question_id": a.question_id,
                "canonical_question_id": a.canonical_question_id,
                "answer_text": a.answer_text,
                "answer_strategy": a.answer_strategy.value,
                "validation_status": a.validation_status.value,
                "confidence": a.confidence,
                "evidence_ids": a.evidence_ids,
                "requires_human_review": a.requires_human_review,
                "review_reason": a.review_reason,
            })

        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

        self.stdout.write(f"  Answers saved to: {filepath}")
