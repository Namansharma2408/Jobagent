"""
Network connectivity checks for email verification.
"""

from __future__ import annotations

import socket
from functools import lru_cache


# Test hosts for port 25 connectivity
_PORT25_TEST_HOSTS = (
    "aspmx.l.google.com",
    "mx1.mail.icloud.com",
    "smtp.gmail.com",
)


@lru_cache(maxsize=1)
def port25_open(timeout: float = 5.0) -> bool:
    """Check if port 25 is open by testing connection to known mail servers.

    Cached per-process since this doesn't change during a run.
    """
    for host in _PORT25_TEST_HOSTS:
        try:
            with socket.create_connection((host, 25), timeout=timeout):
                return True
        except (socket.timeout, ConnectionRefusedError, OSError):
            continue
    return False


def clear_port25_cache() -> None:
    """Clear the port 25 cache (for testing)."""
    port25_open.cache_clear()


def check_host_port(host: str, port: int = 25, timeout: float = 5.0) -> bool:
    """Check if a specific host:port is reachable."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        return False