"""Question → canonical fact-key mapping (contract §§3, 15).

Questions resolve to facts, never to independent static truth.
Each mapping returns the canonical fact keys plus the context needed
to select the active/temporal fact.
"""
from __future__ import annotations

import re

from apps.knowledge.answering_policy import (
    resolve_location_context,
    normalize_tech,
)


def map_question_to_facts(question: str) -> tuple[list[str], str]:
    """Return (fact_keys, mapping_reason) for a question."""
    ql = (question or "").lower()

    # Locations (§3)
    if re.search(r"\bcity\b|\blocation\b|\bbased\b|\blive\b|\blocated\b|"
                 r"\bstate\b|\bcountry\b|\bresidence\b|\bborn\b|"
                 r"\bpermanent\b|\bcollege\b|\buniversity.*location\b", ql):
        ctx = resolve_location_context(question)
        prefix = {
            "current_living": "current_living",
            "college": "college",
            "permanent_home": "permanent_home",
            "birthplace": "birth",
        }[ctx]
        if "country" in ql and "city" not in ql and "state" not in ql:
            return [f"{prefix}_country"], f"location context={ctx}"
        if "state" in ql and "city" not in ql:
            return [f"{prefix}_state"], f"location context={ctx}"
        if "city" in ql and "state" not in ql and "country" not in ql:
            return [f"{prefix}_city"], f"location context={ctx}"
        return [f"{prefix}_city", f"{prefix}_state", f"{prefix}_country"], \
            f"location context={ctx}"

    # Current employment (§24)
    if re.search(r"\bcurrently employed\b", ql):
        return ["employment.currently_employed"], "current employment fact"
    if re.search(r"\bcurrent (company|employer|organisation|organization)\b", ql):
        return ["employment.current_company"], "current employer fact"
    if re.search(r"\bcurrent (role|job title|designation|position|title)\b", ql):
        return ["employment.current_role"], "current role fact"
    if re.search(r"\bwhen did you start your current role\b|\bcurrent role start\b", ql):
        return ["employment.current_role", "employment.current_company"], \
            "employment start fact July 2026"
    if re.search(r"\bwork for\b|\bcompany do you\b", ql):
        return ["employment.current_company"], "company question"

    # Education
    if re.search(r"\bdegree\b|\bqualification\b", ql):
        return ["education.degree"], "education fact"
    if re.search(r"\buniversity\b|\bcollege\b|\bschool\b|\binstitution\b", ql):
        return ["education.institution"], "education fact"

    # Skills / experience (§§4, 8, 9)
    m = re.search(r"\b(python|c\+\+|javascript|typescript|sql|react|next\.js|"
                  r"fastapi|django|postgresql|mongodb|redis|neo4j|docker|linux|"
                  r"rag|langchain|ollama|bm25|cuda|tailwind|framer|gsap|"
                  r"aws|terraform|go|rust|scala|spark|swift|spring boot|kubernetes|k8s)\b", ql)
    if m and re.search(r"\bexperience\b|\byears?\b|\bknow\b|\bhave\b|\bfamiliar\b|\bproficient\b", ql):
        tech = normalize_tech(m.group(0))
        return [f"skill.{tech}"], f"skill fact for {tech}"

    # Projects (§9)
    if re.search(r"\brag\b|\bneo4j\b|\bbm25\b|\blangchain\b", ql):
        return ["project.causal_ai.summary"], "Causal AI project"
    if re.search(r"\bpayment\b|\bbrom\b|\bexpense\b", ql):
        return ["project.brom.summary", "project.brom.has_payments"], "Brom project"
    if re.search(r"\bmicroservices\b|\bcampus platform\b", ql):
        return ["internship.summary"], "internship microservices"
    if re.search(r"\blms\b|\bjob.*platform\b", ql):
        return ["employment.current_summary"], "current role summary"

    # Achievements (§10)
    if re.search(r"\b600\b|\balgorithmic\b|\bleetcode\b.*\bstreak\b|\b2000\b", ql):
        return ["achievement.algorithmic_problems",
                "achievement.leetcode_streak",
                "achievement.internal_users"], "CV-backed numbers"

    # Contact / identity
    if re.search(r"\bfirst name\b", ql):
        return ["identity.full_name"], "identity"
    if re.search(r"\blast name\b", ql):
        return ["identity.full_name"], "identity"
    if re.search(r"\bfull name\b|\byour name\b", ql):
        return ["identity.full_name"], "identity"
    if re.search(r"\bemail\b", ql):
        return ["contact.email"], "contact"
    if re.search(r"\bphone\b", ql):
        return ["contact.phone", "contact.phone_country_code"], "contact"

    return [], "no canonical mapping (VERIFY/ASK_USER/JOB_CONTEXT)"


def map_question_to_concept(question: str) -> tuple[str, str, str]:
    """Match a question against the compiled ontology's concept matchers.

    Returns ``(canonical_id, source_type, source_key)``. The answer
    source is the ontology's own answer source for that concept, so a
    provider adapter never has to invent one. ``canonical_id`` is the
    empty string when no concept matched (the question is then
    unresolved and must not be auto-filled).
    """
    from apps.knowledge.compilation.rules import CONCEPTS

    ql = (question or "").lower().strip()
    if not ql:
        return "", "", ""
    for spec in CONCEPTS:
        for pattern in spec.matchers:
            try:
                if re.search(pattern, ql):
                    return spec.canonical_id, spec.source_type, spec.source_key
            except re.error:
                continue
    return "", "", ""
