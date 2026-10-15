"""Operational commands: python manage.py profile_facts <audit|reconcile|questions|validate|health>."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.profile.fact_questions import QUESTIONS
from apps.profile.importer import apply_candidates, load_candidates, reconcile_candidates
from apps.profile.models import ApplicantFact, FactConflict, ProfileQuestionStatus
from apps.profile.services import DEFAULT_APPLICANT, get_fact


def _db_label() -> str:
    return str(settings.DATABASES["default"]["NAME"])


def _input_paths(explicit: dict[str, str | None]) -> tuple[Path, Path, Path]:
    root = Path(settings.BASE_DIR)
    pp = Path(explicit["profile"]) if explicit.get("profile") else root / "config" / "profile.json"
    fp = Path(explicit["facts"]) if explicit.get("facts") else root / "config" / "facts.json"
    kp = Path(explicit["knowledge"]) if explicit.get("knowledge") else root / "config" / "knowledge.json"
    return pp, fp, kp


class Command(BaseCommand):
    help = "Canonical applicant-fact operations (database-first)."

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        sub = parser.add_subparsers(dest="op", required=True)
        sub.add_parser("audit")
        r = sub.add_parser("reconcile")
        r.add_argument("--dry-run", action="store_true")
        r.add_argument("--apply", action="store_true")
        r.add_argument("--profile", default=None)
        r.add_argument("--facts", default=None)
        r.add_argument("--knowledge", default=None)
        sub.add_parser("questions")
        sub.add_parser("validate")
        sub.add_parser("health")

    def handle(self, *args, **opts) -> None:
        op = opts["op"]
        self.stdout.write(f"active database: {_db_label()}")
        if op == "audit":
            self._audit()
        elif op == "reconcile":
            paths = _input_paths(opts)
            if opts["apply"]:
                cands = load_candidates(*paths)
                out = apply_candidates(cands)
                self.stdout.write(json.dumps({"database": _db_label(), **out}, indent=2))
            else:
                cands = load_candidates(*paths)
                rep = reconcile_candidates(cands)
                summary = {k: (len(v) if isinstance(v, list) else v) for k, v in rep.items()}
                self.stdout.write(json.dumps({"database": _db_label(), "inputs": [str(p) for p in paths], "summary": summary}, indent=2))
        elif op == "questions":
            self._questions()
        elif op == "validate":
            self._validate()
        elif op == "health":
            self._health()

    def _audit(self) -> None:
        total = ApplicantFact.objects.count()
        by_status = list(ApplicantFact.objects.values("status").order_by("status"))
        self.stdout.write(json.dumps({
            "database": _db_label(),
            "applicant_facts": total,
            "conflicts_pending": FactConflict.objects.filter(status="pending").count(),
            "question_status": {r["status"]: r["c"] for r in
                                ProfileQuestionStatus.objects.values("status").order_by("status")
                                .annotate(c=__import__("django").db.models.Count("id"))},
            "catalog_questions": len(QUESTIONS),
        }, indent=2, default=str))

    def _questions(self) -> None:
        outstanding = []
        for q in QUESTIONS:
            fact = get_fact(DEFAULT_APPLICANT, q["fact_key"])
            st = ProfileQuestionStatus.objects.filter(
                applicant_id=DEFAULT_APPLICANT, question_id=q["id"]).first()
            state = st.status if st else "pending"
            if fact is not None and fact.status == "active" and fact.verification_status == "verified" and state in ("pending", "answered", "resolved_by_existing_fact"):
                continue
            outstanding.append({"id": q["id"], "fact_key": q["fact_key"], "question": q["question"],
                                "status": state, "required": q["required"]})
        self.stdout.write(json.dumps({"database": _db_label(), "outstanding": outstanding, "count": len(outstanding)}, indent=2))

    def _validate(self) -> None:
        from apps.profile.validation import validate_value, FactValidationError

        bad: list[dict] = []
        for f in ApplicantFact.objects.all():
            try:
                validate_value(f.python_value(), f.value_type)
            except FactValidationError as exc:
                bad.append({"key": f.canonical_key, "error": str(exc)})
            if f.value_type in {"string", "text", "url", "email"} and f.verification_status == "verified" and (f.value_text or "").strip() == "":
                bad.append({"key": f.canonical_key, "error": "verified empty string"})
        self.stdout.write(json.dumps({"database": _db_label(), "facts": ApplicantFact.objects.count(), "invalid": bad}, indent=2))

    def _health(self) -> None:
        from django.db import connection

        with connection.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM profile_applicantfact")
            facts = cur.fetchone()[0]
        self.stdout.write(json.dumps({
            "database": _db_label(),
            "canonical_facts": facts,
            "conflicts_pending": FactConflict.objects.filter(status="pending").count(),
            "verified": ApplicantFact.objects.filter(verification_status="verified", status="active").count(),
            "unverified": ApplicantFact.objects.filter(verification_status="unverified", status="active").count(),
        }, indent=2))
