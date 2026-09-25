from __future__ import annotations

import logging
import sys
from typing import Any


def setup_logging(
    level: int = logging.INFO,
    format_string: str | None = None,
) -> logging.Logger:
    """
    Configure structured logging for the application.

    Args:
        level: Logging level (default: INFO)
        format_string: Custom format string (default: structured format with timestamp, level, module, message)

    Returns:
        Root logger instance
    """
    if format_string is None:
        format_string = (
            "%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s"
        )

    logging.basicConfig(
        level=level,
        format=format_string,
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )

    # Phase 6 item 37: count CODE= tokens for the end-of-run summary.
    try:
        from apps.observability.code_stats import install as _install_codes

        _install_codes()
    except Exception:
        pass

    root_logger = logging.getLogger()
    return root_logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance for a module."""
    return logging.getLogger(name)


class StructuredLogger:
    """Wrapper for structured logging with context."""

    def __init__(self, logger: logging.Logger, context: dict[str, Any] | None = None):
        self._logger = logger
        self._context = context or {}

    def _log(self, level: int, message: str, **kwargs: Any) -> None:
        extra = {**self._context, **kwargs}
        if extra:
            message = f"{message} | context={extra}"
        self._logger.log(level, message)

    def debug(self, message: str, **kwargs: Any) -> None:
        self._log(logging.DEBUG, message, **kwargs)

    def info(self, message: str, **kwargs: Any) -> None:
        self._log(logging.INFO, message, **kwargs)

    def warning(self, message: str, **kwargs: Any) -> None:
        self._log(logging.WARNING, message, **kwargs)

    def error(self, message: str, exc_info: bool = False, **kwargs: Any) -> None:
        if exc_info:
            self._logger.exception(message)
        else:
            self._log(logging.ERROR, message, **kwargs)

    def critical(self, message: str, exc_info: bool = False, **kwargs: Any) -> None:
        if exc_info:
            self._logger.critical(message, exc_info=True)
        else:
            self._log(logging.CRITICAL, message, **kwargs)

    def with_context(self, **kwargs: Any) -> "StructuredLogger":
        """Create a new logger with additional context."""
        new_context = {**self._context, **kwargs}
        return StructuredLogger(self._logger, new_context)


def log_exception(logger: logging.Logger, message: str, **kwargs: Any) -> None:
    """Log an exception with full traceback.

    exc_info defaults to True but an explicit caller value wins:
    forwarding both unconditionally used to pass exc_info twice,
    which broke the error handler itself and masked the original
    exception.
    """
    kwargs.setdefault("exc_info", True)
    logger.error(message, **kwargs)


def log_security_event(
    logger: logging.Logger,
    event_type: str,
    details: str,
    severity: str = "warning",
    **kwargs: Any,
) -> None:
    """Log security-related events with appropriate severity."""
    level_map = {
        "info": logging.INFO,
        "warning": logging.WARNING,
        "error": logging.ERROR,
        "critical": logging.CRITICAL,
    }
    level = level_map.get(severity.lower(), logging.WARNING)
    logger.log(
        level,
        f"SECURITY_EVENT | type={event_type} | {details}",
        extra={"security_event": True, "event_type": event_type, **kwargs},
    )


# Initialize default logging
setup_logging()