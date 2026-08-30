from __future__ import annotations

from dataclasses import dataclass

from apps.knowledge.resolution.answer_cache import (
    AnswerCache,
)
from apps.knowledge.resolution.llm_resolver import (
    LLMResolver,
)
from apps.knowledge.resolution.semantic import (
    SemanticRetriever,
)


@dataclass
class Resolution:

    answer: object
    canonical: str | None
    confidence: float
    source: str
    reason: str


class ResolutionService:

    def __init__(
        self,
        *,
        semantic_top_k: int = 5,
    ):

        self.cache = AnswerCache()

        self.semantic = (
            SemanticRetriever(
                top_k=semantic_top_k
            )
        )

        self.llm = LLMResolver()

    def resolve(
        self,
        *,
        question: str,
        profile: dict,
    ) -> Resolution:

        # ====================================================
        # 1. Cache
        # ====================================================

        cached = self.cache.get(
            question
        )

        if cached is not None:

            return Resolution(
                answer=cached.get(
                    "answer"
                ),
                canonical=cached.get(
                    "canonical"
                ),
                confidence=float(
                    cached.get(
                        "confidence",
                        0,
                    )
                ),
                source="cache",
                reason="cached answer",
            )

        # ====================================================
        # 2. Semantic retrieval
        # ====================================================

        candidates = (
            self.semantic.search(
                question
            )
        )

        # ====================================================
        # 3. LLM
        # ====================================================

        result = self.llm.resolve(
            question=question,
            candidates=candidates,
            profile=profile,
        )

        # ====================================================
        # 4. Cache successful resolution
        # ====================================================

        if (
            result.answer is not None
            and result.confidence >= 0.75
        ):

            self.cache.put(
                question=question,
                canonical=result.canonical,
                answer=result.answer,
                confidence=result.confidence,
                provider=result.provider,
            )

        return Resolution(
            answer=result.answer,
            canonical=result.canonical,
            confidence=result.confidence,
            source=result.provider,
            reason=result.reason,
        )