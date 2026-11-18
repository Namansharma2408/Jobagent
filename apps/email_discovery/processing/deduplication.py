"""Candidate Deduplication — merge duplicate email candidates."""

from __future__ import annotations

from apps.email_discovery.models import EmailCandidate


def deduplicate_candidates(contact) -> int:
    """Deduplicate email candidates for a contact.

    Keeps the candidate with highest discovery_confidence.
    Merges evidence from duplicates.

    Returns number of duplicates removed.
    """
    candidates = EmailCandidate.objects.filter(contact=contact).order_by(
        "normalized_email", "-discovery_confidence"
    )

    seen = {}
    duplicates = 0

    for cand in candidates:
        key = cand.normalized_email
        if key in seen:
            # Merge evidence
            primary = seen[key]
            primary.evidence_json = {**primary.evidence_json, **cand.evidence_json}
            primary.source_url = primary.source_url or cand.source_url
            primary.save(update_fields=["evidence_json", "source_url"])
            cand.delete()
            duplicates += 1
        else:
            seen[key] = cand

    return duplicates


def deduplicate_all_contacts() -> int:
    """Deduplicate candidates across all contacts."""
    from apps.leadgen.models import Contact

    total = 0
    for contact in Contact.objects.iterator():
        total += deduplicate_candidates(contact)
    return total