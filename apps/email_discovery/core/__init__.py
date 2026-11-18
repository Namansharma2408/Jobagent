"""Core Email Discovery Engine."""

from __future__ import annotations

from apps.email_discovery.core.candidates import (
    PATTERN_TEMPLATES,
    ROLE_LOCALS,
    FREE_PROVIDERS,
    DISPOSABLE_DOMAINS,
    ascii_fold,
    name_parts,
    fill,
    candidate_emails,
    is_role_account,
    is_disposable,
    is_free_provider,
    is_common_pattern,
    domain_of,
    is_probable_domain,
    local_tokens,
    normalize_email,
)

from apps.email_discovery.core.patterns import (
    derive_pattern,
    learn_from_email,
    learned_candidates,
    matches_learned,
    get_domain_patterns,
)

from apps.email_discovery.core.scoring import (
    assess,
    score_signals,
)

from apps.email_discovery.core.domain_memory import (
    DomainFact,
    DomainMemory,
    build_domain_memory_from_company,
)

from apps.email_discovery.core.netcheck import (
    port25_open,
    check_host_port,
)

from apps.email_discovery.core.verification import (
    VerificationSignals,
    VerificationEngine,
)

__all__ = [
    # Candidates
    "PATTERN_TEMPLATES",
    "ROLE_LOCALS",
    "FREE_PROVIDERS",
    "DISPOSABLE_DOMAINS",
    "ascii_fold",
    "name_parts",
    "fill",
    "candidate_emails",
    "is_role_account",
    "is_disposable",
    "is_free_provider",
    "is_common_pattern",
    "domain_of",
    "is_probable_domain",
    "local_tokens",
    "normalize_email",
    # Patterns
    "derive_pattern",
    "learn_from_email",
    "learned_candidates",
    "matches_learned",
    "get_domain_patterns",
    # Scoring
    "assess",
    "score_signals",
    # Domain Memory
    "DomainFact",
    "DomainMemory",
    "build_domain_memory_from_company",
    # Netcheck
    "port25_open",
    "check_host_port",
    # Verification
    "VerificationSignals",
    "VerificationEngine",
]