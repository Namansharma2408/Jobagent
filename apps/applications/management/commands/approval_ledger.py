"""Audit and remediate the per-job approval ledger.

The ledger (``data/review_approvals.jsonl``) is a **safety artifact**:
an approval in it authorises exactly one real submission. Everything in
this command is therefore explicit:

``audit`` (default, read-only)
    Report every record, which job ids are currently approved, and which
    approvals look like test artifacts. Never writes.

``revoke``
    Append a **revocation** record for one job id. The ledger is
    append-only: the original approval line stays in the file, and the
    latest record for a job id wins, so the authorization effect is
    cancelled while the audit trail is preserved.

``prune``
    Rewrite the ledger without the records that match a filter. This is
    the only destructive action and it requires ``--apply``; it writes a
    timestamped backup next to the ledger first.

Examples::

    python manage.py approval_ledger audit
    python manage.py approval_ledger audit --suspicious
    python manage.py approval_ledger revoke --job-id 1 --approver operator \\
        --reason "stale test approval"
    python manage.py approval_ledger prune --approver test --apply
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.applications.readiness import (
    APPROVAL_LEDGER,
    is_approved,
    read_records,
    resolve_ledger,
    revoke,
)

#: Approver names that only test code writes.
TEST_APPROVER_NAMES = {"test", "pytest", "ci", "unittest"}


class Command(BaseCommand):
    help = "Audit, revoke or prune per-job submission approvals."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "action",
            choices=["audit", "revoke", "prune"],
            help="audit (read-only) | revoke (append) | prune (rewrite)",
        )
        parser.add_argument(
            "--ledger",
            default=None,
            help="ledger path (default: the operator's ledger)",
        )
        parser.add_argument(
            "--job-id",
            type=int,
            default=None,
            help="the exact job id for revoke",
        )
        parser.add_argument(
            "--approver",
            default="operator",
            help="approver name for revoke (default: operator)",
        )
        parser.add_argument(
            "--reason",
            default="",
            help="reason recorded with a revocation",
        )
        parser.add_argument(
            "--suspicious",
            action="store_true",
            help="audit: only show records that look like test artifacts",
        )
        parser.add_argument(
            "--approver-filter",
            default=None,
            help="prune: only remove records with this approver",
        )
        parser.add_argument(
            "--apply",
            action="store_true",
            help="prune: actually rewrite the ledger (otherwise dry-run)",
        )

    def handle(self, *args, **options) -> None:
        action = options["action"]
        ledger = resolve_ledger(options.get("ledger"))
        if action == "audit":
            self._audit(ledger, suspicious=bool(options.get("suspicious")))
            return
        if action == "revoke":
            self._revoke(ledger, options)
            return
        self._prune(ledger, options)

    # -- audit ---------------------------------------------------------

    def _audit(self, ledger: Path, *, suspicious: bool) -> None:
        records = read_records(ledger)
        self.stdout.write(f"ledger: {ledger}")
        self.stdout.write(f"records: {len(records)}")
        if not records:
            return

        by_job: dict[int, list[dict]] = {}
        for record in records:
            try:
                job_id = int(record.get("job_id", -1))
            except (TypeError, ValueError):
                continue
            by_job.setdefault(job_id, []).append(record)

        approved = [job_id for job_id in by_job if is_approved(job_id, ledger)]
        self.stdout.write(
            f"job ids: {len(by_job)} | currently approved: {len(approved)} "
            f"({', '.join(str(i) for i in sorted(approved)) or 'none'})"
        )

        flagged = []
        for job_id, group in by_job.items():
            approvers = {str(r.get("approver", "")) for r in group}
            test_like = approvers & TEST_APPROVER_NAMES
            stale = any(
                float(r.get("at", 0)) < time.time() - 30 * 24 * 3600
                for r in group
            )
            if test_like or stale:
                flagged.append((job_id, len(group), sorted(approvers), stale))
        if flagged:
            self.stdout.write(
                f"flagged job ids: {len(flagged)} "
                "(test approver and/or older than 30 days)"
            )
            for job_id, count, approvers, stale in sorted(flagged):
                self.stdout.write(
                    f"  job_id={job_id} records={count} "
                    f"approvers={','.join(approvers)} stale={stale}"
                )

        if not suspicious:
            self.stdout.write("")
            for record in records[-20:]:
                self.stdout.write("  " + json.dumps(record, sort_keys=True))
            if len(records) > 20:
                self.stdout.write(f"  ... {len(records) - 20} older record(s)")

    # -- revoke --------------------------------------------------------

    def _revoke(self, ledger: Path, options) -> None:
        job_id = options.get("job_id")
        if job_id is None:
            raise CommandError("revoke requires --job-id")
        before = is_approved(job_id, ledger)
        record = revoke(
            job_id,
            options.get("approver") or "operator",
            reason=options.get("reason") or "",
            ledger=ledger,
        )
        after = is_approved(job_id, ledger)
        self.stdout.write(
            f"revoked job_id={job_id}: approved {before} -> {after}"
        )
        self.stdout.write("  " + json.dumps(record, sort_keys=True))

    # -- prune ---------------------------------------------------------

    def _prune(self, ledger: Path, options) -> None:
        approver_filter = options.get("approver_filter")
        records = read_records(ledger)
        if approver_filter:
            kept = [
                r for r in records
                if str(r.get("approver", "")) != approver_filter
            ]
        else:
            kept = list(records)
        removed = len(records) - len(kept)

        if not options.get("apply"):
            self.stdout.write(
                f"dry-run: would remove {removed} of {len(records)} record(s) "
                f"from {ledger} (approver filter: {approver_filter or 'none'})"
            )
            self.stdout.write("re-run with --apply to rewrite the ledger")
            return

        if removed == 0:
            self.stdout.write("nothing to prune")
            return

        backup = ledger.with_name(
            f"{ledger.name}.backup.{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}"
        )
        shutil.copy2(ledger, backup)
        with open(ledger, "w", encoding="utf-8") as fh:
            for record in kept:
                fh.write(json.dumps(record) + "\n")
        self.stdout.write(
            f"pruned {removed} record(s); backup: {backup}"
        )


# Kept for callers that import the constant from here.
DEFAULT_LEDGER = APPROVAL_LEDGER
