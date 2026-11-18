"""Checkpoint utilities for resumable batch processing."""

from __future__ import annotations

from apps.email_discovery.models import EmailDiscoveryRun


def save_checkpoint(
    run: EmailDiscoveryRun,
    last_processed_index: int,
    contacts_processed: int,
    provider_states: dict | None = None,
) -> None:
    """Save checkpoint for a discovery run."""
    checkpoint = {
        "last_processed_index": last_processed_index,
        "contacts_processed": contacts_processed,
        "provider_states": provider_states or {},
        "saved_at": __import__('time').time(),
    }
    run.checkpoint = checkpoint
    run.save(update_fields=["checkpoint", "updated_at"])


def load_checkpoint(run: EmailDiscoveryRun) -> dict:
    """Load checkpoint from a discovery run."""
    return run.checkpoint or {}


def get_resume_index(run: EmailDiscoveryRun) -> int:
    """Get the index to resume from."""
    checkpoint = run.checkpoint or {}
    return checkpoint.get("last_processed_index", 0)


def clear_checkpoint(run: EmailDiscoveryRun) -> None:
    """Clear checkpoint for a run."""
    run.checkpoint = {}
    run.save(update_fields=["checkpoint", "updated_at"])