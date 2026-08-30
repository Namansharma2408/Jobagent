from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

import requests
from mistralai.client import Mistral


@dataclass
class LLMResolution:
    answer: Any
    canonical: str | None
    confidence: float
    reason: str
    provider: str
    model: str


class RateLimitedError(Exception):
    pass


class LLMResolver:
    """
    Mistral-first LLM resolver with Ollama fallback.

    Mistral:
        Primary provider.

    Ollama:
        Fallback only when Mistral is unavailable/rate-limited.

    The resolver receives only the semantic candidates relevant
    to the current question.
    """

    def __init__(
        self,
        *,
        mistral_model: str = "mistral-large-latest",
        ollama_model: str = "gpt-oss:20b",
        ollama_url: str = (
            "http://127.0.0.1:11434/api/chat"
        ),
        timeout: int = 45,
    ):

        self.mistral_model = mistral_model
        self.ollama_model = ollama_model
        self.ollama_url = ollama_url
        self.timeout = timeout

        api_key = os.getenv(
            "MISTRAL_API_KEY"
        )

        self.mistral = (
            Mistral(api_key=api_key)
            if api_key
            else None
        )

    # ========================================================
    # Public API
    # ========================================================

    def resolve(
        self,
        *,
        question: str,
        candidates: list[dict],
        profile: dict,
    ) -> LLMResolution:

        prompt = self._build_prompt(
            question=question,
            candidates=candidates,
            profile=profile,
        )

        # ----------------------------------------------------
        # Mistral first
        # ----------------------------------------------------

        try:

            return self._mistral(
                prompt
            )

        except RateLimitedError:

            print(
                "[llm] Mistral rate limited; "
                "falling back to Ollama."
            )

        except Exception as exc:

            print(
                "[llm] Mistral failed: "
                f"{type(exc).__name__}: {exc}"
            )

        # ----------------------------------------------------
        # Ollama fallback
        # ----------------------------------------------------

        try:

            return self._ollama(
                prompt
            )

        except Exception as exc:

            print(
                "[llm] Ollama fallback failed: "
                f"{type(exc).__name__}: {exc}"
            )

            raise

    # ========================================================
    # Mistral
    # ========================================================

    def _mistral(
        self,
        prompt: str,
    ) -> LLMResolution:

        if self.mistral is None:

            raise RuntimeError(
                "MISTRAL_API_KEY is not configured."
            )

        try:

            response = (
                self.mistral.chat.complete(
                    model=self.mistral_model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are a precise "
                                "job-application answer "
                                "resolver."
                            ),
                        },
                        {
                            "role": "user",
                            "content": prompt,
                        },
                    ],
                    response_format={
                        "type": "json_object"
                    },
                    temperature=0,
                    max_tokens=500,
                )
            )

        except Exception as exc:

            if self._is_rate_limit(exc):
                raise RateLimitedError(
                    str(exc)
                ) from exc

            raise

        content = (
            response
            .choices[0]
            .message
            .content
        )

        data = self._parse_json(
            content
        )

        return self._result(
            data=data,
            provider="mistral",
            model=self.mistral_model,
        )

    # ========================================================
    # Ollama
    # ========================================================

    def _ollama(
        self,
        prompt: str,
    ) -> LLMResolution:

        response = requests.post(
            self.ollama_url,
            json={
                "model": self.ollama_model,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are a precise "
                            "job-application answer "
                            "resolver."
                        ),
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                "stream": False,
                "options": {
                    "temperature": 0,
                },
            },
            timeout=self.timeout,
        )

        response.raise_for_status()

        payload = response.json()

        content = (
            payload
            .get("message", {})
            .get("content", "")
        )

        data = self._parse_json(
            content
        )

        return self._result(
            data=data,
            provider="ollama",
            model=self.ollama_model,
        )

    # ========================================================
    # Prompt
    # ========================================================

    @staticmethod
    def _build_prompt(
        *,
        question: str,
        candidates: list[dict],
        profile: dict,
    ) -> str:

        candidate_text = []

        for index, candidate in enumerate(
            candidates,
            start=1,
        ):

            candidate_text.append(
                json.dumps(
                    {
                        "candidate": index,
                        "canonical": candidate.get(
                            "canonical"
                        ),
                        "question": candidate.get(
                            "question"
                        ),
                        "answer": candidate.get(
                            "answer"
                        ),
                        "confidence": candidate.get(
                            "confidence",
                            0,
                        ),
                    },
                    ensure_ascii=False,
                )
            )

        # Do not dump the entire profile.
        # Only expose relevant profile data.
        safe_profile = {
            key: value
            for key, value in profile.items()
            if key not in {
                "password",
                "cookies",
                "session",
                "tokens",
            }
        }

        return f"""
Resolve this job application question.

QUESTION:
{question}

CANDIDATE KNOWLEDGE:
{chr(10).join(candidate_text)}

PROFILE:
{json.dumps(
    safe_profile,
    ensure_ascii=False,
)}

RULES:

1. Select the knowledge entry that best answers the question.
2. Prefer a specific field over a generic field.
3. Do not invent facts.
4. Do not combine unrelated knowledge entries.
5. If an exact answer exists in the candidates, use it.
6. For descriptive questions, use the candidate's answer as
   the factual basis and write a concise natural answer.
7. If the question asks for a number, return the appropriate
   number rather than a paragraph.
8. If the question is yes/no, return a boolean-compatible answer.
9. If the available knowledge cannot safely answer the question,
   return answer as null.
10. Confidence must be between 0 and 1.
11. Return ONLY valid JSON.

Return exactly:

{{
  "canonical": "selected canonical key or null",
  "answer": "answer or null",
  "confidence": 0.0,
  "reason": "short explanation"
}}
"""

    # ========================================================
    # Helpers
    # ========================================================

    @staticmethod
    def _parse_json(
        content: str,
    ) -> dict:

        if not content:
            raise ValueError(
                "LLM returned empty response."
            )

        try:

            data = json.loads(
                content
            )

        except json.JSONDecodeError as exc:

            raise ValueError(
                "LLM returned invalid JSON."
            ) from exc

        if not isinstance(
            data,
            dict,
        ):

            raise ValueError(
                "LLM response must be an object."
            )

        return data

    @staticmethod
    def _result(
        *,
        data: dict,
        provider: str,
        model: str,
    ) -> LLMResolution:

        confidence = data.get(
            "confidence",
            0,
        )

        try:
            confidence = float(
                confidence
            )
        except (
            TypeError,
            ValueError,
        ):
            confidence = 0.0

        confidence = max(
            0.0,
            min(
                1.0,
                confidence,
            ),
        )

        return LLMResolution(
            answer=data.get(
                "answer"
            ),
            canonical=data.get(
                "canonical"
            ),
            confidence=confidence,
            reason=str(
                data.get(
                    "reason",
                    "",
                )
            ),
            provider=provider,
            model=model,
        )

    @staticmethod
    def _is_rate_limit(
        exc: Exception,
    ) -> bool:

        text = str(exc).lower()

        return (
            "429" in text
            or "rate limit" in text
            or "too many requests" in text
        )