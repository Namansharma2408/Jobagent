from __future__ import annotations

import json
import os

import ollama
from pydantic import BaseModel, ValidationError


def _default_ollama_host() -> str | None:
    """Ollama host from config (OLLAMA_URL), or None for client default."""
    url = os.environ.get("OLLAMA_URL", "").strip()
    if url:
        return url.rstrip("/")
    return None


class SemanticDecision(BaseModel):
    action: str
    target_id: str | None = None
    value: str | None = None
    reason: str = ""


class LLMRouter:
    """
    Small-model-first semantic router.

    IMPORTANT:
    This router should only be used when deterministic logic
    cannot safely decide the next action.
    """

    def __init__(
        self,
        small_model: str = "qwen3.5:9b",
        big_model: str = "gpt-oss:20b",
        host: str | None = None,
        temperature: float = 0.0,
        max_output_tokens: int = 120,
    ):
        self.small_model = small_model
        self.big_model = big_model
        self.temperature = temperature
        self.max_output_tokens = max_output_tokens

        self.client = ollama.Client(host=host or _default_ollama_host())

    def decide(
        self,
        state: str,
        candidates: list[dict],
        allowed_actions: list[str],
    ) -> SemanticDecision:

        # Never let the LLM control JOB_DETAILS.
        #
        # Easy Apply vs external Apply is deterministic.
        if state == "job_details":
            raise RuntimeError(
                "LLM must not be called for JOB_DETAILS."
            )

        payload = {
            "state": state,
            "allowed_actions": allowed_actions,
            "candidates": candidates,
        }

        # -----------------------------------------------------
        # SMALL MODEL
        # -----------------------------------------------------

        try:
            result = self._call(
                self.small_model,
                payload,
            )

            if self._valid(
                result,
                candidates,
                allowed_actions,
            ):
                print(
                    f"[llm] small model accepted: "
                    f"{result.action}"
                )
                return result

            print(
                "[llm] small model returned an invalid "
                "decision; escalating."
            )

        except Exception as exc:
            print(
                f"[llm] small model failed: "
                f"{type(exc).__name__}: {exc}"
            )

        # -----------------------------------------------------
        # BIG MODEL
        # -----------------------------------------------------

        try:
            result = self._call(
                self.big_model,
                payload,
            )

            if self._valid(
                result,
                candidates,
                allowed_actions,
            ):
                print(
                    f"[llm] verifier model accepted: "
                    f"{result.action}"
                )
                return result

        except Exception as exc:
            print(
                f"[llm] verifier model failed: "
                f"{type(exc).__name__}: {exc}"
            )

        raise RuntimeError(
            "Both semantic models failed to produce "
            "a valid decision."
        )

    def _call(
        self,
        model: str,
        payload: dict,
    ) -> SemanticDecision:

        prompt = json.dumps(
            payload,
            ensure_ascii=False,
            separators=(",", ":"),
        )

        print(
            f"[llm] model={model} "
            f"state={payload['state']} "
            f"candidates={len(payload['candidates'])} "
            f"prompt_chars={len(prompt)}"
        )

        response = self.client.chat(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": """
You are a constrained semantic decision engine.

Return exactly one JSON object.

Rules:

1. Use only the supplied candidates.
2. Use only the supplied allowed_actions.
3. Never invent target IDs.
4. Never invent candidate information.
5. Never invent values.
6. If no safe action can be selected, return:
   {"action":"ask_user","reason":"..."}
7. Return JSON only.
8. Do not use markdown.
9. Do not explain your reasoning.
""".strip(),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            format=SemanticDecision.model_json_schema(),
            options={
                "temperature": 0,
                "num_predict": 100,
            },
        )

        raw = ""

        try:
            raw = (
                response.message.content
                if response.message
                else ""
            )
        except Exception:
            raw = ""

        raw = (raw or "").strip()

        if not raw:
            raise RuntimeError(
                f"{model} returned an empty response."
            )

        try:
            return SemanticDecision.model_validate_json(
                raw
            )
        except ValidationError as exc:
            raise RuntimeError(
                f"{model} returned invalid JSON: "
                f"{exc}"
            ) from exc

    @staticmethod
    def _valid(
        decision: SemanticDecision,
        candidates: list[dict],
        allowed_actions: list[str],
    ) -> bool:

        if decision.action not in allowed_actions:
            return False

        actions_requiring_target = {
            "click",
            "fill",
            "select",
            "upload",
            "submit",
        }

        if decision.action in actions_requiring_target:

            valid_ids = {
                str(candidate.get("id"))
                for candidate in candidates
                if candidate.get("id")
            }

            if decision.target_id not in valid_ids:
                return False

        return True