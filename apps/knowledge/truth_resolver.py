"""Truth-first resolution pipeline (contract §21).

1. Normalize question
2. Classify question type (AnswerMode)
3. Retrieve semantic question matches (via question_mapping)
4. Retrieve candidate facts
5. Retrieve application/job context (caller-supplied)
6. Apply deterministic rules
7. Generate candidate answer
8. Run contradiction validator
9. Run confidence validator
10. Apply answer-mode policy
11. Auto-fill / verify / ask user
12. Record provenance
"""
from __future__ import annotations

from typing import Any

from apps.knowledge.answering_policy import (
    AnswerMode,
    AnswerProvenance,
    LOCATION_FACTS,
    answer_location_question,
    classify_answer_mode,
    detect_sensitive,
    has_experience,
    may_auto_submit,
    rank_projects_for_technology,
    safety_gate,
)
from apps.knowledge.question_mapping import map_question_to_facts


CANONICAL_ANSWERS: dict[str, tuple[str, list[str], float, str]] = {
    # key: (answer, fact_keys, confidence, reason)
    "currently_employed": ("Yes", ["employment.currently_employed"], 1.0,
                           "Software Developer — Ecera Systems July 2026 – Present"),
    "current_role": ("Software Developer", ["employment.current_role"], 0.95,
                     "CV current role"),
    "current_company": ("Ecera Systems", ["employment.current_company"], 0.95,
                        "CV current employer"),
    "current_role_start": ("July 2026", ["employment.current_role"], 1.0,
                           "Current employment fact start July 2026"),
    "degree": ("Bachelor of Technology in Computer Science and Engineering",
                ["education.degree"], 0.95, "CV degree"),
    "university": ("Indian Institute of Technology (IIT), Bhilai",
                   ["education.institution"], 0.95, "CV institution"),
    "project.brom.has_payments": ("Yes", ["project.brom.has_payments"], 0.95,
                                  "Brom project has payments"),
}


def resolve_truth(question: str, *, job_context: dict[str, Any] | None = None,
                  allowed_options: list[str] | None = None,
                  field_kind: str = "") -> AnswerProvenance:
    """Deterministic truth-first resolver. Never invents personal facts."""
    mode, mode_reason = classify_answer_mode(question, field_kind=field_kind)
    fact_keys, map_reason = map_question_to_facts(question)
    ql = question.lower()

    if mode == AnswerMode.DO_NOT_ANSWER:
        return AnswerProvenance(answer="", source="system", confidence=0.0,
                                reason="DO_NOT_ANSWER placeholder",
                                answer_mode=mode, warnings=["excluded"])

    if mode == AnswerMode.ASK_USER:
        sensitive = detect_sensitive(question)
        return AnswerProvenance(
            answer="", source="user_required", confidence=0.0,
            reason=f"ASK_USER: {mode_reason}" + (f" sensitive={sensitive}" if sensitive else ""),
            answer_mode=mode, fact_keys=fact_keys,
            warnings=["requires user input; never invent"],
        )

    if mode == AnswerMode.JOB_CONTEXT:
        if not job_context:
            return AnswerProvenance(
                answer="", source="job_context_generation", confidence=0.0,
                reason="JOB_CONTEXT needs company/role/JD; none supplied",
                answer_mode=mode, fact_keys=fact_keys,
                warnings=["generate per-application from JD + profile"],
            )
        company = str(job_context.get("company", "") or "")
        role = str(job_context.get("role", "") or "")
        draft = (f"Tailored for {role} at {company} — generated from candidate "
                 f"profile + JD at application time (not stored generically).")
        gate = safety_gate(question=question, answer=draft, answer_mode=mode,
                           confidence=0.92, has_source=True,
                           is_company_specific=True,
                           company_matches=bool(company and company.lower() in draft.lower() or company),
                           allowed_options=allowed_options)
        return AnswerProvenance(
            answer=draft, source="job_context_generation",
            confidence=0.92, fact_keys=fact_keys,
            reason=f"JOB_CONTEXT {mode_reason}; {map_reason}",
            answer_mode=mode,
            application_id=job_context.get("application_id"),
            warnings=[] if gate.ok else gate.failures,
        )

    # Location (§3)
    if any(k.startswith(("current_living", "college", "permanent_home", "birth")) for k in fact_keys):
        ans, ctx, conf = answer_location_question(question)
        if not ans:
            return AnswerProvenance(answer="", source="user_required",
                                    confidence=0.0, fact_keys=fact_keys,
                                    reason="PIN/ZIP not in CV → ASK_USER",
                                    answer_mode=AnswerMode.ASK_USER,
                                    warnings=["never invent postal codes"])
        gate = safety_gate(question=question, answer=ans, answer_mode=mode,
                           confidence=conf, has_source=True,
                           allowed_options=allowed_options)
        final_mode = mode if gate.ok else AnswerMode.VERIFY
        return AnswerProvenance(answer=ans, source="candidate_fact",
                                fact_keys=fact_keys, confidence=conf,
                                reason=f"location context={ctx}; {map_reason}",
                                answer_mode=final_mode,
                                warnings=[] if gate.ok else gate.failures)

    # Canonical direct answers
    for key, (ans, fkeys, conf, why) in CANONICAL_ANSWERS.items():
        if set(fkeys) & set(fact_keys):
            # Only when the question actually asks for that concept.
            gate = safety_gate(question=question, answer=ans, answer_mode=mode,
                               confidence=conf, has_source=True,
                               allowed_options=allowed_options)
            final_mode = mode if gate.ok else AnswerMode.VERIFY
            return AnswerProvenance(answer=ans, source="candidate_fact",
                                    fact_keys=fkeys, confidence=conf,
                                    reason=f"{why}; {mode_reason}",
                                    answer_mode=final_mode,
                                    warnings=[] if gate.ok else gate.failures)

    # Technology has_experience (§8)
    import re
    tech_hit = re.search(
        r"(c\+\+|python|javascript|typescript|sql|react\.?j?s?|next\.js|fastapi|django|"
        r"postgresql|mongodb|redis|neo4j|docker|linux|rag|langchain|ollama|bm25|cuda|"
        r"aws|terraform|\bgo\b|golang|rust|scala|spark|swift|spring boot|kubernetes|k8s)",
        ql)
    if tech_hit:
        from apps.knowledge.answering_policy import normalize_tech as _n
        tech = _n(tech_hit.group(0))
        verdict = has_experience(tech)
        if verdict is True:
            projects = rank_projects_for_technology(tech)
            ans = "Yes"
            if re.search(r"\bdescribe\b|\byears\b", ql):
                ans = f"Yes — {projects[0]}"
            gate = safety_gate(question=question, answer=ans, answer_mode=mode,
                               confidence=0.95, has_source=True,
                               allowed_options=allowed_options)
            return AnswerProvenance(answer=ans, source="candidate_fact",
                                    fact_keys=[f"skill.{tech}"], confidence=0.95,
                                    reason=f"{tech} explicitly in CV; strongest: {projects[0]}",
                                    answer_mode=mode if gate.ok else AnswerMode.VERIFY,
                                    warnings=[] if gate.ok else gate.failures)
        elif verdict is False:
            if re.search(r"\byears\b|\bhow many\b", ql):
                ans = "0"
            else:
                ans = "No"
            gate = safety_gate(question=question, answer=ans, answer_mode=mode,
                               confidence=0.95, has_source=True,
                               allowed_options=allowed_options)
            return AnswerProvenance(answer=ans, source="candidate_fact",
                                    fact_keys=[f"skill.{tech}"], confidence=0.95,
                                    reason=f"{tech} not in CV (§8) → no experience",
                                    answer_mode=mode if gate.ok else AnswerMode.VERIFY,
                                    warnings=[] if gate.ok else gate.failures)

    # Default: VERIFY with mapping context, never invent.
    return AnswerProvenance(answer="", source="needs_review", confidence=0.0,
                            fact_keys=fact_keys,
                            reason=f"VERIFY: {mode_reason}; {map_reason}",
                            answer_mode=AnswerMode.VERIFY,
                            warnings=["resolve dynamically from facts/context before submit"])
