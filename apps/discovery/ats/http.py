"""Shared HTTP helper for ATS providers.

One place for timeouts, User-Agent, error classification and
Retry-After handling so providers stay thin parsers. Uses ``requests``
(the same transport as the existing ``apps.jobboards.boards.ats``
fetchers) — no browser, no async, matching the sync Django codebase.
"""

from __future__ import annotations

import logging
import time
from typing import Any

import requests

from apps.discovery.ats.types import (
    ATSConfigurationError,
    ATSRateLimited,
    ATSTransientError,
)

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0 Safari/537.36"
)

DEFAULT_TIMEOUT_S = 20


def ats_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    return session


def get_json(
    session: requests.Session,
    url: str,
    *,
    provider: str,
    timeout_s: int = DEFAULT_TIMEOUT_S,
    params: dict[str, Any] | None = None,
) -> Any:
    """GET ``url`` and return the decoded JSON body.

    Raises:
        ATSConfigurationError: HTTP 4xx (invalid board identifier, etc.).
            Never retried.
        ATSRateLimited: HTTP 429. Retryable; honors Retry-After upstream.
        ATSTransientError: timeouts, connections, HTTP 5xx, bad JSON.
            Retryable.
    """
    started = time.monotonic()
    try:
        response = session.get(url, params=params, timeout=timeout_s)
    except requests.Timeout as exc:
        raise ATSTransientError(provider, f"timeout after {timeout_s}s: {exc}") from exc
    except requests.ConnectionError as exc:
        raise ATSTransientError(provider, f"connection error: {exc}") from exc
    except requests.RequestException as exc:
        raise ATSTransientError(provider, f"request error: {exc}") from exc

    elapsed_ms = (time.monotonic() - started) * 1000.0

    if response.status_code == 429:
        retry_after = response.headers.get("Retry-After")
        logger.warning(
            "[ats:%s] rate limited (429) retry_after=%r url=%s",
            provider,
            retry_after,
            url,
        )
        raise ATSRateLimited(
            provider,
            f"HTTP 429 for {url}",
            status_code=429,
            retry_after=retry_after,
        )

    if 500 <= response.status_code <= 599:
        raise ATSTransientError(
            provider,
            f"HTTP {response.status_code} for {url}",
            status_code=response.status_code,
        )

    if 400 <= response.status_code <= 499:
        # 404 almost always means an unknown board token / site name.
        raise ATSConfigurationError(
            provider,
            f"HTTP {response.status_code} for {url}: invalid board identifier?",
            status_code=response.status_code,
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise ATSTransientError(
            provider, f"malformed JSON from {url}: {exc}"
        ) from exc

    logger.debug(
        "[ats:%s] GET %s -> %s in %.0fms",
        provider,
        url,
        response.status_code,
        elapsed_ms,
    )
    return payload
