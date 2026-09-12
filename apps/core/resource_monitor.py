from __future__ import annotations

import gc
import os
import threading
import time
from dataclasses import dataclass, field
from typing import Any
from weakref import WeakSet

from apps.core.logging import get_logger


@dataclass
class ResourceSnapshot:
    """Snapshot of resource usage."""
    timestamp: float
    open_pages: int = 0
    open_contexts: int = 0
    browser_processes: int = 0
    memory_mb: float = 0.0
    thread_count: int = 0
    gc_objects: int = 0


class ResourceMonitor:
    """Monitor for detecting resource leaks."""
    
    def __init__(self, check_interval_seconds: float = 30.0):
        self.check_interval_seconds = check_interval_seconds
        self._lock = threading.Lock()
        self._page_refs: WeakSet = WeakSet()
        self._context_refs: WeakSet = WeakSet()
        self._snapshots: list[ResourceSnapshot] = []
        self._max_snapshots = 1000
        self._last_check = 0.0
        self._baseline_memory: float | None = None
        self.logger = get_logger(__name__)
    
    def register_page(self, page: Any) -> None:
        """Register a page for tracking."""
        with self._lock:
            self._page_refs.add(page)
    
    def register_context(self, context: Any) -> None:
        """Register a context for tracking."""
        with self._lock:
            self._context_refs.add(context)
    
    def get_current_snapshot(self) -> ResourceSnapshot:
        """Get current resource usage snapshot."""
        # Count live pages and contexts
        open_pages = len([p for p in self._page_refs if not getattr(p, 'is_closed', lambda: False)()])
        open_contexts = len(self._context_refs)
        
        # Get memory usage
        try:
            import psutil
            process = psutil.Process(os.getpid())
            memory_mb = process.memory_info().rss / (1024 * 1024)
        except ImportError:
            memory_mb = 0.0
        
        # Thread count
        thread_count = threading.active_count()
        
        # GC objects
        gc_objects = len(gc.get_objects())
        
        return ResourceSnapshot(
            timestamp=time.time(),
            open_pages=open_pages,
            open_contexts=open_contexts,
            browser_processes=0,  # Would need platform-specific code
            memory_mb=memory_mb,
            thread_count=thread_count,
            gc_objects=gc_objects,
        )
    
    def check_and_record(self) -> ResourceSnapshot:
        """Check resources and record snapshot."""
        now = time.time()
        if now - self._last_check < self.check_interval_seconds:
            return self.get_current_snapshot()
        
        self._last_check = now
        snapshot = self.get_current_snapshot()
        
        with self._lock:
            self._snapshots.append(snapshot)
            if len(self._snapshots) > self._max_snapshots:
                self._snapshots = self._snapshots[-self._max_snapshots:]
        
        # Check for leaks
        if self._baseline_memory is not None:
            memory_growth = snapshot.memory_mb - self._baseline_memory
            if memory_growth > 100:  # 100MB growth
                self.logger.warning(
                    f"Memory growth detected: +{memory_growth:.1f}MB "
                    f"(current: {snapshot.memory_mb:.1f}MB)"
                )
        
        if snapshot.open_pages > 50:
            self.logger.warning(f"High page count: {snapshot.open_pages} open pages")
        
        if snapshot.open_contexts > 10:
            self.logger.warning(f"High context count: {snapshot.open_contexts} open contexts")
        
        if snapshot.thread_count > 100:
            self.logger.warning(f"High thread count: {snapshot.thread_count} threads")
        
        return snapshot
    
    def set_baseline(self) -> None:
        """Set baseline for leak detection."""
        snapshot = self.get_current_snapshot()
        self._baseline_memory = snapshot.memory_mb
        self.logger.info(f"Resource baseline set: {snapshot.memory_mb:.1f}MB memory")
    
    def get_history(self) -> list[ResourceSnapshot]:
        with self._lock:
            return list(self._snapshots)
    
    def reset(self) -> None:
        """Reset the resource monitor."""
        with self._lock:
            self._page_refs = WeakSet()
            self._context_refs = WeakSet()
            self._snapshots = []
            self._last_check = 0.0
            self._baseline_memory = None
    
    def get_trend(self, window: int = 10) -> dict[str, Any]:
        """Get resource trend over recent snapshots."""
        with self._lock:
            if len(self._snapshots) < 2:
                return {"insufficient_data": True}
            
            recent = self._snapshots[-window:]
            if len(recent) < 2:
                return {"insufficient_data": True}
            
            memory_trend = recent[-1].memory_mb - recent[0].memory_mb
            page_trend = recent[-1].open_pages - recent[0].open_pages
            context_trend = recent[-1].open_contexts - recent[0].open_contexts
            thread_trend = recent[-1].thread_count - recent[0].thread_count
            
            return {
                "memory_trend_mb": memory_trend,
                "page_trend": page_trend,
                "context_trend": context_trend,
                "thread_trend": thread_trend,
                "snapshots_analyzed": len(recent),
            }


# Global resource monitor
_global_resource_monitor: ResourceMonitor | None = None


def get_resource_monitor() -> ResourceMonitor:
    global _global_resource_monitor
    if _global_resource_monitor is None:
        _global_resource_monitor = ResourceMonitor()
    return _global_resource_monitor


def reset_resource_monitor() -> None:
    global _global_resource_monitor
    if _global_resource_monitor is not None:
        _global_resource_monitor = ResourceMonitor()