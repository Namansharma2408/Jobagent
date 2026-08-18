from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import requests


OLLAMA_URL = "http://127.0.0.1:11434/api/embeddings"
EMBEDDING_MODEL = "nomic-embed-text"


class SemanticSearch:

    def __init__(
        self,
        knowledge_path: str | Path,
    ):

        self.knowledge_path = Path(
            knowledge_path
        )

        self.entries: list[dict[str, Any]] = []

        self._load_knowledge()

    # ========================================================
    # Knowledge loading
    # ========================================================

    def _load_knowledge(self) -> None:

        data = json.loads(
            self.knowledge_path.read_text(
                encoding="utf-8"
            )
        )

        self.entries = []

        for canonical, value in data.items():

            if not isinstance(value, dict):
                continue

            question = value.get(
                "question",
                ""
            )

            answer = value.get(
                "answer"
            )

            if not question:
                continue

            self.entries.append(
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
                }
            )

    # ========================================================
    # Embeddings
    # ========================================================

    def _embed(
        self,
        text: str,
    ) -> list[float]:

        response = requests.post(
            OLLAMA_URL,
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

        dot = sum(
            x * y
            for x, y in zip(a, b)
        )

        norm_a = math.sqrt(
            sum(
                x * x
                for x in a
            )
        )

        norm_b = math.sqrt(
            sum(
                x * x
                for x in b
            )
        )

        if (
            norm_a == 0
            or norm_b == 0
        ):
            return 0.0

        return dot / (
            norm_a * norm_b
        )

    # ========================================================
    # Search
    # ========================================================

    def search(
        self,
        question: str,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:

        query_embedding = self._embed(
            question
        )

        results = []

        for entry in self.entries:

            embedding = entry.get(
                "embedding"
            )

            if embedding is None:
                continue

            similarity = (
                self._cosine_similarity(
                    query_embedding,
                    embedding,
                )
            )

            results.append(
                {
                    **entry,
                    "similarity": similarity,
                }
            )

        results.sort(
            key=lambda item: item[
                "similarity"
            ],
            reverse=True,
        )

        return results[:top_k]