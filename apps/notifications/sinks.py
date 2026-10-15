"""Optional notification sinks (Phase 26).

Sinks are fire-and-forget observers: discovery, persistence, queueing, and
the application worker NEVER depend on them. The database/state machine
remains authoritative; a failing sink must never break the pipeline
(:func:`notify_safely` swallows every sink error).

- :class:`LogNotificationSink` — default; structured log lines only.
- :class:`TelegramNotificationSink` — optional wrapper around the existing
  Telegram client; used only for human-interest events (source failing,
  manual review, unknown submission). Requires explicit construction with
  a chat id; never a core-pipeline dependency.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Protocol

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class NotificationEvent:
    kind: str
    title: str
    body: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class NotificationSink(Protocol):
    def send(self, event: NotificationEvent) -> None: ...


class LogNotificationSink:
    """Default sink: log lines, no external dependencies."""

    def __init__(self, *, level: int = logging.WARNING) -> None:
        self.level = level

    def send(self, event: NotificationEvent) -> None:
        logger.log(
            self.level,
            "[notify:%s] %s%s",
            event.kind,
            event.title,
            f" — {event.body}" if event.body else "",
        )


class TelegramNotificationSink:
    """Optional Telegram delivery reusing the existing Telegram client."""

    def __init__(self, chat_id: str) -> None:
        self.chat_id = chat_id

    def send(self, event: NotificationEvent) -> None:
        from apps.notifications.telegram_client import send_telegram_message

        text = f"*{event.title}*"
        if event.body:
            text += f"\n{event.body}"
        send_telegram_message(self.chat_id, text)


def notify_safely(sink: NotificationSink | None,
                  event: NotificationEvent) -> None:
    """Deliver ``event``; sink failures never propagate to the pipeline."""
    if sink is None:
        return
    try:
        sink.send(event)
    except Exception as exc:
        logger.debug("[notify] sink failed for %s: %s", event.kind, exc)
