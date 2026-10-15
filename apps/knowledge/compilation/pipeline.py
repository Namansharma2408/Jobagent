from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from .compiler import COMPILER_VERSION, ONTOLOGY_VERSION, compile_questions, _sha
from .report import build_regression_corpus, render_report
from .validate import validate_compiled


def _read_questions(questions_path: Path) -> list[dict]:
    data = json.loads(questions_path.read_text())
    return data["questions"]


def build(harvest_dir: Path, out_dir: Path) -> dict:
    questions_path = harvest_dir / "questions.json"
    meta_path = harvest_dir / "run_meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    harvest_run_id = meta.get("harvest_run_id") or meta.get("generated_at", "unknown")
    questions = _read_questions(questions_path)
    artifacts = compile_questions(questions, harvest_run_id=str(harvest_run_id))
    errors = validate_compiled(artifacts)
    if errors:
        raise RuntimeError("validation failed: " + "; ".join(errors))

    corpus = build_regression_corpus(artifacts["dispositions"])
    report = render_report(artifacts)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "ontology.json").write_text(json.dumps(
        list(artifacts["concepts"].values()), indent=2, sort_keys=True))
    (out_dir / "aliases.json").write_text(json.dumps(
        artifacts["aliases"], indent=2, sort_keys=True))
    (out_dir / "mappings.json").write_text(json.dumps(
        artifacts["mappings"], indent=2, sort_keys=True))
    (out_dir / "parameters.json").write_text(json.dumps(
        list(artifacts["parameters"].values()), indent=2, sort_keys=True))
    (out_dir / "answer_sources.json").write_text(json.dumps(
        list(artifacts["answer_sources"].values()), indent=2, sort_keys=True))
    (out_dir / "ignore_rules.json").write_text(json.dumps(
        artifacts["ignore_rules"], indent=2, sort_keys=True))
    (out_dir / "do_not_merge.json").write_text(json.dumps(
        artifacts["do_not_merge"], indent=2, sort_keys=True))
    (out_dir / "unresolved.json").write_text(json.dumps(
        artifacts["unresolved"], indent=2, sort_keys=True))
    (out_dir / "merge_audit.jsonl").write_text(
        "\n".join(json.dumps(row, sort_keys=True) for row in artifacts["merge_audit"]) + "\n")
    (out_dir / "regression_corpus.json").write_text(json.dumps(corpus, indent=2, sort_keys=True))

    from .rules import CONCEPTS
    config_material = json.dumps(
        [c.canonical_id for c in CONCEPTS], sort_keys=True)
    manifest = {
        "version": ONTOLOGY_VERSION,
        "ontology_status": "DRAFT",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_harvest_run": str(harvest_run_id),
        "compiler_version": COMPILER_VERSION,
        "compiler_config_hash": hashlib.sha256(config_material.encode()).hexdigest()[:16],
        "source_files": {
            "questions.json": _sha(questions_path),
            "run_meta.json": _sha(meta_path) if meta_path.exists() else None,
        },
        "counts": artifacts["counts"],
        "occurrences": artifacts["occurrences"],
        "canonical_concepts": len(artifacts["concepts"]),
        "validation_errors": [],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True))

    report_path = harvest_dir / "compilation_report.md"
    report_path.write_text(report)

    return {"artifacts": artifacts, "manifest": manifest, "corpus": corpus,
            "report_path": str(report_path), "out_dir": str(out_dir)}
