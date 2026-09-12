from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from .classifier import QuestionCategory, ClassificationResult
from .models import FieldKind, FormField, FormOption
from apps.knowledge.store import KnowledgeStore
from apps.applications.timing import TimingContext


@dataclass
class ContextItem:
    """A single fact in the context pack with source tracking."""
    source: str  # PROFILE, KNOWLEDGE, JOB, FORM, RELATED_FIELD
    category: str  # e.g., "work_authorization", "python_years"
    fact: str
    confidence: float = 1.0
    retrieval_reason: str = ""  # why this was selected


@dataclass
class ContextPack:
    """Structured context pack for LLM resolution."""
    question: str
    normalized_question: str
    category: QuestionCategory
    field_kind: FieldKind
    options: list[FormOption]
    required: bool
    form_context: str  # bounded surrounding context
    
    # Targeted context items by source
    profile_facts: list[ContextItem] = field(default_factory=list)
    job_facts: list[ContextItem] = field(default_factory=list)
    knowledge_candidates: list[ContextItem] = field(default_factory=list)
    related_fields: list[ContextItem] = field(default_factory=list)
    
    # Metadata
    prompt_chars: int = 0
    prompt_tokens: int = 0
    retrieval_ms: int = 0
    context_build_ms: int = 0
    retrieval_metadata: dict[str, Any] = field(default_factory=dict)


# Budget configuration (characters)
CONTEXT_BUDGETS = {
    "question": 500,
    "form_context": 800,
    "profile_facts": 1500,
    "job_facts": 1000,
    "knowledge": 1500,
    "related_fields": 800,
    "options": 2000,  # options are critical, higher budget
}


class ContextPackBuilder:
    """
    Builds targeted context packs for LLM resolution.
    
    Principles:
    - High signal-to-noise ratio
    - Category-specific profile/job fact selection
    - Option-aware (for select/radio/combobox)
    - Related-field awareness
    - Strict budgets with prioritization
    """

    def __init__(
        self,
        knowledge: KnowledgeStore,
        profile: dict[str, Any],
        job_data: dict[str, Any] | None = None,
        timing_ctx: TimingContext | None = None,
    ) -> None:
        self.knowledge = knowledge
        self.profile = profile
        self.job_data = job_data or {}
        self.timing_ctx = timing_ctx

    def build(
        self,
        field: FormField,
        classification: ClassificationResult,
        related_resolutions: dict[str, str] | None = None,
    ) -> ContextPack:
        """Build a context pack for the given field."""
        start = time.monotonic()
        
        # Retrieve knowledge candidates (instrumented)
        retrieval_start = time.monotonic()
        knowledge_candidates = self._retrieve_knowledge(field, classification)
        retrieval_ms = int((time.monotonic() - retrieval_start) * 1000)

        # Build targeted profile facts
        profile_facts = self._select_profile_facts(classification.category, field)

        # Build targeted job facts
        job_facts = self._select_job_facts(classification.category, field)

        # Build related field context
        related_fields = self._select_related_fields(
            field, classification.category, related_resolutions or {}
        )

        # Build the pack
        pack = ContextPack(
            question=field.question,
            normalized_question=self._normalize_question(field.question),
            category=classification.category,
            field_kind=field.kind,
            options=field.options,
            required=field.required,
            form_context=field.context[:CONTEXT_BUDGETS["form_context"]],
            profile_facts=profile_facts,
            job_facts=job_facts,
            knowledge_candidates=knowledge_candidates,
            related_fields=related_fields,
            retrieval_ms=retrieval_ms,
        )

        # Apply budgets and prioritization
        self._apply_budgets(pack)

        pack.context_build_ms = int((time.monotonic() - start) * 1000)
        
        if self.timing_ctx:
            self.timing_ctx.record("context_build.total", pack.context_build_ms)
            self.timing_ctx.record("context_build.retrieval", pack.retrieval_ms)
            self.timing_ctx.count("context_build.profile_facts", len(pack.profile_facts))
            self.timing_ctx.count("context_build.job_facts", len(pack.job_facts))
            self.timing_ctx.count("context_build.knowledge", len(pack.knowledge_candidates))
            self.timing_ctx.count("context_build.related", len(pack.related_fields))

        return pack

    def _retrieve_knowledge(
        self,
        field: FormField,
        classification: ClassificationResult,
    ) -> list[ContextItem]:
        """Retrieve relevant knowledge records using question-aware strategy."""
        items: list[ContextItem] = []
        
        # Use the new retrieval API if available
        if hasattr(self.knowledge, "retrieve"):
            try:
                candidates = self.knowledge.retrieve(
                    question=field.question,
                    category=classification.category.value,
                    field_kind=field.kind.value,
                    options=[o.label for o in field.options],
                    top_k=8,
                )
                for cand in candidates:
                    items.append(ContextItem(
                        source="KNOWLEDGE",
                        category=cand.get("category", "unknown"),
                        fact=cand.get("answer", ""),
                        confidence=cand.get("confidence", 0.8),
                        retrieval_reason=cand.get("retrieval_reason", ""),
                    ))
            except Exception:
                pass
        
        # Fallback to legacy get_answer for exact match
        if not items:
            answer = self.knowledge.get_answer(field.question)
            if answer:
                items.append(ContextItem(
                    source="KNOWLEDGE",
                    category="exact_match",
                    fact=answer,
                    confidence=1.0,
                    retrieval_reason="exact_question_match",
                ))

        return items[:8]  # Hard cap

    def _select_profile_facts(
        self,
        category: QuestionCategory,
        field: FormField,
    ) -> list[ContextItem]:
        """Select profile facts relevant to the question category."""
        items: list[ContextItem] = []
        
        # Category-specific fact extraction
        if category == QuestionCategory.CONTACT_PHONE:
            if self.profile.get("phone"):
                items.append(ContextItem("PROFILE", "phone", self.profile["phone"], 1.0, "direct_profile"))
            if self.profile.get("phone_country_code"):
                items.append(ContextItem("PROFILE", "phone_country_code", self.profile["phone_country_code"], 1.0, "direct_profile"))
                
        elif category == QuestionCategory.CONTACT_EMAIL:
            if self.profile.get("email"):
                items.append(ContextItem("PROFILE", "email", self.profile["email"], 1.0, "direct_profile"))
                
        elif category == QuestionCategory.NAME:
            if self.profile.get("first_name"):
                items.append(ContextItem("PROFILE", "first_name", self.profile["first_name"], 1.0, "direct_profile"))
            if self.profile.get("last_name"):
                items.append(ContextItem("PROFILE", "last_name", self.profile["last_name"], 1.0, "direct_profile"))
            if self.profile.get("name"):
                items.append(ContextItem("PROFILE", "full_name", self.profile["name"], 1.0, "direct_profile"))
                
        elif category in (QuestionCategory.COUNTRY_CODE, QuestionCategory.COUNTRY):
            if self.profile.get("phone_country_code"):
                items.append(ContextItem("PROFILE", "phone_country_code", self.profile["phone_country_code"], 1.0, "direct_profile"))
            if self.profile.get("current_country"):
                items.append(ContextItem("PROFILE", "current_country", self.profile["current_country"], 1.0, "direct_profile"))
            if self.profile.get("nationality"):
                items.append(ContextItem("PROFILE", "nationality", self.profile["nationality"], 1.0, "direct_profile"))
            if self.profile.get("citizenship"):
                items.append(ContextItem("PROFILE", "citizenship", self.profile["citizenship"], 1.0, "direct_profile"))
                
        elif category == QuestionCategory.STATE:
            if self.profile.get("current_state"):
                items.append(ContextItem("PROFILE", "current_state", self.profile["current_state"], 1.0, "direct_profile"))
            if self.profile.get("permanent_state"):
                items.append(ContextItem("PROFILE", "permanent_state", self.profile["permanent_state"], 1.0, "direct_profile"))
                
        elif category == QuestionCategory.CITY:
            if self.profile.get("current_city"):
                items.append(ContextItem("PROFILE", "current_city", self.profile["current_city"], 1.0, "direct_profile"))
            if self.profile.get("permanent_city"):
                items.append(ContextItem("PROFILE", "permanent_city", self.profile["permanent_city"], 1.0, "direct_profile"))
                
        elif category == QuestionCategory.LOCATION:
            if self.profile.get("location"):
                items.append(ContextItem("PROFILE", "location", self.profile["location"], 1.0, "direct_profile"))
            for k in ("current_city", "current_state", "current_country"):
                if self.profile.get(k):
                    items.append(ContextItem("PROFILE", k, self.profile[k], 0.9, "direct_profile"))
                    
        elif category == QuestionCategory.AUTHORIZATION:
            for k in ("work_authorized", "work_authorization", "authorized_to_work"):
                if self.profile.get(k):
                    items.append(ContextItem("PROFILE", k, str(self.profile[k]), 1.0, "direct_profile"))
            legal = self.profile.get("legal", {})
            if isinstance(legal, dict) and legal.get("work_authorized_in_india"):
                items.append(ContextItem("PROFILE", "work_authorized_in_india", "true", 1.0, "direct_profile"))
                
        elif category == QuestionCategory.SPONSORSHIP:
            if self.profile.get("sponsorship_required") is not None:
                items.append(ContextItem("PROFILE", "sponsorship_required", str(self.profile["sponsorship_required"]), 1.0, "direct_profile"))
            prefs = self.profile.get("application_preferences", {})
            if isinstance(prefs, dict) and prefs.get("requires_sponsorship") is not None:
                items.append(ContextItem("PROFILE", "requires_sponsorship", str(prefs["requires_sponsorship"]), 1.0, "direct_profile"))
                
        elif category == QuestionCategory.YEARS_TOTAL:
            if self.profile.get("experience_years"):
                items.append(ContextItem("PROFILE", "experience_years", str(self.profile["experience_years"]), 1.0, "direct_profile"))
                
        elif category == QuestionCategory.YEARS_SKILL:
            skill_exp = self.profile.get("skill_experience_years", {})
            if isinstance(skill_exp, dict):
                # Try to extract skill from question
                question_lower = field.question.lower()
                for skill, years in skill_exp.items():
                    if skill.lower() in question_lower:
                        items.append(ContextItem("PROFILE", f"skill_experience:{skill}", f"{years} years", 1.0, "skill_match"))
                # If no specific skill matched, add top skills
                if not items:
                    for skill, years in list(skill_exp.items())[:5]:
                        items.append(ContextItem("PROFILE", f"skill_experience:{skill}", f"{years} years", 0.8, "top_skill"))
                        
        elif category == QuestionCategory.SALARY:
            for k in ("current_ctc", "expected_ctc", "salary_expectation"):
                if self.profile.get(k):
                    items.append(ContextItem("PROFILE", k, str(self.profile[k]), 1.0, "direct_profile"))
                    
        elif category == QuestionCategory.NOTICE_PERIOD:
            for k in ("notice_period_days", "serving_notice_period", "availability"):
                if self.profile.get(k) is not None:
                    items.append(ContextItem("PROFILE", k, str(self.profile[k]), 1.0, "direct_profile"))
                    
        elif category in (QuestionCategory.EDUCATION, QuestionCategory.DEGREE):
            for k in ("education", "degree", "highest_qualification", "field_of_study", "major"):
                if self.profile.get(k):
                    items.append(ContextItem("PROFILE", k, str(self.profile[k]), 1.0, "direct_profile"))
                    
        elif category == QuestionCategory.SCHOOL:
            for k in ("university", "college", "institution", "university_short"):
                if self.profile.get(k):
                    items.append(ContextItem("PROFILE", k, str(self.profile[k]), 1.0, "direct_profile"))
                    
        elif category == QuestionCategory.SKILL:
            for k in ("skills", "programming_languages"):
                val = self.profile.get(k)
                if val:
                    if isinstance(val, list):
                        items.append(ContextItem("PROFILE", k, ", ".join(val[:20]), 1.0, "direct_profile"))
                    else:
                        items.append(ContextItem("PROFILE", k, str(val), 1.0, "direct_profile"))
                        
        elif category == QuestionCategory.REMOTE_HYBRID_ONSITE:
            prefs = self.profile.get("work_preferences", {})
            if isinstance(prefs, dict):
                for k in ("remote", "onsite", "hybrid", "willing_to_relocate"):
                    if prefs.get(k) is not None:
                        items.append(ContextItem("PROFILE", f"work_pref:{k}", str(prefs[k]), 1.0, "direct_profile"))
            # Also check top-level
            for k in ("remote_work", "onsite_work", "hybrid_work", "willing_to_relocate"):
                if self.profile.get(k) is not None:
                    items.append(ContextItem("PROFILE", k, str(self.profile[k]), 1.0, "direct_profile"))

        return items[:10]  # Cap

    def _select_job_facts(
        self,
        category: QuestionCategory,
        field: FormField,
    ) -> list[ContextItem]:
        """Select job facts relevant to the question category."""
        items: list[ContextItem] = []
        
        # Extract structured job info if available
        job_desc = self.job_data.get("description", "") or ""
        
        # Only include job facts for categories where job context is relevant
        relevant_categories = {
            QuestionCategory.YEARS_SKILL,
            QuestionCategory.SKILL,
            QuestionCategory.TECHNOLOGY,
            QuestionCategory.EXPERIENCE_DESCRIPTION,
            QuestionCategory.JOB_DESCRIPTION_MATCH,
            QuestionCategory.SALARY,
            QuestionCategory.REMOTE_HYBRID_ONSITE,
            QuestionCategory.LOCATION_PREFERENCE,
            QuestionCategory.WORK_PREFERENCE,
        }
        
        if category not in relevant_categories:
            return items
            
        # Extract key job attributes (simplified - in production would use NLP)
        if category in (QuestionCategory.YEARS_SKILL, QuestionCategory.SKILL, QuestionCategory.TECHNOLOGY):
            # Look for required skills/years in job description
            skills_found = []
            for skill in self.profile.get("skills", [])[:15]:
                if skill.lower() in job_desc.lower():
                    skills_found.append(skill)
            if skills_found:
                items.append(ContextItem("JOB", "required_skills", ", ".join(skills_found[:10]), 0.8, "job_desc_extraction"))
                
        if category == QuestionCategory.SALARY:
            # Job may mention salary range
            if "salary" in job_desc.lower() or "compensation" in job_desc.lower():
                items.append(ContextItem("JOB", "salary_mentioned", "Job description mentions compensation", 0.6, "job_desc_extraction"))
                
        if category == QuestionCategory.REMOTE_HYBRID_ONSITE:
            remote_terms = ["remote", "hybrid", "onsite", "on-site", "work from home"]
            for term in remote_terms:
                if term in job_desc.lower():
                    items.append(ContextItem("JOB", "work_arrangement", f"Job mentions {term}", 0.7, "job_desc_extraction"))
                    break
                    
        if category == QuestionCategory.LOCATION_PREFERENCE:
            if "location" in job_desc.lower():
                items.append(ContextItem("JOB", "location", "Job description mentions location", 0.6, "job_desc_extraction"))
                
        return items[:5]

    def _select_related_fields(
        self,
        field: FormField,
        category: QuestionCategory,
        related_resolutions: dict[str, str],
    ) -> list[ContextItem]:
        """Select semantically related previously-resolved fields."""
        items: list[ContextItem] = []
        
        # Define semantic relationships
        relations = {
            QuestionCategory.SPONSORSHIP: ["work_authorization", "authorized_to_work", "legally_authorized"],
            QuestionCategory.AUTHORIZATION: ["sponsorship_required", "visa_sponsorship", "requires_sponsorship"],
            QuestionCategory.YEARS_SKILL: ["primary_skill", "skills", "technical_skills", "programming_language"],
            QuestionCategory.LOCATION_PREFERENCE: ["current_location", "city", "state", "country", "willing_to_relocate"],
            QuestionCategory.REMOTE_HYBRID_ONSITE: ["willing_to_relocate", "location_preference", "work_preference"],
        }
        
        related_keys = relations.get(category, [])
        
        for key in related_keys:
            for resolved_q, answer in related_resolutions.items():
                if key in resolved_q.lower() and answer:
                    items.append(ContextItem(
                        "RELATED_FIELD",
                        key,
                        f"{resolved_q} = {answer}",
                        0.9,
                        f"related_field:{key}",
                    ))
                    
        return items[:5]

    def _normalize_question(self, question: str) -> str:
        """Normalize question for matching."""
        import re
        return re.sub(r"[^a-z0-9]+", "_", question.lower().strip()).strip("_")

    def _apply_budgets(self, pack: ContextPack) -> None:
        """Apply context budgets with prioritization."""
        # Priority order (never drop question or options)
        # 1. question (always included)
        # 2. options (always included for select/radio)
        # 3. direct profile facts
        # 4. direct knowledge match
        # 5. related form fields
        # 6. relevant job facts
        # 7. broader context
        
        # Calculate current sizes
        def count_chars(items: list[ContextItem]) -> int:
            return sum(len(item.fact) + len(item.category) + 20 for item in items)
        
        # Trim each section to budget
        for section, budget in [
            ("profile_facts", CONTEXT_BUDGETS["profile_facts"]),
            ("job_facts", CONTEXT_BUDGETS["job_facts"]),
            ("knowledge_candidates", CONTEXT_BUDGETS["knowledge"]),
            ("related_fields", CONTEXT_BUDGETS["related_fields"]),
        ]:
            items = getattr(pack, section)
            total = count_chars(items)
            if total > budget:
                # Keep highest confidence items first
                items.sort(key=lambda x: -x.confidence)
                kept = []
                running = 0
                for item in items:
                    item_size = len(item.fact) + len(item.category) + 20
                    if running + item_size <= budget:
                        kept.append(item)
                        running += item_size
                    else:
                        break
                setattr(pack, section, kept)

    def to_prompt(self, pack: ContextPack) -> str:
        """Serialize ContextPack to structured prompt for LLM."""
        parts = []
        
        parts.append("SYSTEM:")
        parts.append("You are a precise job-application form resolver.")
        parts.append("Use ONLY the supplied facts below.")
        parts.append("Never invent facts not in the context.")
        if pack.options:
            parts.append("For select/radio: choose ONLY from the available options listed.")
        parts.append("If insufficient evidence exists, return UNRESOLVED.")
        parts.append("")
        
        parts.append(f"QUESTION: {pack.question}")
        parts.append(f"FIELD TYPE: {pack.field_kind.value}")
        parts.append(f"REQUIRED: {pack.required}")
        parts.append(f"CATEGORY: {pack.category.value}")
        parts.append("")
        
        if pack.options:
            parts.append("AVAILABLE OPTIONS:")
            for i, opt in enumerate(pack.options):
                label = opt.label or opt.value
                parts.append(f"  {i+1}. {label} (value: {opt.value})")
            parts.append("")
        
        if pack.form_context:
            parts.append(f"FORM CONTEXT: {pack.form_context}")
            parts.append("")
            
        if pack.profile_facts:
            parts.append("RELEVANT PROFILE FACTS:")
            for item in pack.profile_facts:
                parts.append(f"  [{item.source}] {item.category}: {item.fact}")
            parts.append("")
            
        if pack.knowledge_candidates:
            parts.append("RELEVANT KNOWLEDGE:")
            for item in pack.knowledge_candidates:
                parts.append(f"  [{item.source}] {item.category}: {item.fact} (confidence: {item.confidence:.2f})")
            parts.append("")
            
        if pack.job_facts:
            parts.append("RELEVANT JOB CONTEXT:")
            for item in pack.job_facts:
                parts.append(f"  [{item.source}] {item.category}: {item.fact}")
            parts.append("")
            
        if pack.related_fields:
            parts.append("RELATED FORM ANSWERS:")
            for item in pack.related_fields:
                parts.append(f"  [{item.source}] {item.fact}")
            parts.append("")
            
        parts.append("TASK:")
        parts.append("Return the single correct answer in the required JSON format.")
        
        prompt = "\n".join(parts)
        pack.prompt_chars = len(prompt)
        # Rough token estimate
        pack.prompt_tokens = pack.prompt_chars // 4
        
        return prompt