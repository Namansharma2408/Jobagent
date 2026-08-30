"""Run-log error classification, ported verbatim from the FastAPI era."""

from __future__ import annotations

import re

# (regex, severity, explanation, suggestion)
ERROR_PATTERNS: list[tuple[str, str, str, str]] = [
    (
        r"security|challenge|captcha|checkpoint",
        "warning",
        "LinkedIn showed a security challenge (CAPTCHA / checkpoint) and the agent stopped for safety.",
        "Run the agent in non-headless mode and solve the challenge manually; avoid very high application rates.",
    ),
    (
        r"Easy Apply not available",
        "info",
        "The job posting has no Easy Apply button, so it was skipped.",
        "Nothing to fix. Enable 'allow_external_applications' in search_config.json to also apply on company sites.",
    ),
    (
        r"TimeoutError|Timeout .*exceeded|timeout",
        "error",
        "A page element or navigation took too long to respond and the operation timed out.",
        "Usually a slow network or LinkedIn being unresponsive. Retry the job; if persistent, increase timeouts.",
    ),
    (
        r"Target page, context or browser has been closed|Target closed|Browser closed",
        "error",
        "The browser tab/context was closed while the agent was still working on the job.",
        "Often caused by a crash or manual interruption. Re-run the agent; check memory usage if it repeats.",
    ),
    (
        r"locator\.(click|fill|wait_for)",
        "error",
        "The agent could not find or interact with a form element (button/input) before timing out.",
        "LinkedIn's DOM likely changed or a modal blocked the click. Capture a screenshot with dom_debug.py and update selectors.",
    ),
    (
        r"Element is not visible|not attached to the DOM|intercept",
        "error",
        "An element existed but was hidden, removed, or covered by another element when clicked.",
        "Usually a loading overlay or an unexpected dialog. Retry; if consistent, add overlay-dismissal handling.",
    ),
    (
        r"net::ERR|NetError|ERR_NAME_NOT_RESOLVED|ERR_CONNECTION",
        "error",
        "A network-level failure occurred while loading a LinkedIn page.",
        "Check your internet connection / proxy / VPN settings and retry.",
    ),
    (
        r"LoginError|login failed|not logged in|signed out",
        "error",
        "LinkedIn authentication failed or the session expired mid-run.",
        "Re-login manually once via non-headless mode so data/browser_profile stores a fresh session.",
    ),
    (
        r"max.*steps|step limit|max_steps",
        "warning",
        "The agent hit its step limit before finishing this application.",
        "Raise 'max_agent_steps_per_job' in search_config.json, or the form may need answers missing from knowledge.json.",
    ),
    (
        r"ollama|llm|openrouter|provider",
        "warning",
        "The LLM answer provider failed while resolving a question.",
        "Ensure Ollama is running (or OpenRouter key is valid). Cached/knowledge answers are used first, so impact is limited.",
    ),
    (
        r"JSONDecodeError|Invalid JSON|corrupt",
        "error",
        "A state/config file could not be parsed as JSON.",
        "Restore from a backup or fix the malformed file mentioned in the message.",
    ),
    (
        r"limit reached|Daily.*limit",
        "info",
        "The configured per-run/daily application limit was reached, so the run stopped early.",
        "Expected behavior. Adjust 'max_applications_per_run' if you want more applications per run.",
    ),
    (
        r"answer_status|required question|unanswered|no answer",
        "warning",
        "A required form question had no confident answer available.",
        "Add the question/answer pair to config/knowledge.json so future forms can be filled automatically.",
    ),
]


def explain_error(note: str) -> dict:
    text = note or ""
    lowered = text.lower()
    for pattern, severity, explanation, suggestion in ERROR_PATTERNS:
        if re.search(pattern, lowered):
            return {
                "severity": severity,
                "explanation": explanation,
                "suggestion": suggestion,
            }
    if text:
        return {
            "severity": "error",
            "explanation": f"The agent raised an unexpected error: {text}",
            "suggestion": "Check the latest run log in logs/ for the full traceback around this failure.",
        }
    return {
        "severity": "info",
        "explanation": "No note recorded for this entry.",
        "suggestion": "",
    }
