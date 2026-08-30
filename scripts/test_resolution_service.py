from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from apps.knowledge.resolution.resolution_service import (
    ResolutionService,
)


def main():

    service = (
        ResolutionService(
            semantic_top_k=5
        )
    )

    profile = {
        "name": "Naman Sharma",
    }

    questions = [
        "How many years of experience do you have with Python?",
        "What is your current CTC?",
        "What is your graduation year?",
        "How many years have you worked with C++?",
        "Why do you think you are a good fit for this role?",
    ]

    for question in questions:

        print()
        print(
            "=" * 60
        )

        print(
            f"QUESTION: {question}"
        )

        result = service.resolve(
            question=question,
            profile=profile,
        )

        print(
            f"CANONICAL: "
            f"{result.canonical}"
        )

        print(
            f"ANSWER: "
            f"{result.answer}"
        )

        print(
            f"CONFIDENCE: "
            f"{result.confidence:.3f}"
        )

        print(
            f"SOURCE: "
            f"{result.source}"
        )

        print(
            f"REASON: "
            f"{result.reason}"
        )


if __name__ == "__main__":
    main()