from __future__ import annotations

import json
import math
from pathlib import Path

import requests


INDEX_PATH = Path(
    "config/semantic_index.json"
)

EMBEDDING_URL = (
    "http://127.0.0.1:11434/api/embeddings"
)

EMBEDDING_MODEL = (
    "nomic-embed-text:latest"
)


class SemanticRetriever:

    def __init__(
        self,
        *,
        index_path: Path = INDEX_PATH,
        top_k: int = 5,
    ):

        self.top_k = top_k

        self.index = json.loads(
            index_path.read_text(
                encoding="utf-8"
            )
        )

    # ========================================================
    # Public
    # ========================================================

    def search(
        self,
        question: str,
    ) -> list[dict]:

        query_embedding = (
            self._embed(question)
        )

        scored = []

        for entry in self.index:

            embedding = entry.get(
                "embedding"
            )

            if not embedding:
                continue

            similarity = (
                self._cosine_similarity(
                    query_embedding,
                    embedding,
                )
            )

            scored.append(
                (
                    similarity,
                    entry,
                )
            )

        scored.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        results = []

        for similarity, entry in scored[
            : self.top_k
        ]:

            result = dict(entry)

            result["similarity"] = (
                similarity
            )

            results.append(
                result
            )

        return results

    # ========================================================
    # Embeddings
    # ========================================================

    def _embed(
        self,
        text: str,
    ) -> list[float]:

        response = requests.post(
            EMBEDDING_URL,
            json={
                "model": EMBEDDING_MODEL,
                "prompt": text,
            },
            timeout=30,
        )

        response.raise_for_status()

        return response.json()[
            "embedding"
        ]

    # ========================================================
    # Similarity
    # ========================================================

    @staticmethod
    def _cosine_similarity(
        a: list[float],
        b: list[float],
    ) -> float:

        if len(a) != len(b):
            return -1.0

        dot = sum(
            x * y
            for x, y in zip(a, b)
        )

        norm_a = math.sqrt(
            sum(x * x for x in a)
        )

        norm_b = math.sqrt(
            sum(y * y for y in b)
        )

        if (
            norm_a == 0
            or norm_b == 0
        ):
            return 0.0

        return (
            dot
            / (norm_a * norm_b)
        )