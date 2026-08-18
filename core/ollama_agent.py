from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from .llm_router import LLMRouter


class ActionType(str, Enum):
    CLICK = "click"
    FILL = "fill"
    SELECT = "select"
    UPLOAD = "upload"
    SCROLL = "scroll"
    OPEN_URL = "open_url"
    BACK = "back"
    WAIT = "wait"
    SUBMIT = "submit"
    SKIP = "skip"
    DONE = "done"
    ASK_USER = "ask_user"


class BrowserAction(BaseModel):
    action: ActionType
    target_id: str | None = None
    value: str | None = None
    url: str | None = None
    direction: str | None = None
    milliseconds: int | None = Field(default=None, ge=250, le=10_000)
    reason: str = ""


class OllamaBrowserAgent:
    """Compatibility adapter. New code should use LLMRouter directly."""

    def __init__(self, model: str = "qwen3.5:9b", host: str | None = None,
                 temperature: float = 0.0, max_output_tokens: int = 120,
                 big_model: str = "gpt-oss:20b") -> None:
        self.model = model
        self.router = LLMRouter(
            small_model=model,
            big_model=big_model,
            host=host,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )

    def decide(self, *, state: str, candidates: list[dict[str, Any]],
               allowed_actions: list[str], context: dict[str, Any] | None = None) -> BrowserAction:
        result = self.router.decide(state, candidates, allowed_actions, context)
        return BrowserAction(
            action=result.action,
            target_id=result.target_id,
            value=result.value,
            reason=result.reason,
        )
