"""Deduplication of contacts.

The hierarchy (highest confidence first):

1. a stable authorized source id (``source_name`` + ``source_record_id``);
2. a canonical professional profile URL;
3. normalized name + company + current title;
4. fuzzy matching (spelling, punctuation and transliteration variants) -
   only when the company also matches, so two people with the same
   name at different employers are never merged.

The primary record of a group is chosen by source reliability, then by
recency, then by completeness; every group keeps an audit trail in the
contact notes and in the provenance rows.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from difflib import SequenceMatcher

from apps.leadgen.companies import company_key
from apps.leadgen.personas import normalize_job_title, normalize_name


#: How much a source is trusted when two records disagree.
SOURCE_RELIABILITY: dict[str, float] = {
    "licensed_api": 0.9,
    "linkedin_export": 0.8,
    "operator_store": 0.7,
    "csv_import": 0.7,
    "user_export": 0.6,
    "web_discovery": 0.6,
}
DEFAULT_SOURCE_RELIABILITY = 0.5

#: Minimum similarity for a fuzzy name match.
DEFAULT_NAME_SIMILARITY = 0.92

#: Minimum similarity for the fuzzy title match.
DEFAULT_TITLE_SIMILARITY = 0.80


@dataclass
class DuplicateGroup:
    """A set of records that describe the same person."""

    group_id: str
    primary_id: str
    member_ids: list[str] = field(default_factory=list)
    method: str = ""
    confidence: float = 0.0


@dataclass
class DedupStats:
    total: int = 0
    groups: int = 0
    duplicates: int = 0
    by_method: dict[str, int] = field(default_factory=dict)

    @property
    def unique(self) -> int:
        return self.total - self.duplicates


def source_reliability(source_name: str | None) -> float:
    return SOURCE_RELIABILITY.get((source_name or "").lower(), DEFAULT_SOURCE_RELIABILITY)


def normalize_company_key(company_name: str | None, website: str | None = None) -> str:
    """Company key used for duplicate matching (domain wins when known)."""
    return company_key(company_name, website)


def _profile_key(url: str | None) -> str | None:
    raw = (url or "").strip().lower()
    if not raw:
        return None
    if raw.startswith("https://www.linkedin.com/in/"):
        return raw
    if raw.startswith("http://www.linkedin.com/in/"):
        return "https://" + raw[len("http://"):]
    return raw


def _completeness(contact) -> int:
    fields = (
        contact.current_job_title,
        contact.linkedin_profile_url,
        contact.current_company_name,
        contact.industry,
        contact.contact_country,
        contact.contact_city,
        contact.public_professional_contact_channel,
        contact.active_job_postings_url,
    )
    return sum(1 for value in fields if value)


class _UnionFind:
    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def add(self, item: str) -> None:
        self.parent.setdefault(item, item)

    def find(self, item: str) -> str:
        self.add(item)
        root = item
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[item] != root:
            self.parent[item], item = root, self.parent[item]
        return root

    def union(self, left: str, right: str) -> None:
        left_root, right_root = self.find(left), self.find(right)
        if left_root != right_root:
            self.parent[right_root] = left_root


def name_similarity(left: str | None, right: str | None) -> float:
    """Similarity of two names (0..1), accent/case insensitive."""
    a = normalize_name(left)
    b = normalize_name(right)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    return SequenceMatcher(None, a, b).ratio()


def title_similarity(left: str | None, right: str | None) -> float:
    a = normalize_job_title(left)
    b = normalize_job_title(right)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    return SequenceMatcher(None, a, b).ratio()


def _primary_score(contact) -> tuple:
    """Sort key for choosing the primary record of a group."""
    observed = contact.last_verified_at or contact.first_discovered_at
    timestamp = observed.timestamp() if observed is not None else 0.0
    return (
        -source_reliability(contact.source_name),
        -timestamp,
        -_completeness(contact),
        str(contact.contact_id),
    )


def find_duplicates(
    contacts: list,
    *,
    name_similarity_threshold: float = DEFAULT_NAME_SIMILARITY,
    title_similarity_threshold: float = DEFAULT_TITLE_SIMILARITY,
) -> list[DuplicateGroup]:
    """Group contacts that describe the same person.

    ``contacts`` is a list of Django ``Contact`` instances (or any
    object with the same attributes).  The result only contains groups
    with more than one member.
    """
    union = _UnionFind()
    for contact in contacts:
        union.add(str(contact.contact_id))

    # Indexes for the different matching strategies.
    by_source: dict[tuple[str, str], str] = {}
    by_profile: dict[str, str] = {}
    by_name_company_title: dict[tuple[str, str, str], str] = {}
    by_name_company: dict[tuple[str, str], list] = {}

    methods: dict[str, str] = {}

    def mark(left: str, right: str, method: str) -> None:
        union.union(left, right)
        methods.setdefault(f"{min(left, right)}|{max(left, right)}", method)

    for contact in contacts:
        cid = str(contact.contact_id)

        source_key = (contact.source_name or "", contact.source_record_id or "")
        if source_key[1]:
            existing = by_source.get(source_key)
            if existing:
                mark(existing, cid, "source_record_id")
            else:
                by_source[source_key] = cid

        profile = _profile_key(contact.linkedin_profile_url)
        if profile:
            existing = by_profile.get(profile)
            if existing:
                mark(existing, cid, "profile_url")
            else:
                by_profile[profile] = cid

        company = normalize_company_key(
            contact.current_company_name, contact.company_website
        )
        title = normalize_job_title(contact.current_job_title)
        name = normalize_name(contact.full_name)
        if name and company and title:
            key = (name, company, title)
            existing = by_name_company_title.get(key)
            if existing:
                mark(existing, cid, "name_company_title")
            else:
                by_name_company_title[key] = cid
        if name and company:
            by_name_company.setdefault((name, company), []).append(contact)

    # Fuzzy pass: same company + similar name (+ compatible title).
    for (name, company), members in by_name_company.items():
        if len(members) < 2:
            continue
        for index, left in enumerate(members):
            for right in members[index + 1 :]:
                left_id, right_id = str(left.contact_id), str(right.contact_id)
                if union.find(left_id) == union.find(right_id):
                    continue
                similarity = name_similarity(left.full_name, right.full_name)
                if similarity < name_similarity_threshold:
                    continue
                title_sim = title_similarity(
                    left.current_job_title, right.current_job_title
                )
                if title_sim < title_similarity_threshold:
                    continue
                mark(left_id, right_id, "fuzzy_name_company")

    # Build groups.
    buckets: dict[str, list] = {}
    for contact in contacts:
        buckets.setdefault(union.find(str(contact.contact_id)), []).append(contact)

    groups: list[DuplicateGroup] = []
    for index, (root, members) in enumerate(sorted(buckets.items())):
        if len(members) < 2:
            continue
        ordered = sorted(members, key=_primary_score)
        primary = ordered[0]
        method = "source_record_id"
        for member in members:
            for other in members:
                if member is other:
                    continue
                key = f"{min(str(member.contact_id), str(other.contact_id))}|{max(str(member.contact_id), str(other.contact_id))}"
                if key in methods:
                    method = methods[key]
                    break
            else:
                continue
            break
        groups.append(
            DuplicateGroup(
                group_id=f"dg{index:08d}",
                primary_id=str(primary.contact_id),
                member_ids=[str(member.contact_id) for member in members],
                method=method,
                confidence=1.0 if method != "fuzzy_name_company" else 0.8,
            )
        )
    return groups


def summarize(contacts: list, groups: list[DuplicateGroup]) -> DedupStats:
    stats = DedupStats(total=len(contacts), groups=len(groups))
    for group in groups:
        stats.duplicates += len(group.member_ids) - 1
        stats.by_method[group.method] = stats.by_method.get(group.method, 0) + 1
    return stats
