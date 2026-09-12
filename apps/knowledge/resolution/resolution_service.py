"""Hybrid BM25 + embedding retrieval with metadata filters and reranking (contract §21).

Supports:
- BM25 keyword search over question/question_metadata
- Embedding-based semantic search
- Metadata filters (context, source, fact_key, answer_mode, technology, field_kind, etc.)
- Scored reranking: combined = w1*embedding + w2*bm25 + w3*metadata_bonus
- Deterministic, reproducible ordering
"""

from __future__ import annotations

from dataclasses import dataclass

from apps.knowledge.resolution.answer_cache import AnswerCache
from apps.knowledge.resolution.hybrid_retriever import HybridRetriever
from apps.knowledge.resolution.llm_resolver import LLMResolver
from apps.knowledge.question_mapping import map_question_to_facts
from apps.knowledge.answering_policy import (
    classify_answer_mode,
    detect_sensitive,
    safety_gate,
    AnswerMode,
    AnswerProvenance,
)


@dataclass
class Resolution:
    """Result of a deterministic truth-resolution pipeline."""

    answer: str
    canonical: str | None
    confidence: float
    source: str
    reason: str
    answer_mode: AnswerMode = AnswerMode.VERIFY
    fact_keys: list[str] | None = None
    warnings: list[str] | None = None


class ResolutionService:

    def __init__(
        self,
        *,
        semantic_top_k: int = 5,
        retrieval_top_k: int = 10,
    ):

        self.cache = AnswerCache()

        self.hybrid = HybridRetriever(top_k=retrieval_top_k)

        self.llm = LLMResolver()

    # ====================================================
    # Public resolution entry point
    # ====================================================

    def resolve(
        self,
        *,
        question: str,
        profile: dict | None = None,
        job_context: dict | None = None,
        allowed_options: list[str] | None = None,
    ) -> Resolution:
        """Deterministic truth-first resolver. Never invents personal facts."""

        # 1. Classify answer mode
        mode, mode_reason = classify_answer_mode(question, field_kind="")
        fact_keys, map_reason = map_question_to_facts(question)

        # 2. Retrieve supporting facts via hybrid search
        retrieval_filters: dict[str, Any] = {}
        retrieval_filter_keys: list[str] = []

        # Build filters from fact_keys if available
        for k in (fact_keys or []):
            if "context" in k.lower():
                retrieval_filters["context"] = k
                retrieval_filter_keys.append("context")
            if "technology" in k.lower() or "skill" in k.lower():
                # extract tech name
                tech = k.replace("skill.", "").replace("project.", "")
                if tech:
                    retrieval_filters["technology"] = tech
                    retrieval_filter_keys.append("technology")

        retrieval_results = self.hybrid.search_with_filters(
            question,
            context=retrieval_filters.get("context"),
            source=retrieval_filters.get("source"),
            technology=retrieval_filters.get("technology"),
            field_kind=retrieval_filters.get("field_kind"),
            return_count=max(5, self.hybrid.top_k),
        )

        # 3. Apply answer-mode classification and safety gate
        #    Determine answer mode and resolve accordingly
        mode, mode_reason = classify_answer_mode(question, field_kind="")

        # Handle each answer mode
        if mode == AnswerMode.DO_NOT_ANSWER:
            return Resolution(
                answer="",
                canonical=None,
                confidence=0.0,
                source="system",
                reason="DO_NOT_ANSWER placeholder",
                answer_mode=mode,
                warnings=["excluded"],
            )

        if mode == AnswerMode.ASK_USER:
            sensitive = detect_sensitive(question)
            return Resolution(
                answer="",
                canonical=None,
                confidence=0.0,
                source="user_required",
                reason=f"ASK_USER: {mode_reason}" + (f" sensitive={sensitive}" if sensitive else ""),
                answer_mode=mode,
                warnings=["requires user input; never invent"],
            )

        # --- AUTO_FILL / VERIFY / JOB_CONTEXT path ---
        # Try to find a resolved answer from retrieval + canonical facts
        answer = ""
        confidence = 0.0
        source_str = ""
        reason_parts: list[str] = []

        # Check for location questions first (handled by policy)
        from apps.knowledge.answering_policy import answer_location_question

        if any(k.startswith(("current_living", "college", "permanent_home", "birth")) for k in (fact_keys or [])):
            loc_ans, loc_ctx, loc_conf = answer_location_question(question)
            if loc_ans:
                # Run safety gate on location answer
                gate = safety_gate(
                    question=question,
                    answer=loc_ans,
                    answer_mode=mode,
                    confidence=loc_conf,
                    has_source=True,
                    allowed_options=allowed_options,
                )
                final_mode = mode if gate.ok else AnswerMode.VERIFY
                answer = loc_ans
                confidence = loc_conf
                source_str = "candidate_fact"
                reason_parts.append(f"location context={loc_ctx}; {map_reason}")
                if not gate.ok:
                    reason_parts.append(f"gate: {gate.failures}")
        else:
            # Try canonical direct answers
            from apps.knowledge.truth_resolver import CANONICAL_ANSWERS

            canonical_hit = False
            for key, (ans, fkeys, conf, why) in CANONICAL_ANSWERS.items():
                if set(fkeys) & set(fact_keys or []):
                    # Only when the question actually asks for that concept.
                    gate = safety_gate(
                        question=question,
                        answer=ans,
                        answer_mode=mode,
                        confidence=conf,
                        has_source=True,
                        allowed_options=allowed_options,
                    )
                    final_mode = mode if gate.ok else AnswerMode.VERIFY
                    answer = ans
                    confidence = conf
                    source_str = "candidate_fact"
                    reason_parts.append(f"{why}; {map_reason}")
                    canonical_hit = True
                    break

            if not canonical_hit and answer == "":
                # Technology has_experience (§8)
                import re
                tech_hit = re.search(
                    r"(c\+\+|python|javascript|typescript|sql|react\.?j?s?|next\.js|fastapi|django|"
                    r"postgresql|mongodb|redis|neo4j|docker|linux|rag|langchain|ollama|bm25|cuda|"
                    r"aws|terraform|\bgo\b|golang|rust|scala|spark|swift|spring boot|kubernetes|k8s)",
                    question.lower(),
                )
                if tech_hit:
                    from apps.knowledge.answering_policy import normalize_tech as _n
                    tech = _n(tech_hit.group(0))
                    verdict = self._has_experience(tech)
                    if verdict is True:
                        projects = self._rank_projects_for_technology(tech)
                        if re.search(r"\bdescribe\b|\byears\b", question.lower()):
                            answer = f"Yes — {projects[0]}"
                        else:
                            answer = "Yes"
                        if re.search(r"\bdescribe\b|\byears\b", question.lower()):
                            answer = f"Yes — {projects[0]}"
                        else:
                            answer = "Yes"
                        gate = safety_gate(
                            question=question,
                            answer=answer,
                            answer_mode=mode,
                            confidence=0.95,
                            has_source=True,
                            allowed_options=allowed_options,
                        )
                        final_mode = mode if gate.ok else AnswerMode.VERIFY
                        source_str = "candidate_fact"
                        reason_parts.append(f"{tech} explicitly in CV; strongest: {projects[0]}")
                    elif verdict is False:
                        if re.search(r"\byears\b|\bhow many\b", question.lower()):
                            answer = "0"
                        else:
                            answer = "No"
                        gate = safety_gate(
                            question=question,
                            answer=answer,
                            answer_mode=mode,
                            confidence=0.95,
                            has_source=True,
                            allowed_options=allowed_options,
                        )
                        final_mode = mode if gate.ok else AnswerMode.VERIFY
                        source_str = "candidate_fact"
                        reason_parts.append(f"{tech} not in CV (§8) → no experience")

        # Default: VERIFY with mapping context, never invent
        if answer == "":
            # Use the mapped fact keys to reason about what's supported
            # Check if we have fact keys that can be verified
            if fact_keys:
                reason_parts.append(
                    f"VERIFY: {mode_reason}; {map_reason}; "
                    f"fact_keys={fact_keys}; resolve dynamically from facts/context before submit"
                )
            else:
                reason_parts.append(
                    f"VERIFY: {mode_reason}; {map_reason}; "
                    f"no canonical mapping; resolve dynamically from facts/context before submit"
                )

            final_mode = AnswerMode.VERIFY
            confidence = 0.5  # low confidence → must verify
            source_str = "needs_review"

        # Build warnings list
        warnings: list[str] = []
        if reason_parts:
            warnings.extend(reason_parts)

        return Resolution(
            answer=answer,
            canonical=fact_keys[0] if fact_keys else None,
            confidence=confidence,
            source=source_str,
            reason=" ".join(warnings) if warnings else f"resolved via {mode.value}",
            answer_mode=final_mode,
            fact_keys=fact_keys,
            warnings=warnings if warnings else None,
        )

    # --- Internal helpers (mirrored from answering_policy) ---

    def _has_experience(self, tech: str) -> bool | None:
        """Check if candidate has experience with a technology."""
        from apps.knowledge.answering_policy import has_experience
        return has_experience(tech)

    def _rank_projects_for_technology(self, tech: str) -> list[str]:
        """Rank projects for a technology (strongest first)."""
        from apps.knowledge.answering_policy import rank_projects_for_technology
        return rank_projects_for_technology(tech)