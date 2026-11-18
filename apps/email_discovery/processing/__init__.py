"""Batch Processing for Email Discovery."""

from __future__ import annotations

from apps.email_discovery.processing.batch import (
    BatchProcessor,
    BatchStats,
    run_batch_discovery,
)
from apps.email_discovery.processing.deduplication import (
    deduplicate_candidates,
    deduplicate_all_contacts,
)
from apps.email_discovery.processing.checkpoint import (
    save_checkpoint,
    load_checkpoint,
    get_resume_index,
    clear_checkpoint,
)

__all__ = [
    "BatchProcessor",
    "BatchStats",
    "run_batch_discovery",
    "deduplicate_candidates",
    "deduplicate_all_contacts",
    "save_checkpoint",
    "load_checkpoint",
    "get_resume_index",
    "clear_checkpoint",
]