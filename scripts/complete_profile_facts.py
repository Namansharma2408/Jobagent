#!/usr/bin/env python
"""Interactive questionnaire: answers outstanding profile facts into the canonical DB.

Uses the configured Django database (no guessed SQLite paths).
Safe to rerun: answered+verified facts disappear from the queue.

Usage:
    python scripts/complete_profile_facts.py --interactive
    python scripts/complete_profile_facts.py --list
    python scripts/complete_profile_facts.py --apply-json answers.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "jobagent_django.settings")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.db import transaction  # noqa: E402

from apps.profile.fact_questions import QUESTIONS  # noqa: E402
from apps.profile.models import ApplicantFact, ProfileQuestionStatus  # noqa: E402
from apps.profile.services import DEFAULT_APPLICANT, get_fact, invalidate_dependent_cache, set_fact  # noqa: E402
from apps.profile.validation import FactValidationError, validate_value  # noqa: E402


def outstanding(applicant_id: str = DEFAULT_APPLICANT) -> list[dict]:
    items = []
    for q in QUESTIONS:
        fact = get_fact(applicant_id, q["fact_key"])
        st = ProfileQuestionStatus.objects.filter(
            applicant_id=applicant_id, question_id=q["id"]).first()
        state = st.status if st else "pending"
        if state == "conflict_requires_review":
            items.append((q, fact, state))
            continue
        if fact is not None and fact.status == "active" and fact.verification_status == "verified":
            if state not in ("invalidated", "expired", "pending"):
                continue
            if state == "pending":
                # Verified consistent facts do not reappear.
                ProfileQuestionStatus.objects.update_or_create(
                    applicant_id=applicant_id, question_id=q["id"],
                    defaults={"fact_key": q["fact_key"], "status": "resolved_by_existing_fact"})
                continue
        items.append((q, fact, state))
    return items


def parse_answer(raw: str, value_type: str, question: dict):
    text = raw.strip()
    if text == "":
        if question.get("validation", {}).get("allow_explicit_empty") and value_type in {"string", "url", "text"}:
            return "__EXPLICIT_EMPTY__"
        return None  # skip
    low = text.lower()
    if value_type == "boolean":
        if low in {"yes", "y", "true", "1", "agree"}:
            return True
        if low in {"no", "n", "false", "0", "disagree"}:
            return False
        raise FactValidationError("answer must be yes/no (boolean); no string coercion beyond this")
    if value_type == "integer":
        try:
            return int(text)
        except ValueError:
            raise FactValidationError("answer must be an integer")
    if value_type == "float":
        try:
            return float(text)
        except ValueError:
            raise FactValidationError("answer must be numeric")
    if value_type == "dict":
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            raise FactValidationError(f"answer must be JSON object: {exc}")
        if not isinstance(parsed, dict):
            raise FactValidationError("answer must be a JSON object")
        return parsed
    if value_type == "list":
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            parsed = [p.strip() for p in text.split(",") if p.strip()]
        if not isinstance(parsed, list):
            raise FactValidationError("answer must be a JSON list")
        return parsed
    options = question.get("options") or []
    if options and text not in options:
        print(f"  note: expected one of {options}; storing free text anyway (explicit).")
    return text


def run_interactive() -> None:
    print(f"active database: {settings.DATABASES['default']['NAME']}")
    items = outstanding()
    if not items:
        print("Nothing outstanding. All catalog facts verified.")
        return
    print(f"{len(items)} outstanding question(s). Enter=skip (leaves unresolved). 'quit' exits.\n")
    staged: list[tuple[dict, object]] = []
    for q, fact, state in items:
        print(f"[{q['id']}] {q['question']}")
        print(f"  fact_key: {q['fact_key']} | type: {q['value_type']} | required: {q['required']}")
        print(f"  why: {q['description']}")
        current = fact.python_value() if fact else None
        print(f"  current: {json.dumps(current)[:200] if current is not None else '(none)'} "
              f"[verified={fact.verification_status if fact else '-'}] [status={state}]")
        if q.get("options"):
            print(f"  allowed: {q['options']}")
        raw = input("  answer: ").strip()
        if raw.lower() in {"quit", "exit"}:
            break
        if raw == "":
            print("  skipped (left unresolved).\n")
            ProfileQuestionStatus.objects.update_or_create(
                applicant_id=DEFAULT_APPLICANT, question_id=q["id"],
                defaults={"fact_key": q["fact_key"], "status": "skipped"})
            continue
        try:
            parsed = parse_answer(raw, q["value_type"], q)
        except FactValidationError as exc:
            print(f"  rejected: {exc}\n")
            st, _ = ProfileQuestionStatus.objects.update_or_create(
                applicant_id=DEFAULT_APPLICANT, question_id=q["id"],
                defaults={"fact_key": q["fact_key"], "status": "pending"})
            st.attempts += 1
            st.last_error = str(exc)
            st.save()
            continue
        if parsed == "__EXPLICIT_EMPTY__":
            print("  noted: explicitly no value (not stored as verified answer).\n")
            ProfileQuestionStatus.objects.update_or_create(
                applicant_id=DEFAULT_APPLICANT, question_id=q["id"],
                defaults={"fact_key": q["fact_key"], "status": "answered"})
            continue
        try:
            validate_value(parsed, q["value_type"])
        except FactValidationError as exc:
            print(f"  rejected: {exc}\n")
            continue
        staged.append((q, parsed))
        print(f"  staged: {json.dumps(parsed)[:200]}\n")
    if not staged:
        print("No answers staged. Nothing to save.")
        return
    print(f"{len(staged)} answer(s) staged. Review:")
    for q, v in staged:
        print(f"  {q['fact_key']} = {json.dumps(v)[:200]}")
    confirm = input("Save to canonical database? [yes/no]: ").strip().lower()
    if confirm != "yes":
        print("Discarded. Nothing written.")
        return
    with transaction.atomic():
        for q, v in staged:
            set_fact(applicant_id=DEFAULT_APPLICANT, key=q["fact_key"], value=v,
                     value_type=q["value_type"], provenance="questionnaire",
                     confidence=1.0, changed_by="operator",
                     reason=f"questionnaire:{q['id']}", allow_overwrite_verified=True)
            invalidate_dependent_cache(q["fact_key"])
            ProfileQuestionStatus.objects.update_or_create(
                applicant_id=DEFAULT_APPLICANT, question_id=q["id"],
                defaults={"fact_key": q["fact_key"], "status": "answered"})
    # Verify persisted values.
    ok = True
    for q, v in staged:
        fact = get_fact(DEFAULT_APPLICANT, q["fact_key"])
        if fact is None or json.dumps(fact.python_value(), sort_keys=True, default=str) != json.dumps(v, sort_keys=True, default=str):
            print(f"  VERIFY FAILED: {q['fact_key']}")
            ok = False
    print("Saved and verified." if ok else "Saved with verification warnings.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--apply-json", default=None)
    args = ap.parse_args()
    if args.list:
        print(f"active database: {settings.DATABASES['default']['NAME']}")
        for q, fact, state in outstanding():
            print(f"- {q['id']} [{q['fact_key']}] status={state} current={json.dumps(fact.python_value() if fact else None)[:120]}")
            print(f"  Q: {q['question']}")
        return
    if args.apply_json:
        payload = json.loads(Path(args.apply_json).read_text(encoding="utf-8"))
        by_id = {q["id"]: q for q in QUESTIONS}
        with transaction.atomic():
            for qid, val in payload.items():
                q = by_id[qid]
                validate_value(val, q["value_type"])
                set_fact(applicant_id=DEFAULT_APPLICANT, key=q["fact_key"], value=val,
                         value_type=q["value_type"], provenance="questionnaire",
                         changed_by="operator", reason=f"questionnaire:{qid}",
                         allow_overwrite_verified=True)
        print(f"applied {len(payload)} answer(s) to {settings.DATABASES['default']['NAME']}")
        return
    run_interactive()


if __name__ == "__main__":
    main()
