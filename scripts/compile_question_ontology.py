#!/usr/bin/env python
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from apps.knowledge.compilation.pipeline import build


def main() -> int:
    p = argparse.ArgumentParser(description="Compile harvested questions into a canonical ontology.")
    p.add_argument("--harvest-dir", default="data/harvested_questions")
    p.add_argument("--out-dir", default="data/knowledge/compiled")
    args = p.parse_args()
    result = build(Path(args.harvest_dir), Path(args.out_dir))
    m = result["manifest"]
    print(f"canonical concepts: {m['canonical_concepts']}")
    print(f"counts: {m['counts']}")
    print(f"occurrences: {m['occurrences']}")
    print(f"report: {result['report_path']}")
    print(f"artifacts: {result['out_dir']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
