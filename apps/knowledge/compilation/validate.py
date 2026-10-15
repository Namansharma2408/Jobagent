from __future__ import annotations

from .compiler import (
    CATEGORIES,
    DISPOSITIONS,
    SOURCE_TYPES,
    VALUE_TYPES,
)


def validate_compiled(artifacts: dict) -> list[str]:
    errors: list[str] = []
    concepts = artifacts["concepts"]
    aliases = artifacts["aliases"]
    mappings = artifacts["mappings"]["mappings"]
    answer_sources = artifacts["answer_sources"]
    parameters = artifacts["parameters"]

    ids = list(concepts.keys())
    if len(ids) != len(set(ids)):
        errors.append("duplicate canonical ids")

    for cid, c in concepts.items():
        if c["category"] not in CATEGORIES:
            errors.append(f"{cid}: invalid category {c['category']}")
        if c["value_type"] not in VALUE_TYPES:
            errors.append(f"{cid}: invalid value_type {c['value_type']}")
        if not (0.0 <= c["confidence"] <= 1.0):
            errors.append(f"{cid}: confidence out of range")
        if c["status"] == "active" and cid not in answer_sources:
            errors.append(f"{cid}: missing answer source")

    for cid, src in answer_sources.items():
        if src["source_type"] not in SOURCE_TYPES:
            errors.append(f"{cid}: invalid source_type {src['source_type']}")
        if cid not in concepts:
            errors.append(f"{cid}: answer source references unknown concept")

    alias_owner: dict[str, str] = {}
    for a in aliases:
        owner = alias_owner.get(a["alias"])
        if owner and owner != a["canonical_id"]:
            errors.append(f"alias conflict: '{a['alias']}' -> {owner} and {a['canonical_id']}")
        alias_owner[a["alias"]] = a["canonical_id"]
        if a["canonical_id"] not in concepts:
            errors.append(f"alias '{a['alias']}' -> unknown concept {a['canonical_id']}")
        if not (0.0 <= a["confidence"] <= 1.0):
            errors.append(f"alias '{a['alias']}': confidence out of range")

    seen_map: dict[str, str | None] = {}
    for m in mappings:
        if m["disposition"] not in DISPOSITIONS:
            errors.append(f"invalid disposition {m['disposition']}")
        if m["canonical_id"] is not None and m["canonical_id"] not in concepts:
            errors.append(f"mapping references unknown concept {m['canonical_id']}")
        if m["normalized_question"] in seen_map and seen_map[m["normalized_question"]] != m["canonical_id"]:
            errors.append(f"question mapped twice differently: {m['normalized_question']}")
        seen_map[m["normalized_question"]] = m["canonical_id"]

    for cid, p in parameters.items():
        if cid not in concepts:
            errors.append(f"parameters for unknown concept {cid}")
        if not p.get("parameters"):
            errors.append(f"{cid}: empty parameters spec")

    return errors
