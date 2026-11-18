"""
Per-domain email *pattern learning* — the deliverability flywheel.

Every time a ground-truth email turns up for a domain (a company site page, a
public commit, an SMTP-verified hit), we infer the company's local-part *shape*
and remember it. The next person we resolve at that domain inherits the learned
pattern, so a single observation upgrades every future guess from a shot in the
dark to a near-certainty.

All functions here are pure (no network, no I/O) so the inference is unit-tested
directly; persistence is delegated to the caller's Django ORM.

Ported from OpenLeads `openleads/emails/patterns.py` with adaptations for JobAgent.
"""

from __future__ import annotations


from apps.email_discovery.core.candidates import (
    PATTERN_TEMPLATES,
    fill,
    is_free_provider,
    name_parts,
)
from apps.email_discovery.models import CompanyEmailPattern


def derive_pattern(local_part: str, full_name: str) -> str | None:
    """Infer which template produced ``local_part`` for ``full_name``.

    e.g. ``derive_pattern("ada.lovelace", "Ada Lovelace")`` -> ``"{first}.{last}"``.
    Returns the most specific matching template, or None if nothing matches.
    """
    first, last = name_parts(full_name)
    if not first:
        return None
    local = (local_part or "").lower().strip()
    # Prefer the most *informative* template (longest rendered form) to avoid
    # e.g. "{first}" matching "adalovelace" when "{first}{last}" is the real one.
    matches = []
    for tmpl in PATTERN_TEMPLATES:
        rendered = fill(tmpl, first, last)
        if rendered and rendered == local:
            matches.append(tmpl)
    if not matches:
        return None
    matches.sort(key=lambda t: len(fill(t, first, last) or ""), reverse=True)
    return matches[0]


def learn_from_email(
    company,
    domain: str,
    email: str,
    full_name: str,
) -> str | None:
    """Derive a pattern from a real ``email`` for ``full_name`` and persist it.

    Returns the learned pattern (or None). Skips free/personal providers, where a
    local-part shape says nothing about anyone else.
    """
    if not email or "@" not in email or company is None or not domain:
        return None
    local, _, email_domain = email.lower().partition("@")
    if email_domain != domain.lower():
        return None
    if is_free_provider(domain):
        return None
    pattern = derive_pattern(local, full_name)
    if pattern:
        # Persist via Django ORM
        obj, created = CompanyEmailPattern.objects.update_or_create(
            company=company,
            domain=domain.lower(),
            pattern=pattern,
            defaults={
                "confidence": 1.0,  # Will be updated based on supporting examples
            },
        )
        # Add supporting example
        examples = list(obj.supporting_examples or [])
        example = {"email": email, "name": full_name, "source": "verified"}
        if example not in examples:
            examples.append(example)
            obj.supporting_examples = examples
            # Update confidence based on number of examples
            obj.confidence = min(1.0, 0.5 + 0.1 * len(examples))
            obj.save(update_fields=["supporting_examples", "confidence", "updated_at"])
    return pattern


def learned_candidates(company, full_name: str, domain: str) -> list[str]:
    """Emails for ``full_name`` built from patterns already learned for ``domain``.

    Strongest-supported pattern first. Empty if nothing learned (or no company).
    """
    if company is None or not domain:
        return []
    first, last = name_parts(full_name)
    if not first:
        return []
    out: list[str] = []
    # Order by confidence (most confident first)
    patterns = CompanyEmailPattern.objects.filter(
        company=company, domain__iexact=domain
    ).order_by("-confidence")
    for row in patterns:
        rendered = fill(row.pattern, first, last)
        if rendered:
            addr = f"{rendered}@{domain.lower()}"
            if addr not in out:
                out.append(addr)
    return out


def matches_learned(company, email: str, full_name: str) -> bool:
    """True if ``email`` is exactly what a learned pattern for its domain predicts."""
    if company is None or not email or "@" not in email:
        return False
    domain = email.split("@", 1)[1].lower()
    return email.lower() in learned_candidates(company, full_name, domain)


def get_domain_patterns(company) -> list[dict]:
    """Get all learned patterns for a company's domains as dicts."""
    if company is None:
        return []
    return list(
        CompanyEmailPattern.objects.filter(company=company)
        .order_by("-confidence")
        .values("domain", "pattern", "confidence", "supporting_examples")
    )