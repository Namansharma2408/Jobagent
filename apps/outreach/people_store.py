"""Persistent candidate store (sqlite) for the People-page workflow.



Lives in the existing project database (data/jobagent.db by default)

so we do NOT introduce a second database. Identity key is the

canonical profile URL.

"""



from __future__ import annotations



import json

import sqlite3

import threading

import time

from pathlib import Path

from typing import Any



from apps.outreach.people_parser import canonical_profile_url



DEFAULT_DB_PATH = Path("data/jobagent.db")


# Versioned, backward-compatible schema bookkeeping for the people queue.
# v1: base candidate table + additive classification-provenance columns.
# v2: review-decision audit recorded inside existing columns
#     (exclusion_reason + metadata_json) -- no candidate-table ALTER required,
#     so existing databases are never reset, recreated, or deleted.
PEOPLE_SCHEMA_VERSION = 2



CANDIDATE_STATUSES = (

    "discovered",

    "classified",

    "queued",

    "processed",

    "requested",

    "pending",

    "connected",

    "excluded",

    "failed",

    "unknown",

    "in_review",

    "ready_for_manual_outreach",

    "manual_action_required",

    "resolved",

    "skipped",

    "blocked",

    "error",

)


_PROCESSED_STATUSES = {"processed", "requested", "pending", "connected", "resolved", "skipped"}


# Queue states that count as outstanding work: the strict exploration gate
# refuses a new exploration run while any candidate is in one of these.
# RESOLVED and SKIPPED are the only terminal queue states.
_OUTSTANDING_STATUSES = {
    "queued",
    "classified",
    "failed",
    "in_review",
    "ready_for_manual_outreach",
    "manual_action_required",
    "blocked",
    "error",
}


def outstanding_statuses() -> frozenset[str]:
    """Return the set of queue states that block a new exploration run."""
    return frozenset(_OUTSTANDING_STATUSES)



_ALLOWED_TRANSITIONS = {

    "discovered": {"classified", "excluded", "failed", "unknown", "queued"},

    "classified": {"queued", "excluded", "failed", "unknown", "in_review"},

    "queued": {
        "processed",
        "requested",
        "pending",
        "connected",
        "failed",
        "unknown",
        "excluded",
        "in_review",
        "ready_for_manual_outreach",
        "manual_action_required",
    },

    "processed": {"requested", "pending", "connected", "failed", "unknown", "resolved", "skipped"},

    "requested": {"pending", "connected", "failed"},

    "pending": {"connected", "failed"},

    "connected": set(),

    "excluded": set(),

    # "failed" is a technical/action failure and remains retryable: the next
    # run may re-discover, re-classify, re-queue and re-attempt the candidate.
    # It is never a terminal state. Duplicate sends are still prevented
    # because requested/pending/connected short-circuit before any action.
    "failed": {
        "discovered",
        "classified",
        "queued",
        "processed",
        "requested",
        "pending",
        "connected",
        "unknown",
        "excluded",
        "in_review",
        "ready_for_manual_outreach",
        "manual_action_required",
    },

    "unknown": set(),

    "in_review": {
        "ready_for_manual_outreach",
        "manual_action_required",
        "resolved",
        "skipped",
        "blocked",
        "error",
        "failed",
    },

    "ready_for_manual_outreach": {
        "manual_action_required",
        "resolved",
        "skipped",
        "blocked",
        "error",
        "failed",
    },

    "manual_action_required": {
        "resolved",
        "skipped",
        "blocked",
        "error",
        "failed",
        "in_review",
    },

    "resolved": set(),

    "skipped": set(),

    # BLOCKED and ERROR are terminal only in the sense that automation may
    # never resolve them: they block the exploration gate until the user
    # records an explicit decision (resolve, or skip with a reason). They may
    # also be sent back for another review pass once the restriction clears.
    "blocked": {"resolved", "skipped", "in_review"},

    "error": {"resolved", "skipped", "in_review", "failed"},

}





class InvalidCandidateTransition(ValueError):

    """Raised when a candidate status transition is not allowed."""





class PeopleCandidateStore:

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:

        self.db_path = Path(db_path)

        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self._lock = threading.Lock()

        self._init()



    def _connect(self) -> sqlite3.Connection:

        return sqlite3.connect(self.db_path, timeout=10)

    @staticmethod
    def _migrate_columns(conn) -> None:

        """Additively add classification-provenance columns if missing."""

        existing = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(linkedin_people_candidates)"
            ).fetchall()
        }

        additions = {
            "classification_method": "TEXT",
            "classifier_version": "TEXT",
            "evidence": "TEXT",
            "evidence_hash": "TEXT",
        }

        for column, column_type in additions.items():

            if column not in existing:

                conn.execute(
                    f"ALTER TABLE linkedin_people_candidates "
                    f"ADD COLUMN {column} {column_type}"
                )

        conn.commit()

    @staticmethod
    def _ensure_schema_migrations(conn) -> None:
        """Versioned, backward-compatible migration bookkeeping.

        Creates a ``people_schema_migrations`` ledger (if missing) and
        records the current ``PEOPLE_SCHEMA_VERSION``. Never alters or
        drops existing candidate rows; the v2 review workflow intentionally
        reuses existing columns (``exclusion_reason`` + ``metadata_json``)
        so no ``ALTER TABLE linkedin_people_candidates`` is required and no
        ``reviewed_at`` column is introduced.
        """
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS people_schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at REAL
            )
            """
        )
        conn.execute(
            "INSERT OR IGNORE INTO people_schema_migrations (version, applied_at)"
            " VALUES (?, ?)",
            (PEOPLE_SCHEMA_VERSION, time.time()),
        )
        conn.commit()

    def migration_status(self) -> dict[str, Any]:
        """Return the ledger of applied people-queue schema versions."""
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT version, applied_at FROM people_schema_migrations"
                " ORDER BY version"
            ).fetchall()
        return {
            "current_version": PEOPLE_SCHEMA_VERSION,
            "applied_versions": [r[0] for r in rows],
        }

    def _init(self) -> None:
        with self._lock, self._connect() as conn:

            conn.execute(

                """

                CREATE TABLE IF NOT EXISTS linkedin_people_candidates (

                    profile_url TEXT PRIMARY KEY,

                    name TEXT,

                    title TEXT,

                    category TEXT,

                    score INTEGER,

                    reason TEXT,

                    confidence REAL,

                    company TEXT,

                    company_url TEXT,

                    source_page TEXT,

                    discovered_at REAL,

                    classified_at REAL,

                    processed_at REAL,

                    status TEXT,

                    connection_state TEXT,

                    last_error TEXT,

                    exclusion_reason TEXT,

                    request_timestamp REAL,

                    metadata_json TEXT,

                    classification_method TEXT,

                    classifier_version TEXT,

                    evidence TEXT,

                    evidence_hash TEXT

                )

                """

            )

            # Additive schema migration: classification provenance columns
            # (method / version / evidence / evidence hash). Existing
            # databases gain the columns without a dump/restore.

            self._migrate_columns(conn)

            # Versioned migration ledger (v2): bookkeeping only, no
            # candidate-table ALTER, no reviewed_at column, no data loss.
            self._ensure_schema_migrations(conn)

            # Exploration run lock: a single-row table used to serialize
            # competing exploration requests at the database level. A lock
            # row carries an expiry so a crashed run cannot block the
            # campaign forever.

            conn.execute(

                """

                CREATE TABLE IF NOT EXISTS people_exploration_lock (

                    id INTEGER PRIMARY KEY CHECK (id = 1),

                    owner TEXT,

                    acquired_at REAL,

                    expires_at REAL

                )

                """

            )

            conn.commit()

            # Normalize keys left by earlier builds so URL variants do not

            # survive as separate identities in the owned candidates table.

            rows = conn.execute(

                "SELECT profile_url FROM linkedin_people_candidates"

            ).fetchall()

            for (old_url,) in rows:

                new_url = canonical_profile_url(old_url)

                if not new_url or new_url == old_url:

                    continue

                exists = conn.execute(

                    "SELECT 1 FROM linkedin_people_candidates WHERE profile_url=?",

                    (new_url,),

                ).fetchone()

                if exists:

                    conn.execute(

                        "DELETE FROM linkedin_people_candidates WHERE profile_url=?",

                        (old_url,),

                    )

                else:

                    conn.execute(

                        "UPDATE linkedin_people_candidates SET profile_url=? WHERE profile_url=?",

                        (new_url, old_url),

                    )

            conn.commit()



    # ---------------- discovery ----------------



    def upsert_discovery(

        self,

        records: list[dict[str, Any]],

        *,

        company: str = "",

        company_url: str = "",

        source_page: str = "",

    ) -> int:

        """Insert/update discovery rows. Returns number of new rows."""

        now = time.time()

        new = 0

        with self._lock, self._connect() as conn:

            for rec in records:

                raw_url = rec.get("profile_url") or rec.get("profileUrl")

                url = canonical_profile_url(raw_url or "")

                if not url:

                    continue

                normalized_rec = {**rec, "profile_url": url}

                row = conn.execute(

                    "SELECT status FROM linkedin_people_candidates WHERE profile_url=?",

                    (url,),

                ).fetchone()

                if row is None:

                    conn.execute(

                        """

                        INSERT INTO linkedin_people_candidates (

                            profile_url, name, title, company, company_url,

                            source_page, discovered_at, status, metadata_json

                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'discovered', ?)

                        """,

                        (

                            url,

                            rec.get("name", ""),

                            rec.get("title", ""),

                            company or rec.get("company_name", ""),

                            company_url,

                            source_page or rec.get("source", ""),

                            now,

                            json.dumps(normalized_rec),

                        ),

                    )

                    new += 1

                else:

                    # Preserve provenance: the same person legitimately
                    # appears under multiple companies' People pages. Merge the
                    # new company into the accumulated discovery metadata
                    # instead of overwriting (and losing) the earlier one.
                    existing_meta = conn.execute(

                        "SELECT metadata_json, company, company_url, source_page "

                        "FROM linkedin_people_candidates WHERE profile_url=?",

                        (url,),

                    ).fetchone() or (None, "", "", "")

                    metadata: dict[str, Any] = {}

                    if existing_meta[0]:

                        try:

                            loaded = json.loads(existing_meta[0])

                            if isinstance(loaded, dict):

                                metadata = loaded

                        except Exception:

                            metadata = {}

                    new_company = company or rec.get("company_name", "")

                    companies = metadata.setdefault("companies", [])

                    if not isinstance(companies, list):

                        companies = []

                        metadata["companies"] = companies

                    for prior_company in (existing_meta[1],):

                        if not prior_company or prior_company in companies:

                            continue

                        companies.append(prior_company)

                    if new_company and new_company not in companies:

                        companies.append(new_company)

                    merged = {**metadata, **normalized_rec, "profile_url": url}

                    if new_company:

                        merged["company_name"] = new_company

                    conn.execute(

                        """

                        UPDATE linkedin_people_candidates

                        SET name=?, title=?, company=?, company_url=?, source_page=?,

                            metadata_json=?

                        WHERE profile_url=?

                        """,

                        (

                            rec.get("name", ""),

                            rec.get("title", ""),

                            new_company,

                            company_url,

                            source_page or rec.get("source", ""),

                            json.dumps(merged),

                            url,

                        ),

                    )

            conn.commit()

        return new



    # ---------------- classification ----------------



    def upsert_classification(

        self,

        profile_url: str,

        *,

        category: str,

        score: int,

        reason: str,

        confidence: float,

        status: str = "classified",

        exclusion_reason: str = "",

        method: str = "RULE",

        evidence: str = "",

        classifier_version: str = "",

        evidence_hash: str = "",

    ) -> None:

        now = time.time()

        profile_url = canonical_profile_url(profile_url)

        with self._lock, self._connect() as conn:

            row = conn.execute(

                "SELECT status FROM linkedin_people_candidates WHERE profile_url=?",

                (profile_url,),

            ).fetchone()

            if row is None:

                raise KeyError(f"candidate not found: {profile_url}")

            current = row[0]

            if status not in CANDIDATE_STATUSES:

                raise ValueError(f"unknown candidate status: {status}")

            requested_status = status

            if current != status and status not in _ALLOWED_TRANSITIONS.get(current, set()):

                # Re-running classification may refresh category evidence,

                # but it cannot move a lifecycle state backwards or revive a

                # terminal state without an explicit reset operation.

                requested_status = current

            conn.execute(

                """

                UPDATE linkedin_people_candidates

                SET category=?, score=?, reason=?, confidence=?,

                    classified_at=?, status=?, exclusion_reason=?,

                    classification_method=?, classifier_version=?,

                    evidence=?, evidence_hash=?

                WHERE profile_url=?

                """,

                (

                    category,

                    score,

                    reason,

                    confidence,

                    now,

                    requested_status,

                    exclusion_reason,

                    method,

                    classifier_version,

                    evidence,

                    evidence_hash,

                    profile_url,

                ),

            )

            conn.commit()



    # ---------------- status ----------------



    def set_status(

        self,

        profile_url: str,

        status: str,

        *,

        connection_state: str = "",

        last_error: str = "",

        request_timestamp: float | None = None,

        exclusion_reason: str = "",

    ) -> None:

        now = time.time()

        profile_url = canonical_profile_url(profile_url)

        if status not in CANDIDATE_STATUSES:

            raise ValueError(f"unknown candidate status: {status}")

        with self._lock, self._connect() as conn:

            row = conn.execute(

                "SELECT status FROM linkedin_people_candidates WHERE profile_url=?",

                (profile_url,),

            ).fetchone()

            if row is None:

                raise KeyError(f"candidate not found: {profile_url}")

            current = row[0]

            if current != status and status not in _ALLOWED_TRANSITIONS.get(current, set()):

                raise InvalidCandidateTransition(

                    f"{current} -> {status} is not allowed for {profile_url}"

                )

            if status == "requested" and (

                connection_state not in {"PENDING", "REQUEST_PENDING"}

                or request_timestamp is None

            ):

                raise InvalidCandidateTransition(

                    "requested requires observed PENDING state and timestamp"

                )

            if status == "pending" and connection_state not in {"PENDING", "REQUEST_PENDING"}:

                raise InvalidCandidateTransition(

                    "pending requires observed PENDING state"

                )

            if status == "connected" and connection_state != "CONNECTED":

                raise InvalidCandidateTransition(

                    "connected requires observed CONNECTED state"

                )

            conn.execute(

                """

                UPDATE linkedin_people_candidates

                SET status=?, connection_state=?, last_error=?,

                    request_timestamp=COALESCE(?, request_timestamp),

                    exclusion_reason=?, processed_at=?

                WHERE profile_url=?

                """,

                (

                    status,

                    connection_state,

                    last_error,

                    request_timestamp,

                    exclusion_reason,

                    now if status in _PROCESSED_STATUSES else None,

                    profile_url,

                ),

            )

            conn.commit()



    def record_observation_error(
        self,
        profile_url: str,
        *,
        last_error: str,
        connection_state: str | None = None,
    ) -> None:
        """Record an observation/navigation error without changing lifecycle status.

        UNKNOWN is terminal for actions, but a fresh verification attempt can still
        fail. That failure is observation metadata, not a lifecycle transition, so
        callers can persist it without reviving or failing the candidate.
        """
        profile_url = canonical_profile_url(profile_url)
        if not last_error.strip():
            raise ValueError("an observation error is required")
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT status FROM linkedin_people_candidates WHERE profile_url=?",
                (profile_url,),
            ).fetchone()
            if row is None:
                raise KeyError(f"candidate not found: {profile_url}")
            if connection_state is None:
                conn.execute(
                    "UPDATE linkedin_people_candidates SET last_error=? "
                    "WHERE profile_url=?",
                    (last_error, profile_url),
                )
            else:
                conn.execute(
                    "UPDATE linkedin_people_candidates SET connection_state=?, "
                    "last_error=? WHERE profile_url=?",
                    (connection_state, last_error, profile_url),
                )
            conn.commit()


    def reopen_for_connection_state_verification(

        self, profile_url: str, *, reason: str

    ) -> None:

        """Clear a contradicted/stale state observation for fresh verification.



        This is an explicit evidence correction, not a normal lifecycle

        transition. Callers must record why the previous state is invalid.

        """

        profile_url = canonical_profile_url(profile_url)

        if not reason.strip():

            raise ValueError("a correction reason is required")

        with self._lock, self._connect() as conn:

            row = conn.execute(

                "SELECT status FROM linkedin_people_candidates WHERE profile_url=?",

                (profile_url,),

            ).fetchone()

            if row is None:

                raise KeyError(f"candidate not found: {profile_url}")

            if row[0] not in {"connected", "processed", "pending"}:

                raise InvalidCandidateTransition(

                    f"cannot reopen {row[0]} state for verification"

                )

            conn.execute(

                "UPDATE linkedin_people_candidates SET status='queued', "

                "connection_state='UNKNOWN', last_error=?, processed_at=NULL, "

                "request_timestamp=NULL WHERE profile_url=?",

                (reason, profile_url),

            )

            conn.commit()



    def get(self, profile_url: str) -> dict[str, Any] | None:

        profile_url = canonical_profile_url(profile_url)

        with self._lock, self._connect() as conn:

            row = conn.execute(

                "SELECT profile_url, name, title, category, score, reason, "

                "confidence, company, company_url, source_page, discovered_at, "

                "classified_at, processed_at, status, connection_state, "

                "last_error, exclusion_reason, request_timestamp, metadata_json, "

                "classification_method, classifier_version, evidence, evidence_hash "

                "FROM linkedin_people_candidates WHERE profile_url=?",

                (profile_url,),

            ).fetchone()

        if not row:

            return None

        keys = (

            "profile_url", "name", "title", "category", "score", "reason",

            "confidence", "company", "company_url", "source_page",

            "discovered_at", "classified_at", "processed_at", "status",

            "connection_state", "last_error", "exclusion_reason",

            "request_timestamp", "metadata_json",

            "classification_method", "classifier_version", "evidence",

            "evidence_hash",

        )

        result = dict(zip(keys, row))

        # Backward-compatible defaults for columns that may be NULL in
        # databases created before this migration or by older code paths.
        if result.get("connection_state") is None:

            result["connection_state"] = ""

        if result.get("classification_method") is None:

            result["classification_method"] = "RULE"

        if result.get("classifier_version") is None:

            result["classifier_version"] = ""

        if result.get("evidence") is None:

            result["evidence"] = ""

        if result.get("evidence_hash") is None:

            result["evidence_hash"] = ""

        return result



    def already_processed(self, profile_url: str) -> bool:

        row = self.get(profile_url)

        return bool(row and row["status"] in _PROCESSED_STATUSES)



    def counts_by_status(self) -> dict[str, int]:

        with self._lock, self._connect() as conn:

            rows = conn.execute(

                "SELECT status, COUNT(*) FROM linkedin_people_candidates GROUP BY status"

            ).fetchall()

        return {r[0]: r[1] for r in rows}

    # ----------------- queue lifecycle -----------------

    def queue_counts_by_state(self) -> dict[str, int]:

        """Return counts of candidates per queue lifecycle state."""

        with self._lock, self._connect() as conn:

            rows = conn.execute(

                "SELECT status, COUNT(*) FROM linkedin_people_candidates GROUP BY status"

            ).fetchall()

        return {r[0]: r[1] for r in rows}

    def has_outstanding_work(self) -> bool:

        """Return True if any candidate is in a non-terminal, actionable state."""

        outstanding = sorted(_OUTSTANDING_STATUSES)
        placeholders = ", ".join("?" * len(outstanding))

        with self._lock, self._connect() as conn:

            rows = conn.execute(

                f"SELECT status, COUNT(*) FROM linkedin_people_candidates "

                f"WHERE status IN ({placeholders})",

                outstanding,

            ).fetchall()

            for _status, count in rows:

                if count > 0:

                    return True

        return False

    def candidates_by_status(self, *states: str) -> list[dict[str, Any]]:

        """Return candidate records matching the given state(s)."""

        if not states:

            states = tuple(sorted(_OUTSTANDING_STATUSES))

        placeholders = ", ".join("?" * len(states))

        with self._lock, self._connect() as conn:

            rows = conn.execute(

                f"SELECT profile_url, name, title, category, score, reason, "
                f"confidence, company, company_url, source_page, discovered_at, "
                f"classified_at, processed_at, status, connection_state, "
                f"last_error, exclusion_reason, request_timestamp, "
                f"metadata_json, classification_method, classifier_version, "
                f"evidence, evidence_hash "
                f"FROM linkedin_people_candidates "
                f"WHERE status IN ({placeholders})",

                states,

            ).fetchall()

        keys = (

            "profile_url", "name", "title", "category", "score", "reason",

            "confidence", "company", "company_url", "source_page",

            "discovered_at", "classified_at", "processed_at", "status",

            "connection_state", "last_error", "exclusion_reason",

            "request_timestamp", "metadata_json",

            "classification_method", "classifier_version", "evidence",

            "evidence_hash",

        )

        return [dict(zip(keys, row)) for row in rows]

    def get_outstanding(self) -> list[dict[str, Any]]:

        """Return all candidates in non-terminal, actionable queue states."""

        return self.candidates_by_status()

    def fetch_queue_batch(
        self,
        states: tuple[str, ...] = ("classified", "queued", "failed"),
        *,
        limit: int = 25,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Return one deterministic, paginated batch for offline processing.

        Ordered by ``discovered_at``/``rowid`` so every resume pass sees the
        same sequence and never skips or duplicates a candidate. Read-only:
        callers advance each row via validated transitions.
        """
        if limit <= 0:
            raise ValueError("batch limit must be > 0")
        if offset < 0:
            raise ValueError("batch offset must be >= 0")
        for state in states:
            if state not in CANDIDATE_STATUSES:
                raise ValueError(f"unknown candidate status: {state}")
        placeholders = ", ".join("?" * len(states))
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT profile_url, name, title, category, score, reason, "
                "confidence, company, company_url, source_page, discovered_at, "
                "classified_at, processed_at, status, connection_state, "
                "last_error, exclusion_reason, request_timestamp, "
                "metadata_json, classification_method, classifier_version, "
                "evidence, evidence_hash "
                "FROM linkedin_people_candidates "
                f"WHERE status IN ({placeholders}) "
                "ORDER BY COALESCE(discovered_at, 0) ASC, rowid ASC "
                "LIMIT ? OFFSET ?",
                (*states, limit, offset),
            ).fetchall()
        keys = (
            "profile_url", "name", "title", "category", "score", "reason",
            "confidence", "company", "company_url", "source_page",
            "discovered_at", "classified_at", "processed_at", "status",
            "connection_state", "last_error", "exclusion_reason",
            "request_timestamp", "metadata_json",
            "classification_method", "classifier_version", "evidence",
            "evidence_hash",
        )
        return [dict(zip(keys, row)) for row in rows]

    def list_for_review(
        self,
        states: tuple[str, ...] = (
            "queued", "classified", "failed", "in_review",
            "ready_for_manual_outreach", "manual_action_required",
            "blocked", "error",
        ),
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Paginated listing for the manual review workflow."""
        return self.fetch_queue_batch(states, limit=limit, offset=offset)

    def _record_manual_decision(
        self, profile_url: str, *, action: str, reason: str
    ) -> None:
        """Persist an explicit manual decision with a required reason.

        Only ``resolved`` and ``skipped`` are manual terminal states and both
        demand a non-empty human-supplied reason. The reason is stored in the
        existing ``exclusion_reason`` column and appended to the candidate's
        ``metadata_json`` decision history. No schema change, no new table
        columns, and every other field (name/title/category/score/evidence)
        is preserved untouched. Invalid lifecycle jumps raise
        ``InvalidCandidateTransition`` so the gate can never be cleared by a
        blind status flip.
        """
        profile_url = canonical_profile_url(profile_url)
        reason = (reason or "").strip()
        if action not in {"resolved", "skipped"}:
            raise ValueError(f"unknown manual decision: {action}")
        if not reason:
            raise ValueError(f"a reason is required to mark a candidate {action}")
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT status, metadata_json, exclusion_reason "
                "FROM linkedin_people_candidates WHERE profile_url=?",
                (profile_url,),
            ).fetchone()
            if row is None:
                raise KeyError(f"candidate not found: {profile_url}")
            current, metadata_raw, _prev_reason = row
            if current != action and action not in _ALLOWED_TRANSITIONS.get(
                current, set()
            ):
                raise InvalidCandidateTransition(
                    f"{current} -> {action} is not allowed for {profile_url}; "
                    "move the candidate to a review state first"
                )
            history: dict[str, Any] = {}
            if metadata_raw:
                try:
                    loaded = json.loads(metadata_raw)
                    if isinstance(loaded, dict):
                        history = loaded
                except Exception:
                    history = {}
            decisions = history.get("manual_decisions")
            if not isinstance(decisions, list):
                decisions = []
            decisions.append(
                {"action": action, "reason": reason, "at": time.time()}
            )
            history["manual_decisions"] = decisions
            history["last_manual_decision"] = decisions[-1]
            now = time.time()
            conn.execute(
                "UPDATE linkedin_people_candidates SET status=?, "
                "exclusion_reason=?, metadata_json=?, processed_at=? "
                "WHERE profile_url=?",
                (action, reason, json.dumps(history), now, profile_url),
            )
            conn.commit()

    def resolve_candidate(self, profile_url: str, *, reason: str) -> None:
        """Mark one candidate resolved with an explicit human reason."""
        self._record_manual_decision(profile_url, action="resolved", reason=reason)

    def skip_candidate(self, profile_url: str, *, reason: str) -> None:
        """Mark one candidate skipped with an explicit human reason."""
        self._record_manual_decision(profile_url, action="skipped", reason=reason)

    def can_start_exploration(self) -> tuple[bool, dict[str, int]]:

        """Check whether a new exploration run may start.

        Returns (may_start, counts_by_state).  may_start is True only when
        there are no outstanding (non-terminal) candidates.

        The returned dict maps queue state -> count for all states
        that have at least one candidate.
        """

        counts = self.queue_counts_by_state()

        outstanding_counts = {

            s: counts.get(s, 0)

            for s in sorted(_OUTSTANDING_STATUSES)

            if counts.get(s, 0) > 0

        }

        may_start = len(outstanding_counts) == 0

        return may_start, outstanding_counts

    # ----------------- exploration run lock -----------------

    #: Default lock lifetime. A crashed run cannot block the campaign forever,
    #: but the expiry is deliberately long enough that a slow-but-live run is
    #: never mistaken for a dead one.
    EXPLORATION_LOCK_TTL_S = 900.0

    def acquire_exploration_lock(
        self,
        owner: str,
        ttl_s: float | None = None,
    ) -> tuple[bool, str]:
        """Try to acquire the single-row exploration lock.

        The write is a single atomic UPSERT guarded by the lock row's expiry,
        so two competing processes/threads can never both succeed. A lock that
        has expired (its owner crashed) may be taken over.

        Returns (acquired, message).
        """
        ttl = self.EXPLORATION_LOCK_TTL_S if ttl_s is None else float(ttl_s)

        if ttl <= 0:

            raise ValueError("exploration lock ttl must be > 0")

        owner = (owner or "").strip() or "unknown-owner"
        now = time.time()
        expires_at = now + ttl

        with self._lock, self._connect() as conn:

            conn.execute(

                """

                INSERT INTO people_exploration_lock

                    (id, owner, acquired_at, expires_at)

                VALUES (1, ?, ?, ?)

                ON CONFLICT(id) DO UPDATE SET

                    owner=excluded.owner,

                    acquired_at=excluded.acquired_at,

                    expires_at=excluded.expires_at

                WHERE people_exploration_lock.expires_at <= ?

                """,

                (owner, now, expires_at, now),

            )

            changed = conn.execute("SELECT changes()").fetchone()[0]
            conn.commit()

            if changed != 1:

                row = conn.execute(

                    "SELECT owner, expires_at FROM people_exploration_lock WHERE id=1"

                ).fetchone()
                holder = row[0] if row else "unknown"

                return False, (

                    f"another exploration run is already active (lock held by {holder!r})"

                )

            return True, "acquired"

    def release_exploration_lock(self, owner: str) -> bool:
        """Release the exploration lock if owned by ``owner``."""
        now = time.time()
        owner = (owner or "").strip() or "unknown-owner"

        with self._lock, self._connect() as conn:

            cursor = conn.execute(

                "DELETE FROM people_exploration_lock WHERE id=1 AND owner=?",

                (owner,),

            )

            conn.commit()

            if cursor.rowcount != 1:

                # The lock is gone or owned by someone else; force-release only
                # expired locks so a live run is never stolen.

                cursor = conn.execute(

                    "DELETE FROM people_exploration_lock WHERE id=1 AND expires_at <= ?",

                    (now,),

                )

                conn.commit()

            return cursor.rowcount == 1

    def exploration_lock_state(self) -> dict[str, Any] | None:
        """Return the live exploration lock, if any (None when unlocked)."""
        now = time.time()

        with self._lock, self._connect() as conn:

            row = conn.execute(

                "SELECT owner, acquired_at, expires_at "

                "FROM people_exploration_lock WHERE id=1"

            ).fetchone()

        if not row:

            return None

        owner, acquired_at, expires_at = row

        if expires_at is None or expires_at <= now:

            return None

        return {

            "owner": owner,

            "acquired_at": acquired_at,

            "expires_at": expires_at,

            "ttl_remaining_s": max(0.0, float(expires_at) - now),

        }

    def validate_transition(self, from_status: str, to_status: str) -> str | None:

        """Validate a status transition.

        Returns None if the transition is allowed, or an error message string
        if the transition is invalid.
        """

        allowed = _ALLOWED_TRANSITIONS.get(from_status, set())

        if to_status in allowed:

            return None

        return f"Invalid transition: {from_status} -> {to_status}"

    def safe_transition(
        self,
        profile_url: str,
        to_status: str,
        *,
        last_error: str = "",
        connection_state: str = "",
        request_timestamp: float | None = None,
    ) -> str | None:

        """Perform a validated status transition.

        Returns None if the transition succeeded, or an error message if
        the transition was rejected.
        """

        profile_url = canonical_profile_url(profile_url)

        with self._lock, self._connect() as conn:

            row = conn.execute(

                "SELECT status FROM linkedin_people_candidates WHERE profile_url=?",

                (profile_url,),

            ).fetchone()

            if row is None:

                return f"candidate not found: {profile_url}"

            current = row[0]

            # Validate the transition from the candidate's *current* state.

            error = self.validate_transition(current, to_status)

            if error:

                return error

            # Perform the update

            now = time.time()

            update_vals: dict[str, Any] = {

                "status": to_status,

                "profile_url": profile_url,

            }

            if last_error:

                update_vals["last_error"] = last_error

            if connection_state:

                update_vals["connection_state"] = connection_state

            if request_timestamp is not None:

                update_vals["request_timestamp"] = request_timestamp

            # Stamp processed_at when the item reaches a terminal state.

            if to_status in _PROCESSED_STATUSES:

                update_vals["processed_at"] = now

            # Build the SET clause dynamically

            set_parts = []

            for key, val in update_vals.items():

                set_parts.append(f"{key}=:{key}")

            set_clause = ", ".join(set_parts)

            try:

                conn.execute(

                    f"UPDATE linkedin_people_candidates SET {set_clause} WHERE profile_url=:profile_url",

                    update_vals,

                )

                conn.commit()

                return None

            except Exception as exc:

                conn.rollback()

                return f"database error: {exc}"

        return None

    def reconciliation_report(self) -> dict[str, Any]:
        """Generate a read-only reconciliation report for the most recent run.

        Reports on database state, deduplication, and discrepancies between
        ranked candidates and persisted records. This is a safe, idempotent
        read-only operation that never replays outreach actions or modifies
        any data.

        Returns a dict with sections:
            - companies_processed
            - profiles_extracted
            - unique_candidates_ranked
            - unique_candidates_persisted
            - queue_entries_created
            - deduplication_info
            - candidates_by_state
            - connection_request_results
            - unknown_outcomes
            - discrepancies
        """
        with self._lock, self._connect() as conn:

            # Total candidates in the database
            total_candidates = conn.execute(
                "SELECT COUNT(*) FROM linkedin_people_candidates"
            ).fetchone()[0]

            # Candidates by status
            status_rows = conn.execute(
                "SELECT status, COUNT(*) FROM linkedin_people_candidates "
                "GROUP BY status"
            ).fetchall()
            candidates_by_state: dict[str, int] = {
                r[0]: r[1] for r in status_rows
            }

            # Unique profile URLs (deduplication check)
            total_profile_urls = conn.execute(
                "SELECT COUNT(DISTINCT profile_url) FROM linkedin_people_candidates"
            ).fetchone()[0]

            # Queue state breakdown (computed inline: queue_counts_by_state
            # acquires the same non-reentrant lock this method already holds)
            queue_state_counts: dict[str, int] = {

                r[0]: r[1] for r in conn.execute(

                    "SELECT status, COUNT(*) FROM linkedin_people_candidates "
                    "GROUP BY status"

                ).fetchall()

            }

            # Connection request results (from connection_state field)
            connection_rows = conn.execute(
                "SELECT connection_state, COUNT(*) "
                "FROM linkedin_people_candidates "
                "WHERE connection_state IS NOT NULL "
                "GROUP BY connection_state"
            ).fetchall()
            connection_by_state: dict[str, int] = {
                r[0]: r[1] for r in connection_rows
            }

            # Classified candidates with their classification method
            method_rows = conn.execute(
                "SELECT classification_method, COUNT(*) "
                "FROM linkedin_people_candidates "
                "WHERE classification_method IS NOT NULL "
                "GROUP BY classification_method"
            ).fetchall()
            classification_by_method: dict[str, int] = {
                r[0]: r[1] for r in method_rows
            }

            # Candidates with evidence
            evidence_rows = conn.execute(
                "SELECT COUNT(*) FROM linkedin_people_candidates "
                "WHERE evidence IS NOT NULL AND evidence != ''"
            ).fetchone()[0]

            # Candidates with evidence_hash
            hash_rows = conn.execute(
                "SELECT COUNT(*) FROM linkedin_people_candidates "
                "WHERE evidence_hash IS NOT NULL AND evidence_hash != ''"
            ).fetchone()[0]

            # Resolved and skipped (terminal)
            resolved_skipped = sum(
                candidates_by_state.get(s, 0)
                for s in ("resolved", "skipped")
            )

            # Outstanding (non-terminal) work
            outstanding_states = sorted(_OUTSTANDING_STATUSES)
            outstanding = sum(
                candidates_by_state.get(s, 0)
                for s in outstanding_states
            )

            # Discrepancy signal: candidates classified into an outreach-
            # eligible category (FOUNDER / ENGINEERING / RECRUITING) that never
            # received a ranking score. Each of these must be investigated as a
            # possible ranked-but-not-persisted outcome.
            eligible_but_unranked = conn.execute(

                """

                SELECT COUNT(*) FROM linkedin_people_candidates
                WHERE category IN ('FOUNDER', 'ENGINEERING', 'RECRUITING')
                  AND (score IS NULL OR score = 0)

                """.strip()

            ).fetchone()[0]

            # Eligible candidates (the population that may be ranked).
            eligible_candidates = conn.execute(

                """

                SELECT COUNT(*) FROM linkedin_people_candidates
                WHERE category IN ('FOUNDER', 'ENGINEERING', 'RECRUITING')

                """.strip()

            ).fetchone()[0]

            # Unknown outcomes (candidates with category UNKNOWN)
            unknown_count = candidates_by_state.get("unknown", 0)

            report = {
                "total_candidates_in_db": total_candidates,
                "unique_profile_urls": total_profile_urls,
                "deduplication_issue": (
                    total_candidates - total_profile_urls
                    if total_candidates != total_profile_urls
                    else 0
                ),
                "candidates_by_state": candidates_by_state,
                "queue_state_counts": queue_state_counts,
                "connection_request_results": connection_by_state,
                "classification_by_method": classification_by_method,
                "candidates_with_evidence": evidence_rows,
                "candidates_with_evidence_hash": hash_rows,
                "resolved_and_skipped": resolved_skipped,
                "outstanding": outstanding,
                "outstanding_detail": {
                    s: candidates_by_state.get(s, 0) for s in outstanding_states
                },
                "unknown_outcomes": unknown_count,
                "eligible_candidates": eligible_candidates,
                "discrepancy_eligible_but_unranked": eligible_but_unranked,
                "report_timestamp": time.time(),
            }

        return report
