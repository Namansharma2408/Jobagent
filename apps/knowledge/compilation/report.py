from __future__ import annotations

from .compiler import COMPILER_VERSION


def build_regression_corpus(disposition_rows: list[dict]) -> dict:
    by_concept: dict[str, list[str]] = {}
    for d in disposition_rows:
        if d["disposition"] == "CANONICAL" and d["canonical_id"]:
            by_concept.setdefault(d["canonical_id"], []).append(d["normalized_question"])
    positives = [
        {"concept": cid, "questions": sorted(qs)}
        for cid, qs in sorted(by_concept.items())
    ]
    negatives = [
        {"question": "how many years of healthcare experience do you have", "must_not_resolve_to": ["current_location", "expected_salary"]},
        {"question": "when can you start", "must_not_resolve_to": ["current_location", "work_authorization"]},
        {"question": "what is your ctc requirement", "must_not_resolve_to": ["overall_experience_years", "graduation_year"]},
        {"question": "will you require sponsorship now or in the future", "must_not_resolve_to": ["current_salary", "current_location"]},
        {"question": "where are you currently based", "must_not_resolve_to": ["skill_experience", "self_rating"]},
    ]
    return {"positives": positives, "negatives": negatives, "compiler_version": COMPILER_VERSION}


def render_report(artifacts: dict) -> str:
    counts = artifacts["counts"]
    occ = artifacts["occurrences"]
    total_raw = sum(counts.values())
    total_occ = sum(occ.values())
    concepts = artifacts["concepts"]
    mapped = occ["CANONICAL"]

    lines = []
    lines.append("# Question Ontology Compilation Report")
    lines.append("")
    lines.append(f"Compiler version: {COMPILER_VERSION}")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"Raw unique questions: {total_raw}")
    lines.append(f"Canonical concepts: {len(concepts)}")
    lines.append(f"Mapped to concepts: {counts['CANONICAL']}")
    lines.append(f"Ignored (prefill/noise): {counts['IGNORE'] + counts['NOISE']}")
    lines.append(f"Job-specific: {counts['JOB_SPECIFIC']}")
    lines.append(f"Company-specific: {counts['COMPANY_SPECIFIC']}")
    lines.append(f"Unique: {counts['UNIQUE']}")
    lines.append(f"Unresolved: {counts['UNRESOLVED']}")
    lines.append("")
    lines.append("## Compression")
    lines.append("")
    ratio = (total_raw / len(concepts)) if concepts else 0.0
    lines.append(f"{total_raw} raw -> {len(concepts)} canonical (ratio {ratio:.2f}x)")
    lines.append("")
    lines.append("## Coverage")
    lines.append("")
    lines.append(f"Total occurrences: {total_occ}")
    lines.append(f"Mapped occurrences: {mapped} ({_pct(mapped, total_occ)})")
    lines.append(f"Ignored occurrences: {occ['IGNORE'] + occ['NOISE']} ({_pct(occ['IGNORE'] + occ['NOISE'], total_occ)})")
    lines.append(f"Job/company-specific occurrences: {occ['JOB_SPECIFIC'] + occ['COMPANY_SPECIFIC']} ({_pct(occ['JOB_SPECIFIC'] + occ['COMPANY_SPECIFIC'], total_occ)})")
    lines.append(f"Unique occurrences: {occ['UNIQUE']} ({_pct(occ['UNIQUE'], total_occ)})")
    lines.append(f"Unresolved occurrences: {occ['UNRESOLVED']} ({_pct(occ['UNRESOLVED'], total_occ)})")
    lines.append(f"Safely handled (mapped+ignored+job/company+unique): {_pct(total_occ - occ['UNRESOLVED'], total_occ)}")
    lines.append("")
    lines.append("## Top Concepts")
    lines.append("")
    top = sorted(concepts.values(), key=lambda c: c["occurrences"], reverse=True)
    for c in top:
        if c["occurrences"] == 0:
            continue
        lines.append(f"- **{c['canonical_id']}** — raw variants: {c['raw_variants']}, occurrences: {c['occurrences']}, source: {artifacts['answer_sources'][c['canonical_id']]['source_type']}:{artifacts['answer_sources'][c['canonical_id']]['source_key']}")
    lines.append("")
    lines.append("## Unresolved")
    lines.append("")
    if artifacts["unresolved"]:
        for u in artifacts["unresolved"]:
            lines.append(f"- {u['raw_question']} (occurrences: {u['occurrences']})")
    else:
        lines.append("None")
    lines.append("")
    lines.append("## Do Not Merge")
    lines.append("")
    for r in artifacts["do_not_merge"]:
        lines.append(f"- {r['concept_a']} vs {r['concept_b']}: {r['reason']}")
    lines.append("")
    return "\n".join(lines)


def _pct(n: int, d: int) -> str:
    return f"{(100.0 * n / d) if d else 0.0:.1f}%"
