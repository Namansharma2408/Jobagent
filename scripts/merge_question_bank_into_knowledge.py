#!/usr/bin/env python3

"""
Merge the generated career question bank into knowledge.json.

Input:
    data/question_bank/questions.json

Existing knowledge:
    config/knowledge.json

Output:
    config/knowledge.json

Backup:
    config/knowledge.backup.<timestamp>.json

The script NEVER overwrites an existing non-empty answer.

Existing knowledge takes priority over the generated question bank.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_QUESTION_BANK = Path(
    "data/question_bank/questions.json"
)

DEFAULT_KNOWLEDGE = Path(
    "config/knowledge.json"
)


# ============================================================
# Utilities
# ============================================================

def normalize(text: Any) -> str:
    if text is None:
        return ""

    text = str(text).lower().strip()

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    text = text.replace(
        "’",
        "'",
    )

    text = text.replace(
        "–",
        "-",
    )

    text = text.replace(
        "—",
        "-",
    )

    return text.strip(" ?.!:")


def is_empty_answer(value: Any) -> bool:
    if value is None:
        return True

    if isinstance(value, str):
        return not value.strip()

    if isinstance(value, (list, dict)):
        return len(value) == 0

    return False


def load_json(path: Path) -> Any:
    with path.open(
        "r",
        encoding="utf-8",
    ) as f:
        return json.load(f)


def write_json(
    path: Path,
    data: Any,
) -> None:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    with temporary.open(
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(
            data,
            f,
            indent=2,
            ensure_ascii=False,
        )

        f.write("\n")

    temporary.replace(path)


# ============================================================
# Knowledge structure helpers
# ============================================================

def get_answers_container(
    knowledge: dict[str, Any],
) -> dict[str, Any]:

    """
    Your knowledge.json normally has:

        {
            "version": "...",
            "answers": {...},
            ...
        }

    Return the answers dictionary, creating it if necessary.
    """

    answers = knowledge.get(
        "answers"
    )

    if not isinstance(
        answers,
        dict,
    ):

        answers = {}

        knowledge[
            "answers"
        ] = answers

    return answers


def extract_entry_answer(
    entry: Any,
) -> Any:

    if isinstance(
        entry,
        dict,
    ):
        return entry.get(
            "answer"
        )

    return entry


def find_existing_question(
    question: dict[str, Any],
    answers: dict[str, Any],
) -> tuple[
    str | None,
    dict[str, Any] | None,
]:

    """
    Try to determine whether this canonical question already
    exists in knowledge.json.

    Matching priority:

        1. semantic_key
        2. canonical key
        3. exact canonical question text
        4. normalized question text
        5. variants
    """

    question_id = str(
        question.get(
            "question_id",
            "",
        )
    )

    canonical = normalize(
        question.get(
            "canonical_question",
            "",
        )
    )

    technology = normalize(
        question.get(
            "technology",
            "",
        )
    )

    # --------------------------------------------------------
    # Direct ID matches
    # --------------------------------------------------------

    candidates = []

    if question_id:
        candidates.extend(
            [
                question_id,
                question_id.replace(
                    "q_",
                    "",
                    1,
                ),
            ]
        )

    # --------------------------------------------------------
    # Existing entries
    # --------------------------------------------------------

    for key, entry in answers.items():

        if not isinstance(
            entry,
            dict,
        ):
            continue

        semantic_key = normalize(
            entry.get(
                "semantic_key",
                "",
            )
        )

        entry_canonical = normalize(
            entry.get(
                "canonical",
                "",
            )
        )

        entry_question = normalize(
            entry.get(
                "question",
                "",
            )
        )

        if semantic_key in candidates:
            return key, entry

        if normalize(key) in candidates:
            return key, entry

        if (
            canonical
            and canonical == entry_canonical
        ):
            return key, entry

        if (
            canonical
            and canonical == entry_question
        ):
            return key, entry

    # --------------------------------------------------------
    # Match by important keywords
    # --------------------------------------------------------

    question_keywords = {
        normalize(keyword)
        for keyword in question.get(
            "keywords",
            [],
        )
        if normalize(keyword)
    }

    if question_keywords:

        best_key = None
        best_entry = None
        best_score = 0

        for key, entry in answers.items():

            if not isinstance(
                entry,
                dict,
            ):
                continue

            entry_text = " ".join(
                [
                    str(
                        entry.get(
                            "canonical",
                            "",
                        )
                    ),
                    str(
                        entry.get(
                            "question",
                            "",
                        )
                    ),
                    str(
                        entry.get(
                            "semantic_key",
                            "",
                        )
                    ),
                ]
            )

            entry_words = set(
                re.findall(
                    r"[a-z0-9+#.-]+",
                    normalize(entry_text),
                )
            )

            overlap = len(
                question_keywords
                & entry_words
            )

            # Don't allow weak keyword matches.
            if overlap < 3:
                continue

            score = overlap

            # Technology must agree when available.
            if technology:

                entry_technology = normalize(
                    entry.get(
                        "technology",
                        "",
                    )
                )

                if (
                    entry_technology
                    and entry_technology
                    != technology
                ):
                    continue

                if (
                    technology
                    in normalize(entry_text)
                ):
                    score += 3

            if score > best_score:
                best_score = score
                best_key = key
                best_entry = entry

        if best_key is not None:
            return (
                best_key,
                best_entry,
            )

    return None, None


# ============================================================
# Canonical key generation
# ============================================================

def generate_key(
    question: dict[str, Any],
    answers: dict[str, Any],
) -> str:

    """
    Prefer meaningful semantic keys.

    Example:

        What is your salary expectation?
        ->
        salary_expectation

    If the generated question already has a useful
    question_id, we keep that only as a fallback.
    """

    category = normalize(
        question.get(
            "category",
            "other",
        )
    )

    technology = normalize(
        question.get(
            "technology",
            "",
        )
    )

    canonical = normalize(
        question.get(
            "canonical_question",
            "",
        )
    )

    # --------------------------------------------------------
    # Explicit mappings
    # --------------------------------------------------------

    patterns = [
        (
            (
                "salary",
                "compensation",
                "ctc",
                "pay expectation",
            ),
            "salary_expectation",
        ),
        (
            (
                "notice period",
                "notice duration",
                "time remaining",
            ),
            "notice_period",
        ),
        (
            (
                "right to work",
                "authorized to work",
                "authorised to work",
                "legally entitled",
            ),
            "work_authorization_status",
        ),
        (
            (
                "sponsorship",
                "visa sponsorship",
                "require sponsorship",
            ),
            "sponsorship_required",
        ),
        (
            (
                "relocation",
                "relocate",
                "willing to move",
            ),
            "willing_to_relocate",
        ),
        (
            (
                "when can you start",
                "when could you start",
                "available to start",
                "start date",
            ),
            "availability",
        ),
        (
            (
                "previously worked",
                "worked for",
                "worked at",
                "former employee",
            ),
            "previously_employed_here",
        ),
        (
            (
                "previously applied",
                "applied before",
                "applied to",
            ),
            "previously_applied",
        ),
        (
            (
                "security clearance",
            ),
            "security_clearance",
        ),
        (
            (
                "background check",
                "background verification",
            ),
            "background_check",
        ),
        (
            (
                "reference",
                "referee",
            ),
            "references_available",
        ),
        (
            (
                "how did you hear",
                "how did you learn",
            ),
            "how_did_you_hear_about_us",
        ),
        (
            (
                "why this company",
                "why our company",
                "why do you want to work here",
            ),
            "why_company",
        ),
        (
            (
                "why this role",
                "why this position",
                "why are you interested in this role",
            ),
            "why_interested_in_role",
        ),
        (
            (
                "good fit",
                "strong fit",
                "why are you a good fit",
            ),
            "why_good_fit",
        ),
        (
            (
                "tell me about yourself",
            ),
            "tell_me_about_yourself",
        ),
        (
            (
                "strength",
                "strengths",
            ),
            "strengths",
        ),
        (
            (
                "weakness",
                "weaknesses",
            ),
            "weaknesses",
        ),
    ]

    for phrases, key in patterns:

        if any(
            phrase in canonical
            for phrase in phrases
        ):
            if key not in answers:
                return key

    # --------------------------------------------------------
    # Technology experience
    # --------------------------------------------------------

    if technology:

        tech_key = (
            technology
            .replace(
                ".",
                "",
            )
            .replace(
                "++",
                "pp",
            )
            .replace(
                "#",
                "sharp",
            )
            .replace(
                " ",
                "_",
            )
        )

        if (
            "experience"
            in canonical
        ):
            candidate = (
                f"{tech_key}_experience"
            )

            if candidate not in answers:
                return candidate

    # --------------------------------------------------------
    # Generic category key
    # --------------------------------------------------------

    base = re.sub(
        r"[^a-z0-9]+",
        "_",
        canonical,
    ).strip("_")

    if not base:
        base = "question"

    base = "_".join(
        base.split("_")[:8]
    )

    candidate = base

    counter = 2

    while candidate in answers:

        candidate = (
            f"{base}_{counter}"
        )

        counter += 1

    return candidate


# ============================================================
# New knowledge entry
# ============================================================

def create_entry(
    question: dict[str, Any],
    key: str,
) -> dict[str, Any]:

    frequency = question.get(
        "stats",
        {},
    ).get(
        "frequency",
        1,
    )

    required_count = question.get(
        "stats",
        {},
    ).get(
        "required_count",
        0,
    )

    optional_count = question.get(
        "stats",
        {},
    ).get(
        "optional_count",
        0,
    )

    return {
        "canonical": key,

        "question": question.get(
            "canonical_question",
            "",
        ),

        "answer": "",

        "source": "career_question_bank",

        "confidence": 0.0,

        "semantic_key": key,

        "answer_status": "unanswered",

        "category": question.get(
            "category",
            "other",
        ),

        "technology": question.get(
            "technology"
        ),

        "keywords": question.get(
            "keywords",
            [],
        ),

        "aliases": question.get(
            "variants",
            [],
        ),

        "question_metadata": {
            "frequency": frequency,
            "required_count": required_count,
            "optional_count": optional_count,
            "company_count": question.get(
                "stats",
                {},
            ).get(
                "company_count",
                0,
            ),
        },

        "question_id": question.get(
            "question_id"
        ),

        "examples": question.get(
            "examples",
            [],
        ),
    }


# ============================================================
# Main merge
# ============================================================

def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Merge the career question bank "
            "into knowledge.json."
        )
    )

    parser.add_argument(
        "--question-bank",
        type=Path,
        default=DEFAULT_QUESTION_BANK,
    )

    parser.add_argument(
        "--knowledge",
        type=Path,
        default=DEFAULT_KNOWLEDGE,
    )

    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Do not create a backup.",
    )

    args = parser.parse_args()

    print("=" * 72)
    print(
        "MERGE CAREER QUESTIONS INTO KNOWLEDGE"
    )
    print("=" * 72)

    print(
        f"Question bank: {args.question_bank}"
    )

    print(
        f"Knowledge:     {args.knowledge}"
    )

    print("=" * 72)

    # --------------------------------------------------------
    # Validate
    # --------------------------------------------------------

    if not args.question_bank.exists():

        print(
            f"[error] Question bank not found: "
            f"{args.question_bank}"
        )

        return 1

    if not args.knowledge.exists():

        print(
            f"[error] Knowledge file not found: "
            f"{args.knowledge}"
        )

        return 1

    # --------------------------------------------------------
    # Load
    # --------------------------------------------------------

    question_bank = load_json(
        args.question_bank
    )

    knowledge = load_json(
        args.knowledge
    )

    if not isinstance(
        question_bank,
        dict,
    ):

        print(
            "[error] Invalid question bank."
        )

        return 1

    if not isinstance(
        knowledge,
        dict,
    ):

        print(
            "[error] Invalid knowledge.json."
        )

        return 1

    questions = question_bank.get(
        "questions",
        [],
    )

    if not isinstance(
        questions,
        list,
    ):

        print(
            "[error] question bank does not "
            "contain a questions list."
        )

        return 1

    answers = get_answers_container(
        knowledge
    )

    print(
        f"[load] Existing knowledge entries: "
        f"{len(answers)}"
    )

    print(
        f"[load] Question bank entries: "
        f"{len(questions)}"
    )

    # --------------------------------------------------------
    # Backup
    # --------------------------------------------------------

    if not args.no_backup:

        timestamp = datetime.now(
            timezone.utc
        ).strftime(
            "%Y%m%d_%H%M%S"
        )

        backup = (
            args.knowledge.parent
            / (
                f"{args.knowledge.stem}"
                f".backup.{timestamp}"
                f"{args.knowledge.suffix}"
            )
        )

        shutil.copy2(
            args.knowledge,
            backup,
        )

        print(
            f"[backup] {backup}"
        )

    # --------------------------------------------------------
    # Merge
    # --------------------------------------------------------

    added = 0
    already_present = 0
    preserved_answers = 0
    metadata_updated = 0

    added_keys: list[str] = []

    for index, question in enumerate(
        questions,
        start=1,
    ):

        if not isinstance(
            question,
            dict,
        ):
            continue

        if index % 25 == 0:
            print(
                f"[merge] {index}/"
                f"{len(questions)}"
            )

        existing_key, existing_entry = (
            find_existing_question(
                question,
                answers,
            )
        )

        # ----------------------------------------------------
        # Existing question
        # ----------------------------------------------------

        if existing_key is not None:

            already_present += 1

            if isinstance(
                existing_entry,
                dict,
            ):

                # Preserve existing answer.
                existing_answer = (
                    existing_entry.get(
                        "answer"
                    )
                )

                if not is_empty_answer(
                    existing_answer
                ):
                    preserved_answers += 1

                # Add useful metadata without
                # destroying existing structure.
                if (
                    "category"
                    not in existing_entry
                ):
                    existing_entry[
                        "category"
                    ] = question.get(
                        "category",
                        "other",
                    )

                    metadata_updated += 1

                if (
                    "aliases"
                    not in existing_entry
                ):
                    existing_entry[
                        "aliases"
                    ] = question.get(
                        "variants",
                        [],
                    )

                if (
                    "keywords"
                    not in existing_entry
                ):
                    existing_entry[
                        "keywords"
                    ] = question.get(
                        "keywords",
                        [],
                    )

                metadata = (
                    existing_entry.setdefault(
                        "question_metadata",
                        {},
                    )
                )

                bank_stats = question.get(
                    "stats",
                    {},
                )

                metadata.setdefault(
                    "frequency",
                    bank_stats.get(
                        "frequency",
                        1,
                    ),
                )

                metadata.setdefault(
                    "required_count",
                    bank_stats.get(
                        "required_count",
                        0,
                    ),
                )

                metadata.setdefault(
                    "optional_count",
                    bank_stats.get(
                        "optional_count",
                        0,
                    ),
                )

            continue

        # ----------------------------------------------------
        # New question
        # ----------------------------------------------------

        key = generate_key(
            question,
            answers,
        )

        entry = create_entry(
            question,
            key,
        )

        answers[key] = entry

        added += 1
        added_keys.append(key)

    # --------------------------------------------------------
    # Knowledge metadata
    # --------------------------------------------------------

    knowledge[
        "updated_at"
    ] = datetime.now(
        timezone.utc
    ).isoformat()

    knowledge.setdefault(
        "version",
        "3.0",
    )

    # --------------------------------------------------------
    # Ensure unknown_questions exists
    # --------------------------------------------------------

    if not isinstance(
        knowledge.get(
            "unknown_questions"
        ),
        list,
    ):

        knowledge[
            "unknown_questions"
        ] = []

    # --------------------------------------------------------
    # Write
    # --------------------------------------------------------

    write_json(
        args.knowledge,
        knowledge,
    )

    # --------------------------------------------------------
    # Report
    # --------------------------------------------------------

    unanswered_count = 0

    for entry in answers.values():

        if not isinstance(
            entry,
            dict,
        ):
            continue

        if is_empty_answer(
            entry.get("answer")
        ):
            unanswered_count += 1

    report = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "question_bank_entries": len(
            questions
        ),

        "knowledge_entries_before": (
            len(answers)
            - added
        ),

        "knowledge_entries_after": len(
            answers
        ),

        "questions_added": added,

        "questions_already_present": (
            already_present
        ),

        "existing_answers_preserved": (
            preserved_answers
        ),

        "metadata_updated": (
            metadata_updated
        ),

        "unanswered_entries": (
            unanswered_count
        ),

        "added_keys": added_keys,
    }

    report_path = (
        args.knowledge.parent
        / "question_bank_merge_report.json"
    )

    write_json(
        report_path,
        report,
    )

    # --------------------------------------------------------
    # Final output
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print("MERGE COMPLETE")
    print("=" * 72)

    print(
        f"Questions added:          {added}"
    )

    print(
        f"Already present:          "
        f"{already_present}"
    )

    print(
        f"Existing answers kept:    "
        f"{preserved_answers}"
    )

    print(
        f"Metadata updated:         "
        f"{metadata_updated}"
    )

    print(
        f"Total knowledge entries:  "
        f"{len(answers)}"
    )

    print(
        f"Currently unanswered:     "
        f"{unanswered_count}"
    )

    print()
    print(
        f"Knowledge: {args.knowledge}"
    )

    print(
        f"Report:    {report_path}"
    )

    print("=" * 72)

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )