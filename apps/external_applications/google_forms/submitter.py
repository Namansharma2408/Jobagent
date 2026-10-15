"""Fill, validate, submit, and verify Google Forms applications."""

from __future__ import annotations

import re
from typing import Any

from apps.forms.normalizer import normalize

_CONFIRMATION_PHRASES = (
    "your response has been recorded",
    "your response has been submitted",
    "response recorded",
    "thank you for your response",
    "thanks for your response",
    "your answer has been recorded",
)

_ERROR_PHRASES = (
    "this field is required",
    "this is a required question",
    "required question",
    "please answer",
    "enter a valid",
    "invalid",
)


def is_confirmation_text(text: str | None) -> bool:
    if not text:
        return False
    lowered = text.lower()
    return any(phrase in lowered for phrase in _CONFIRMATION_PHRASES)


def is_confirmation_url(url: str | None) -> bool:
    if not url:
        return False
    lowered = url.lower()
    return any(
        marker in lowered
        for marker in (
            "formresponse",
            "viewresponse",
            "/formresponse",
            "thanks",
            "submitted",
        )
    )


def detect_submission_error(text: str | None) -> str | None:
    if not text:
        return None
    lowered = text.lower()
    for phrase in _ERROR_PHRASES:
        if phrase in lowered:
            return phrase
    return None


def fill_form(page: Any, fields: list[dict[str, Any]]) -> dict[str, Any]:
    """Fill resolved fields in the page. Returns per-type counters."""
    stats = {"filled": 0, "skipped": 0, "failed": 0}

    for field in fields:
        answer = field.get("resolved_answer")
        kind = (field.get("type") or "text").lower()

        try:
            _fill_one(page, field, answer, kind)
            stats["filled"] += 1
        except Exception as exc:
            stats["failed"] += 1
            print(
                f"[GoogleForms] fill failed for "
                f"{field.get('question')!r}: "
                f"{type(exc).__name__}: {exc}"
            )

    return stats


def _fill_one(page, field, answer, kind) -> None:
    if kind in ("text", "email", "url", "tel", "number", "date"):
        locator = page.locator(f'[data-ja-idx="{field["dom_idx"]}"]').first
        locator.fill(str(answer), timeout=10_000)
        return

    if kind == "textarea":
        locator = page.locator(f'[data-ja-idx="{field["dom_idx"]}"]').first
        locator.fill(str(answer), timeout=10_000)
        return

    if kind == "radio":
        target = _match_option_label(field.get("options") or [], answer)
        if not target:
            raise ValueError(f"no option matches {answer!r}")
        locator = page.locator(f'[data-ja-idx="{target["dom_idx"]}"]').first
        locator.click(timeout=10_000)
        return

    if kind == "checkbox":
        _fill_checkbox(page, field, answer)
        return

    if kind == "select":
        _fill_select(page, field, answer)
        return

    if kind == "file":
        locator = page.locator(f'[data-ja-idx="{field["dom_idx"]}"]').first
        locator.set_input_files(str(answer), timeout=15_000)
        return

    raise ValueError(f"unsupported field type {kind!r}")


def _match_option_label(options, answer):
    if not options:
        return None
    target = normalize(answer)
    for opt in options:
        if normalize(opt.get("label", "")) == target:
            return opt
    for opt in options:
        label = normalize(opt.get("label", ""))
        if label and (label.startswith(target) or target.startswith(label)):
            return opt
    for opt in options:
        if target and target in normalize(opt.get("label", "")):
            return opt
    return None


def _fill_checkbox(page, field, answer) -> None:
    answer_text = (answer or "").strip()
    options = field.get("options") or []

    # Multi-select: the resolved answer may name several labels, joined
    # by commas / 'and' / ';'.
    parts = re.split(r"[;,]|\band\b", answer_text)
    wanted = [normalize(p) for p in parts if p.strip()]

    if len(options) == 1:
        only = options[0]
        if _is_affirmative(answer_text) or normalize(only["label"]) in wanted:
            page.locator(f'[data-ja-idx="{only["dom_idx"]}"]').first.click(
                timeout=10_000
            )
            return
        # Not an affirmative answer: leave it unchecked deliberately.
        return

    matched_any = False
    for opt in options:
        if normalize(opt["label"]) in wanted:
            page.locator(f'[data-ja-idx="{opt["dom_idx"]}"]').first.click(
                timeout=10_000
            )
            matched_any = True

    if not matched_any:
        raise ValueError(f"no checkbox option matches {answer!r}")


def _is_affirmative(value: str) -> bool:
    lowered = (value or "").strip().lower()
    return lowered in {
        "yes",
        "y",
        "true",
        "1",
        "i agree",
        "agree",
        "checked",
        "yes, i agree",
    }


def _fill_select(page, field, answer) -> None:
    trigger = page.locator(f'[data-ja-idx="{field["dom_idx"]}"]').first
    trigger.click(timeout=10_000)
    page.wait_for_timeout(600)

    options = page.locator('[role="option"]')
    count = min(options.count(), 200)
    target = normalize(answer)
    for index in range(count):
        try:
            text = (options.nth(index).inner_text(timeout=500) or "")
        except Exception:
            continue
        if normalize(text) == target:
            options.nth(index).click(timeout=5_000)
            return
        if target and target in normalize(text):
            options.nth(index).click(timeout=5_000)
            return

    raise ValueError(f"no dropdown option matches {answer!r}")


def validate_required(fields: list[dict[str, Any]]) -> list[str]:
    """Return required questions that still have no resolved answer."""
    missing = []
    for field in fields:
        if field.get("required") and not field.get("resolved_answer"):
            missing.append(field.get("question") or "?")
    return missing


def submit_form(page: Any) -> bool:
    """Click the form's submit control. Returns True when clicked."""
    try:
        button = page.locator(
            'div[role="button"]:has-text("Submit"), '
            'button:has-text("Submit"), '
            'input[type="submit"]'
        ).first
        button.click(timeout=15_000)
        return True
    except Exception:
        return False


def verify_submission(page: Any) -> dict[str, Any]:
    """Inspect the page after submission; return verification details."""
    try:
        page.wait_for_timeout(2000)
    except Exception:
        pass

    url = ""
    try:
        url = page.url or ""
    except Exception:
        pass

    body = ""
    try:
        body = page.locator("body").inner_text(timeout=5_000) or ""
    except Exception:
        pass

    if is_confirmation_text(body) or is_confirmation_url(url):
        return {
            "ok": True,
            "confirmation_text": _first_confirmation_line(body),
            "url": url,
        }

    error = detect_submission_error(body)
    if error:
        return {"ok": False, "error": error, "url": url}

    return {"ok": False, "error": "submission not verified", "url": url}


def _first_confirmation_line(body: str) -> str:
    for line in body.splitlines():
        if any(
            phrase in line.lower() for phrase in _CONFIRMATION_PHRASES
        ):
            return line.strip()[:300]
    return body.strip()[:300]
