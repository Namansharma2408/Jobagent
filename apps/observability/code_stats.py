"""In-process CODE counter — Phase 6 item 37.

CODEs emitted through `field_trace.log_field_event` are counted
directly. All other `logging`-based emissions containing `CODE=<NAME>`
are counted by the root-logger filter installed via `install()`
(wired from `apps.core.logging.setup_logging`). Print-based sites
call `record()` explicitly.
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from typing import Mapping


_counts: Counter[str] = Counter()

_CODE_RE = re.compile(r"CODE=([A-Z][A-Z0-9_]*)")


def record(code: str) -> None:
    _ensure_handler_filters()
    if code:
        _counts[str(code).strip().upper()] += 1


def summary() -> Mapping[str, int]:
    _ensure_handler_filters()
    return dict(_counts.most_common())


def reset() -> None:
    _counts.clear()


class _CodeCountingFilter(logging.Filter):
    """Count CODE= tokens on every log record (all loggers)."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:
            return True
        try:
            for match in _CODE_RE.finditer(message):
                _counts[match.group(1)] += 1
        except Exception:
            pass
        return True


_installed = False
_seen_handlers: set[int] = set()
_shared_filter: _CodeCountingFilter | None = None


def _ensure_handler_filters() -> None:
    """Attach the shared filter to any root handler missing it.

    `basicConfig(force=True)` replaces handlers, which would silently
    drop the counter. Re-ensuring on every record/summary keeps the
    count exact without monkeypatching logging internals.
    """
    global _shared_filter
    try:
        if _shared_filter is None:
            _shared_filter = _CodeCountingFilter()
        root = logging.getLogger()
        for handler in list(root.handlers):
            if id(handler) in _seen_handlers:
                continue
            try:
                handler.addFilter(_shared_filter)
            except Exception:
                pass
            _seen_handlers.add(id(handler))
    except Exception:
        pass


def install() -> None:
    """Attach the counting filter (idempotent).

    NOTE: `Logger.addFilter` on the root logger does NOT see records
    created by child loggers (filters are checked on the originating
    logger only). The filter is therefore attached to the root
    HANDLERS, which observe every propagated record.
    """
    global _installed
    if _installed:
        _ensure_handler_filters()
        return
    try:
        logging.getLogger().addFilter(_CodeCountingFilter())
        _ensure_handler_filters()
        _installed = True
    except Exception:
        pass
