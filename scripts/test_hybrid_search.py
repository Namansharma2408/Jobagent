from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

import json

from apps.knowledge.resolution.hybrid_search import HybridSearch

KNOWLEDGE_PATH = Path(
    "config/knowledge.json"
)


def load_entries():

    data = json.loads(
        KNOWLEDGE_PATH.read_text(
            encoding="utf-8"
        )
    )

    answers = data.get(
        "answers",
        {}
    )

    entries = []

    for canonical, value in answers.items():

        if not isinstance(value, dict):
            continue

        entry = dict(value)

        entry.setdefault(
            "canonical",
            canonical,
        )

        entries.append(entry)

    return entries


def semantic_search(
    query: str,
    top_k: int,
):
    from pathlib import Path

    from apps.knowledge.resolution.semantic import (
        SemanticRetriever,
    )

    retriever = SemanticRetriever(
        index_path=Path(
            "config/semantic_index.json"
        ),
        top_k=top_k,
    )

    return retriever.search(query)


def main():

    entries = load_entries()

    search = HybridSearch(
        entries=entries,
        semantic_search=semantic_search,
    )

    questions = [
        "How many years have you worked with C++?",
        "How many years of experience do you have with Python?",
        "How long have you worked with React?",
        "What is my current CTC?",
        "What year will you graduate?",
        "Why do you think you are a good fit for this role?",
    ]

    for question in questions:

        print()
        print("=" * 70)
        print(
            f"QUESTION: {question}"
        )
        print("=" * 70)

        results = search.search(
            question,
            top_k=5,
        )

        for index, result in enumerate(
            results,
            start=1,
        ):

            print(
                f"\n#{index} "
                f"{result.canonical}"
            )

            print(
                f"  Final:    "
                f"{result.final_score:.4f}"
            )

            print(
                f"  Semantic: "
                f"{result.semantic_score:.4f}"
            )

            print(
                f"  Keywords: "
                f"{result.keyword_score:.4f}"
            )

            print(
                f"  Entity:   "
                f"{result.entity_score:.4f}"
            )

            print(
                f"  Metadata: "
                f"{result.metadata_score:.4f}"
            )

            print(
                f"  Direct:   "
                f"{result.direct_match}"
            )

            print(
                f"  Mismatch: "
                f"{result.entity_mismatch}"
            )

            print(
                f"  Question: "
                f"{result.question}"
            )

            print(
                f"  Answer:   "
                f"{result.answer}"
            )


if __name__ == "__main__":
    main()