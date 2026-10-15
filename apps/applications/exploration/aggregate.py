"""Provider comparison + gap reports over exploration artifacts."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any


def load_results(root: Path, *, dedupe: bool = True) -> list[dict[str, Any]]:
    """Load flow results; dedupe keeps the newest artifact per
    (provider, job_id) since resume runs revisit the same jobs."""
    best: dict[tuple, tuple[float, dict[str, Any]]] = {}
    raw: list[dict[str, Any]] = []
    for path in sorted(root.glob("*/*/*/result.json")):
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        raw.append(row)
        key = (row.get("provider"), row.get("job_id"))
        try:
            mtime = path.stat().st_mtime
        except OSError:
            mtime = 0.0
        if key not in best or mtime > best[key][0]:
            best[key] = (mtime, row)
    if not dedupe:
        return raw
    return [row for _, row in sorted(best.values(), key=lambda t: t[0])]


def load_questions(root: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[tuple] = set()
    for path in sorted(root.glob("*/*/*/forms/questions.jsonl")):
        # <root>/<run>/<provider>/job_N/forms/questions.jsonl
        provider = path.parts[-4] if len(path.parts) >= 4 else ""
        job = path.parts[-3] if len(path.parts) >= 3 else ""
        try:
            for line in path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                key = (provider, job,
                       row.get("normalized") or row.get("question", ""))
                if key in seen:
                    continue
                seen.add(key)
                row["_provider"] = provider
                rows.append(row)
        except Exception:
            continue
    return rows


def load_fields(root: Path) -> list[dict[str, Any]]:
    """Newest fields_postfill per (provider, job) — mirrors results dedupe."""
    best: dict[tuple, tuple[float, Path]] = {}
    for path in sorted(root.glob("*/*/*/forms/fields_postfill.json")):
        provider = path.parts[-4] if len(path.parts) >= 4 else ""
        job = path.parts[-3] if len(path.parts) >= 3 else ""
        key = (provider, job)
        try:
            mtime = path.stat().st_mtime
        except OSError:
            mtime = 0.0
        if key not in best or mtime > best[key][0]:
            best[key] = (mtime, path)
    rows: list[dict[str, Any]] = []
    for (_, _), (_, path) in sorted(best.items()):
        provider = path.parts[-4] if len(path.parts) >= 4 else ""
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            for item in payload if isinstance(payload, list) else []:
                item["_provider"] = provider
                rows.append(item)
        except Exception:
            continue
    return rows


def provider_comparison(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_provider: dict[str, list[dict]] = {}
    for result in results:
        by_provider.setdefault(result.get("provider", "?"), []).append(result)
    rows: list[dict[str, Any]] = []
    for provider, items in sorted(by_provider.items()):
        forms = sum(1 for i in items if (i.get("fields_detected") or 0) > 0)
        revealed = sum(1 for i in items if i.get("reveal_required"))
        multi = sum(1 for i in items if (i.get("steps_explored") or 1) > 1)
        unresolved = sum(i.get("unresolved_required") or 0 for i in items)
        avg_fields = (sum(i.get("fields_detected") or 0 for i in items) / len(items)) if items else 0
        avg_t = [i.get("time_to_form_ms") for i in items
                 if isinstance(i.get("time_to_form_ms"), (int, float))]
        rows.append({
            "provider": provider,
            "flows": len(items),
            "forms_detected": forms,
            "form_rate": round(forms / len(items), 3) if items else 0,
            "reveals_required": revealed,
            "avg_fields": round(avg_fields, 1),
            "multi_step": multi,
            "unresolved_required_total": unresolved,
            "avg_time_to_form_ms": round(sum(avg_t) / len(avg_t)) if avg_t else None,
            "failures": dict(Counter(i.get("failure", "?") for i in items)),
        })
    return rows


def ontology_gaps(questions: list[dict[str, Any]], *, top_n: int = 30) -> dict[str, Any]:
    unresolved = [q for q in questions if q.get("unresolved")]
    by_text: Counter = Counter((q.get("normalized") or q.get("question", ""))[:120]
                               for q in unresolved)
    by_provider: dict[str, Counter] = {}
    for q in unresolved:
        by_provider.setdefault(q.get("_provider", "?"), Counter())[
            (q.get("normalized") or "")[:120]] += 1
    return {
        "total_questions": len(questions),
        "unresolved_total": len(unresolved),
        "unresolved_rate": round(len(unresolved) / len(questions), 3) if questions else 0,
        "top_unresolved": [{"question": k, "count": v}
                           for k, v in by_text.most_common(top_n)],
        "by_provider": {p: [{"question": k, "count": v}
                            for k, v in c.most_common(10)]
                        for p, c in by_provider.items()},
    }


def control_gaps(fields: list[dict[str, Any]]) -> dict[str, Any]:
    by_kind_provider: Counter = Counter()
    for f in fields:
        by_kind_provider[(f.get("_provider", "?"),
                          f.get("control_type") or f.get("tag_kind", "?"))] += 1
    supported = {"text", "email", "textarea", "select", "radio", "checkbox",
                 "phone", "number", "url", "date"}
    partial = {"combobox", "file"}
    rows = [{"provider": p, "control": c, "count": n,
             "support": ("SUPPORTED" if c in supported
                         else "PARTIAL" if c in partial else "UNSUPPORTED")}
            for (p, c), n in sorted(by_kind_provider.items())]
    return {"controls": rows}
