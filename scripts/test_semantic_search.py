from __future__ import annotations

import json
import math
from pathlib import Path

import requests


INDEX_PATH = Path(
    "config/semantic_index.json"
)

OLLAMA_URL = (
    "http://127.0.0.1:11434/api/embeddings"
)

MODEL = "nomic-embed-text"


def embed(text: str):

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": text,
        },
        timeout=30,
    )

    response.raise_for_status()

    return response.json()["embedding"]


def cosine(a, b):

    dot = sum(
        x * y
        for x, y in zip(a, b)
    )

    norm_a = math.sqrt(
        sum(x * x for x in a)
    )

    norm_b = math.sqrt(
        sum(x * x for x in b)
    )

    if not norm_a or not norm_b:
        return 0.0

    return dot / (
        norm_a * norm_b
    )


def main():

    index = json.loads(
        INDEX_PATH.read_text(
            encoding="utf-8"
        )
    )

    question = input(
        "Question: "
    ).strip()

    query_embedding = embed(
        question
    )

    results = []

    for entry in index:

        similarity = cosine(
            query_embedding,
            entry["embedding"],
        )

        results.append(
            (
                similarity,
                entry,
            )
        )

    results.sort(
        key=lambda item: item[0],
        reverse=True,
    )

    print()
    print(
        "Top matches:"
    )

    for similarity, entry in results[:5]:

        print()
        print(
            f"Similarity: "
            f"{similarity:.4f}"
        )

        print(
            f"Canonical: "
            f"{entry['canonical']}"
        )

        print(
            f"Question: "
            f"{entry['question']}"
        )

        print(
            f"Answer: "
            f"{entry['answer']}"
        )


if __name__ == "__main__":
    main()