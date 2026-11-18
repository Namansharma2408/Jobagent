"""Async-boundary helpers for company intelligence.

JobAgent is synchronous, but the browser-backed source adapter uses
Playwright's *sync* façade, which marks the calling thread with a running
event loop in thread-local storage (Playwright calls ``asyncio._set_running_loop``
on its own loop after every call; see ``playwright._impl._sync_base``).
Django's ``async_unsafe`` guard (``django.utils.asyncio``) then rejects ORM
calls in that thread with ``SynchronousOnlyOperation`` — even though no
asyncio code is actually running in it and the loop is parked in a greenlet.

The rule enforced here:

* Browser work must not run in a thread that touches the ORM. The manage
  command runs the whole live collection inside a dedicated worker thread
  (``collect_in_thread``) so the calling thread never carries the marker.
* Self-contained persistence units run behind :func:`run_orm_safely`, which
  detects the marker and re-dispatches the whole unit to a dedicated worker
  thread. A fresh thread has no running-loop marker (``_running_loop`` is
  thread-local), so the ORM works there unchanged.

This is the same boundary the application service layer uses
(``apps.applications.services._run_db_operation``). It does not disable or
weaken Django's checks, never sets ``DJANGO_ALLOW_ASYNC_UNSAFE`` and never
replaces database transactions; it only decides *which thread* executes
them. Model instances cross the boundary freely (they carry their own
data); Django opens the worker thread's connection on demand.
"""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, TypeVar

from django.db import close_old_connections

T = TypeVar("T")


def thread_has_loop_marker() -> bool:
    """True when this thread carries a running-loop marker.

    Both a real asyncio context (``loop.is_running()``) and a thread marked
    by Playwright's sync façade (loop set in TLS but parked in a greenlet)
    report a loop here; both must keep the ORM off the calling thread.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


def run_orm_safely(func: Callable[[], T]) -> T:
    """Run a self-contained unit of ORM work.

    Normally executes directly in the current thread with zero overhead.
    When the current thread carries a loop marker, the unit runs in a
    dedicated worker thread instead, with connections closed before and
    after (mirroring ``apps.applications.services._run_db_operation``).

    The unit must be self-contained: it should not return lazy QuerySets —
    evaluate everything it needs inside ``func``. Model instances whose
    attributes are already loaded may be returned.
    """
    if not thread_has_loop_marker():
        return func()

    def _worker() -> T:
        close_old_connections()
        try:
            return func()
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=1, thread_name_prefix="company-intel-orm") as pool:
        return pool.submit(_worker).result()
