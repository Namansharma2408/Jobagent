from __future__ import annotations

import json
import os
from typing import Any
from urllib import request

from apps.applications.form_parser import FormField
from apps.applications.form_validator import validate_answer


class OllamaFormResolver:
    """
    Minimal Ollama fallback.

    Ollama is NOT allowed to choose browser actions.
    It only proposes an answer to one unresolved field.
    """

    def __init__(
        self,
        model: str = "gpt-oss:20b",
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 450.0,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _prompt(
        self,
        field: FormField,
        profile: dict[str, Any],
    ) -> str:
        safe_profile = {
            key: profile.get(key)
            for key in (
                "name",
                "first_name",
                "last_name",
                "email",
                "phone",
                "city",
                "state",
                "country",
                "language",
                "degree",
                "university",
                "experience_years",
                "graduation_year",
                "willing_to_relocate",
                "remote_work",
                "work_authorization",
                "sponsorship_required",
                "notice_period_days",
            )
            if profile.get(key) is not None
        }

        payload = {
            "question": field.question,
            "field_type": field.field_type,
            "required": field.required,
            "options": [
                option.label
                for option in field.options
            ],
            "context": field.context[:500],
            "profile": safe_profile,
        }

        return (
            "Answer the single job application form question below.\n"
            "Use only the supplied profile and options.\n"
            "Never invent personal facts.\n"
            "If the answer cannot be safely determined, return null.\n"
            "Return JSON only:\n"
            '{"answer": "string or null", "confidence": 0.0}\n\n'
            f"{json.dumps(payload, ensure_ascii=False)}"
        )

    def resolve(
        self,
        field: FormField,
        profile: dict[str, Any],
    ) -> tuple[str | None, float, str]:
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a conservative job-application "
                        "answer resolver. Output JSON only."
                    ),
                },
                {
                    "role": "user",
                    "content": self._prompt(field, profile),
                },
            ],
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0,
            },
        }

        body = json.dumps(payload).encode("utf-8")

        req = request.Request(
            f"{self.base_url}/api/chat",
            data=body,
            headers={
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with request.urlopen(
                req,
                timeout=self.timeout,
            ) as response:
                data = json.loads(
                    response.read().decode("utf-8")
                )

            content = (
                data.get("message", {})
                .get("content", "")
                .strip()
            )

            if not content:
                return None, 0.0, "Ollama returned empty response."

            parsed = json.loads(content)

            answer = parsed.get("answer")
            confidence = float(
                parsed.get("confidence", 0.0) or 0.0
            )

            if confidence < 0.6:
                return (
                    None,
                    confidence,
                    "Ollama confidence below safety threshold.",
                )
            if answer is None:
                return None, confidence, "Ollama could not determine a safe answer."

            answer = str(answer).strip()

            ok, reason = validate_answer(
                field,
                answer,
            )

            if not ok:
                return None, confidence, (
                    f"Ollama answer failed validation: {reason}"
                )

            return answer, confidence, "Ollama fallback"

        except Exception as exc:
            return None, 0.0, f"Ollama error: {type(exc).__name__}: {exc}"
