from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict
from pathlib import Path

from .normalize import normalize_text
from .rules import (
    COMPANY_SPECIFIC_RULES,
    CONCEPTS,
    DISPOSITION_UNIQUE_RULES,
    DO_NOT_MERGE,
    EXTRA_ALIASES,
    IGNORE_RULES,
    JOB_SPECIFIC_PATTERNS,
    NOISE_RULES,
)

COMPILER_VERSION = "1.0.0"
ONTOLOGY_VERSION = "1.0.0"

DISPOSITIONS = {
    "CANONICAL", "MERGED", "DERIVED", "IGNORE", "NOISE",
    "JOB_SPECIFIC", "COMPANY_SPECIFIC", "UNIQUE", "UNRESOLVED",
}

CATEGORIES = {
    "PERSONAL", "CONTACT", "LOCATION", "EDUCATION", "EXPERIENCE",
    "SKILLS", "EMPLOYMENT", "COMPENSATION", "AVAILABILITY", "LEGAL",
    "WORK_AUTHORIZATION", "SPONSORSHIP", "RELOCATION", "REMOTE_WORK",
    "DEMOGRAPHIC", "TECHNICAL", "JOB_SPECIFIC", "COMPANY_SPECIFIC", "OTHER",
}

VALUE_TYPES = {
    "TEXT", "NUMBER", "BOOLEAN", "DATE", "LOCATION", "ENUM",
    "MULTI_ENUM", "LIST", "URL", "EMAIL", "PHONE", "UNKNOWN",
}

SOURCE_TYPES = {
    "PROFILE_FIELD", "PROFILE_DERIVED", "REUSABLE_KNOWLEDGE",
    "JOB_CONTEXT", "COMPANY_CONTEXT", "USER_INPUT_REQUIRED",
    "SPECIAL_HANDLER", "NONE",
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _extract_parameters(spec, normalized: str) -> dict:
    params: dict = {}
    if "skill" in spec.parameters:
        pats = {
            "skill_experience": [
                r"how many years of hands.?on experience do you have in (.+?)$",
                r"how many years of hands.?on experience do you have with (.+?)$",
                r"how many years of (.+?) experience",
                r"how many years of (.+?) exp\b",
                r"experience you are having as a (.+?)$",
                r"how ma[ny]+ experience do you have in (.+?)$",
                r"describe your experience with (.+?)(?: including|$)",
                r"describe your hands.?on experience working with (.+?)(?: and the applications|$)",
                r"do you have experience working in (.+?)(?: 1 none|$)",
            ],
            "self_rating": [
                r"expertise in (.+?)$",
                r"out of 5 in (.+?)$",
                r"rate yourself on (.+?) on 1 10$",
                r"coding skills",
            ],
        }.get(spec.canonical_id, [])
        for p in pats:
            m = re.search(p, normalized)
            if m:
                if m.groups():
                    params["skill"] = m.group(1).strip()
                else:
                    params["skill"] = "general coding"
                break
    if "language" in spec.parameters:
        for p in [r"proficiency in (.+?)$", r"niveau en (.+?)$", r"english speaking skills"]:
            m = re.search(p, normalized)
            if m:
                params["language"] = m.group(1) if m.groups() else "English"
                break
    if "skill" not in params and spec.parameters == ("skill",):
        params["skill"] = "unspecified"
    if "language" not in params and spec.parameters == ("language",):
        params["language"] = "unspecified"
    return params


def compile_questions(questions: list[dict], harvest_run_id: str) -> dict:
    alias_map: dict[str, str] = {}
    dispositions: list[dict] = []
    concepts: dict[str, dict] = {}
    parameters: dict[str, dict] = {}
    answer_sources: dict[str, dict] = {}
    ignore_rules_out: list[dict] = []
    unresolved: list[dict] = []
    merge_audit: list[dict] = []

    for spec in CONCEPTS:
        concepts[spec.canonical_id] = {
            "canonical_id": spec.canonical_id,
            "name": spec.name,
            "category": spec.category,
            "description": spec.description,
            "value_type": spec.value_type,
            "answer_scope": spec.answer_scope,
            "status": "active",
            "confidence": spec.confidence,
            "created_by": "compiler",
            "compiler_version": COMPILER_VERSION,
            "raw_variants": 0,
            "occurrences": 0,
        }
        answer_sources[spec.canonical_id] = {
            "canonical_id": spec.canonical_id,
            "source_type": spec.source_type,
            "source_key": spec.source_key,
        }
        if spec.parameters:
            parameters[spec.canonical_id] = {
                "canonical_id": spec.canonical_id,
                "parameters": [
                    {"name": p, "extraction": "regex", "required": True}
                    for p in spec.parameters
                ],
            }

    counts = {"CANONICAL": 0, "IGNORE": 0, "NOISE": 0, "JOB_SPECIFIC": 0,
              "COMPANY_SPECIFIC": 0, "UNIQUE": 0, "UNRESOLVED": 0}
    occ = {"CANONICAL": 0, "IGNORE": 0, "NOISE": 0, "JOB_SPECIFIC": 0,
           "COMPANY_SPECIFIC": 0, "UNIQUE": 0, "UNRESOLVED": 0}

    ordered = sorted(questions, key=lambda q: normalize_text(q.get("normalized_question") or q.get("canonical_question", "")))

    for q in ordered:
        raw = q.get("canonical_question") or q.get("raw_question") or ""
        norm = normalize_text(q.get("normalized_question") or raw)
        occurrences = int(q.get("total_occurrences", 0))
        qid = ",".join(sorted(q.get("applications", []) or ["unknown"])[:3]) + ":" + hashlib.sha1(raw.encode()).hexdigest()[:8]

        rule_hit = None
        for r in IGNORE_RULES:
            if re.search(r["pattern"], norm):
                rule_hit = ("IGNORE", r["reason"])
                break
        if rule_hit is None:
            for r in NOISE_RULES:
                if re.search(r["pattern"], norm):
                    rule_hit = ("NOISE", r["reason"])
                    break
        if rule_hit is None:
            for r in COMPANY_SPECIFIC_RULES:
                if re.search(r["pattern"], norm):
                    rule_hit = ("COMPANY_SPECIFIC", r["reason"])
                    break

        if rule_hit:
            disp, reason = rule_hit
            dispositions.append({
                "raw_question": raw, "normalized_question": norm,
                "disposition": disp, "canonical_id": None,
                "confidence": 1.0, "reason": reason,
                "compiler_version": COMPILER_VERSION, "occurrences": occurrences,
            })
            ignore_rules_out.append({"raw_question": raw, "disposition": disp, "reason": reason})
            counts[disp] += 1
            occ[disp] += occurrences
            continue

        job_specific = any(re.search(p, norm) for p in JOB_SPECIFIC_PATTERNS)
        if job_specific:
            dispositions.append({
                "raw_question": raw, "normalized_question": norm,
                "disposition": "JOB_SPECIFIC", "canonical_id": None,
                "confidence": 1.0, "reason": "role_specific_free_text",
                "compiler_version": COMPILER_VERSION, "occurrences": occurrences,
            })
            counts["JOB_SPECIFIC"] += 1
            occ["JOB_SPECIFIC"] += occurrences
            continue

        unique_hit = None
        for r in DISPOSITION_UNIQUE_RULES:
            if re.search(r["pattern"], norm):
                unique_hit = r
                break
        if unique_hit:
            dispositions.append({
                "raw_question": raw, "normalized_question": norm,
                "disposition": "UNIQUE", "canonical_id": None,
                "confidence": 1.0, "reason": unique_hit["reason"],
                "compiler_version": COMPILER_VERSION, "occurrences": occurrences,
            })
            counts["UNIQUE"] += 1
            occ["UNIQUE"] += occurrences
            continue

        matched = None
        for spec in CONCEPTS:
            if any(re.search(m, norm) for m in spec.matchers):
                matched = spec
                break

        if matched is None:
            dispositions.append({
                "raw_question": raw, "normalized_question": norm,
                "disposition": "UNRESOLVED", "canonical_id": None,
                "confidence": 0.0, "reason": "no_concept_match",
                "compiler_version": COMPILER_VERSION, "occurrences": occurrences,
            })
            counts["UNRESOLVED"] += 1
            occ["UNRESOLVED"] += occurrences
            unresolved.append({"raw_question": raw, "normalized_question": norm, "occurrences": occurrences})
            continue

        params = _extract_parameters(matched, norm)
        dispositions.append({
            "raw_question": raw, "normalized_question": norm,
            "disposition": "CANONICAL", "canonical_id": matched.canonical_id,
            "confidence": matched.confidence, "reason": "semantic_concept_match",
            "compiler_version": COMPILER_VERSION, "occurrences": occurrences,
            "parameters": params,
        })
        concepts[matched.canonical_id]["raw_variants"] += 1
        concepts[matched.canonical_id]["occurrences"] += occurrences
        alias_map[norm] = matched.canonical_id
        if params:
            parameters[matched.canonical_id]["examples"] = parameters[matched.canonical_id].get("examples", [])
            parameters[matched.canonical_id]["examples"].append({"raw": raw, "parameters": params})
        merge_audit.append({
            "raw_question": raw,
            "canonical_id": matched.canonical_id,
            "confidence": matched.confidence,
            "reason": "Same semantic intent and answer type.",
            "compiler_version": COMPILER_VERSION,
            "parameters": params,
        })
        counts["CANONICAL"] += 1
        occ["CANONICAL"] += occurrences

    aliases = []
    for norm, cid in sorted(alias_map.items()):
        aliases.append({"alias": norm, "canonical_id": cid, "alias_type": "NORMALIZED", "confidence": 0.95})
    for cid, extra in EXTRA_ALIASES.items():
        for e in extra:
            if not any(a["alias"] == e and a["canonical_id"] == cid for a in aliases):
                aliases.append({"alias": e, "canonical_id": cid, "alias_type": "SEMANTIC", "confidence": 0.85})

    mappings = {
        "compiler_version": COMPILER_VERSION,
        "mappings": [
            {
                "normalized_question": d["normalized_question"],
                "raw_question": d["raw_question"],
                "disposition": d["disposition"],
                "canonical_id": d["canonical_id"],
                "confidence": d["confidence"],
                "occurrences": d["occurrences"],
            }
            for d in dispositions
        ],
    }

    return {
        "concepts": concepts,
        "aliases": aliases,
        "mappings": mappings,
        "parameters": parameters,
        "answer_sources": answer_sources,
        "ignore_rules": ignore_rules_out,
        "do_not_merge": list(DO_NOT_MERGE),
        "unresolved": unresolved,
        "merge_audit": merge_audit,
        "dispositions": dispositions,
        "counts": counts,
        "occurrences": occ,
    }
