from __future__ import annotations

import json
from pathlib import Path

import requests


KNOWLEDGE_PATH = Path(
    "config/knowledge.json"
)

OUTPUT_PATH = Path(
    "config/semantic_index.json"
)

OLLAMA_URL = (
    "http://127.0.0.1:11434/api/embeddings"
)

MODEL = "nomic-embed-text:latest"


def embed(
    text: str,
) -> list[float]:

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": text,
        },
        timeout=60,
    )

    response.raise_for_status()

    data = response.json()

    return data["embedding"]


def main():

    knowledge = json.loads(
        KNOWLEDGE_PATH.read_text(
            encoding="utf-8"
        )
    )

    answers = knowledge.get(
        "answers",
        {},
    )

    if not isinstance(
        answers,
        dict,
    ):
        raise ValueError(
            "knowledge.json: "
            "'answers' must be an object."
        )

    index = []

    total = len(answers)

    print(
        f"Found {total} knowledge entries."
    )

    for number, (
        canonical,
        value,
    ) in enumerate(
        answers.items(),
        start=1,
    ):

        if not isinstance(
            value,
            dict,
        ):
            print(
                f"[{number}/{total}] "
                f"{canonical}: skipped "
                "(not an object)"
            )

            continue

        question = value.get(
            "question"
        )

        answer = value.get(
            "answer"
        )

        # ----------------------------------------------------
        # Skip entries that do not represent a question.
        # ----------------------------------------------------

        if not question:

            print(
                f"[{number}/{total}] "
                f"{canonical}: skipped "
                "(no question)"
            )

            continue

        # ----------------------------------------------------
        # Build the semantic text.
        # ----------------------------------------------------

        semantic_text = (
            f"canonical: {canonical}\n"
            f"question: {question}"
        )

        print(
            f"[{number}/{total}] "
            f"{canonical}"
        )

        embedding = embed(
            semantic_text
        )

        index.append(
            {
                "canonical": canonical,
                "question": question,
                "answer": answer,
                "source": value.get(
                    "source"
                ),
                "confidence": value.get(
                    "confidence",
                    0.0,
                ),
                "metadata": value.get(
                    "metadata",
                    {},
                ),
                "embedding": embedding,
            }
        )

    OUTPUT_PATH.write_text(
        json.dumps(
            index,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print()
    print(
        "Built semantic index:"
    )
    print(
        f"  {OUTPUT_PATH}"
    )
    print(
        f"  Entries: {len(index)}"
    )


if __name__ == "__main__":
    main()