"""Turn a human (HITL) answer into reusable answer memory.

Before this module, a Telegram answer was saved on the
``PendingUserQuestion`` row and never read again, so the same question was
asked on every application. ``learn_from_user_answer`` now records it in
two places:

1. The cross-run verified-answer cache (``AnswerCache``) — exact question
   memory, consulted by ``DynamicFormRunner`` right after the
   deterministic layer. Stored for each plausible control kind, because
   the HITL row does not record the original control kind.
2. When the question has a recognised intent with a canonical memory key
   (``experience.years.java``, ``language.german.level``,
   ``skill_rating.nodejs.scale_10``…), a canonical fact with ``user``
   provenance via ``apps.profile.services.set_fact``. That teaches every
   wording and language of the same intent, not just the exact text.

Never raises: learning must not break answer persistence. Sensitive
questions (legal declarations, consent, demographics) are refused by
``AnswerCache`` and never become facts.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

_TEXT_KINDS = ("text", "number", "textarea", "")
_CHOICE_KINDS = ("select", "radio", "combobox")


def _resolve_option_index(answer: str, options: list[str]) -> str:
    """Telegram allows replying with an option number; store the label."""
    text = answer.strip()
    if options and re.fullmatch(r"\d{1,2}", text):
        index = int(text)
        if 1 <= index <= len(options) and text not in options:
            return options[index - 1]
    return text


def _intent_value(intent_name: str, answer: str) -> tuple[Any, str] | None:
    """Validate the answer shape for an intent and return (value, value_type)."""
    if intent_name in {"skill_years", "skill_rating", "language_rating"}:
        match = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*(years?|yrs?|jahre?|ans|anos|anni)?\s*", answer, re.I)
        if not match:
            return None
        return match.group(1).replace(",", "."), "string"
    if intent_name == "language_level":
        if not answer.strip() or len(answer) > 60:
            return None
        return answer.strip(), "string"
    return None


def learn_from_user_answer(
    question: str,
    answer: str,
    *,
    answer_type: str = "text",
    options: list[str] | str | None = None,
    applicant_id: str = "default",
) -> dict[str, Any]:
    """Persist a HITL answer as reusable memory. Returns what was stored."""
    outcome: dict[str, Any] = {"cache_entries": 0, "fact_key": None, "fact_outcome": None}
    try:
        if isinstance(options, str):
            try:
                options = json.loads(options)
            except (TypeError, ValueError):
                options = None
        option_list = [str(o) for o in (options or []) if str(o or "").strip()]
        text = _resolve_option_index(str(answer or ""), option_list)
        if not question or not text:
            return outcome

        # 1. Exact-question memory.
        try:
            from apps.knowledge.resolution.answer_cache import AnswerCache
            from apps.forms.normalizer import canonicalize

            cache = AnswerCache()
            kinds = _CHOICE_KINDS if option_list else _TEXT_KINDS
            if str(answer_type).lower() == "boolean":
                kinds = ("checkbox", "radio", "select", "text")
            sig = tuple(sorted(option_list))[:30] if option_list else ()
            for kind in kinds:
                stored = cache.put(
                    question=question,
                    canonical=canonicalize(question),
                    answer=text,
                    confidence=1.0,
                    provider="user",
                    kind=kind,
                    options=sig,
                )
                outcome["cache_entries"] += int(bool(stored))
        except Exception as exc:
            logger.info("ANSWER_LEARNING_CACHE_FAILED %s", type(exc).__name__)

        # 2. Intent memory as a canonical fact.
        try:
            from apps.forms.intents import classify

            intent = classify(question, "", option_list)
            key = intent.memory_key if intent else None
            shaped = _intent_value(intent.name, text) if key else None
            if key and shaped:
                from apps.profile.services import set_fact

                value, value_type = shaped
                _fact, fact_outcome = set_fact(
                    applicant_id=applicant_id,
                    key=key,
                    value=value,
                    value_type=value_type,
                    provenance="user",
                    changed_by="hitl",
                    reason=f"learned from HITL answer: {question[:120]}",
                )
                outcome["fact_key"] = key
                outcome["fact_outcome"] = fact_outcome
        except Exception as exc:
            logger.info("ANSWER_LEARNING_FACT_FAILED %s", type(exc).__name__)
    except Exception as exc:  # pragma: no cover - belt and braces
        logger.info("ANSWER_LEARNING_FAILED %s", type(exc).__name__)
    if outcome["cache_entries"] or outcome["fact_key"]:
        logger.info(
            "ANSWER_LEARNED cache_entries=%s fact_key=%s fact_outcome=%s",
            outcome["cache_entries"], outcome["fact_key"], outcome["fact_outcome"],
        )
    return outcome


def learn_from_pending_question(pending_question: Any) -> dict[str, Any]:
    """Convenience wrapper for a saved ``PendingUserQuestion`` row."""
    try:
        return learn_from_user_answer(
            str(getattr(pending_question, "question", "") or ""),
            str(
                getattr(pending_question, "normalized_answer", "")
                or getattr(pending_question, "raw_user_answer", "")
                or ""
            ),
            answer_type=str(getattr(pending_question, "answer_type", "text") or "text"),
            options=getattr(pending_question, "options_json", None),
        )
    except Exception:
        return {"cache_entries": 0, "fact_key": None, "fact_outcome": None}
