#!/usr/bin/env python3

"""
Build a practical question bank from Greenhouse software/IT jobs.

Pipeline:

    software_jobs.jsonl
            |
            v
    extract questions
            |
            v
    normalize text
            |
            v
    remove form/profile noise
            |
            v
    exact deduplication
            |
            v
    rule-based intent grouping
            |
            v
    semantic grouping for remaining questions
            |
            v
    canonical question bank
            |
            +--> questions.json
            +--> unanswered.json
            +--> report.json

Designed for ~90% practical coverage rather than perfect classification.

Semantic model:
    Ollama / nomic-embed-text

Default Ollama endpoint:
    http://127.0.0.1:11434
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import time
import unicodedata

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Optional
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


# ============================================================
# Configuration
# ============================================================

DEFAULT_INPUT = Path(
    "data/career_sources/filtered/software_jobs.jsonl"
)

DEFAULT_OUTPUT_DIR = Path(
    "data/question_bank"
)

DEFAULT_OLLAMA_URL = (
    "http://127.0.0.1:11434"
)

DEFAULT_EMBED_MODEL = (
    "nomic-embed-text"
)

DEFAULT_SEMANTIC_THRESHOLD = 0.82

# Do not let semantic grouping create huge accidental clusters.
MAX_CLUSTER_SIZE = 100


# ============================================================
# Categories
# ============================================================

CATEGORIES = (
    "personal_information",
    "contact_information",
    "resume",
    "cover_letter",
    "education",
    "experience",
    "technical_experience",
    "skills",
    "projects",
    "salary",
    "notice_period",
    "availability",
    "work_authorization",
    "visa_sponsorship",
    "relocation",
    "work_preferences",
    "company_relationship",
    "background_check",
    "legal_consent",
    "behavioral",
    "motivation",
    "company_interest",
    "role_interest",
    "references",
    "other",
)


# ============================================================
# Noise / standard application fields
# ============================================================

NOISE_EXACT = {
    "first name",
    "last name",
    "full name",
    "preferred name",
    "email",
    "email address",
    "phone",
    "phone number",
    "mobile phone",
    "mobile phone number",
    "address",
    "street address",
    "city",
    "state",
    "country",
    "zip code",
    "postal code",
    "linkedin",
    "linkedin profile",
    "linkedin url",
    "github",
    "github profile",
    "github url",
    "portfolio",
    "portfolio url",
    "personal website",
    "website",
    "resume",
    "resume upload",
    "resume/cv",
    "cv",
    "cv/resume",
    "upload resume",
    "upload cv",
    "cover letter",
}

NOISE_PATTERNS = (
    r"^upload (your )?(resume|cv)",
    r"^(resume|cv)( upload)?$",
    r"^please upload",
    r"^attach (your )?(resume|cv)",
)


# ============================================================
# Common wording normalization
# ============================================================

REPLACEMENTS = (
    (r"\bwhat's\b", "what is"),
    (r"\bwhats\b", "what is"),
    (r"\bhow many years\b", "years"),
    (r"\bhow long have you\b", "years"),
    (r"\bhow long\b", "years"),
    (r"\bexperience with\b", "experience"),
    (r"\bexperience in\b", "experience"),
    (r"\byears using\b", "years experience"),
    (r"\byears of experience\b", "years experience"),
    (r"\byears experience\b", "years experience"),
    (r"\byou have\b", "you have"),
    (r"\bdo you possess\b", "do you have"),
    (r"\bare you currently\b", "are you"),
    (r"\bplease\b", ""),
    (r"\bcould you\b", "can you"),
    (r"\bwould you\b", "do you"),
)


# ============================================================
# Intent patterns
# ============================================================

CATEGORY_PATTERNS: list[tuple[str, tuple[str, ...]]] = [
    (
        "salary",
        (
            "ctc",
            "salary",
            "compensation",
            "expected pay",
            "expected salary",
            "current pay",
            "current salary",
            "hourly rate",
            "pay expectation",
        ),
    ),
    (
        "notice_period",
        (
            "notice period",
            "notice duration",
            "serving notice",
            "days notice",
            "notice required",
            "when can you join",
            "joining date",
        ),
    ),
    (
        "work_authorization",
        (
            "authorized to work",
            "authorised to work",
            "right to work",
            "legally work",
            "work authorization",
            "work authorisation",
            "eligible to work",
        ),
    ),
    (
        "visa_sponsorship",
        (
            "visa",
            "sponsorship",
            "sponsor",
            "work permit",
        ),
    ),
    (
        "relocation",
        (
            "relocate",
            "relocation",
            "move to",
            "willing to move",
        ),
    ),
    (
        "availability",
        (
            "available",
            "availability",
            "start date",
            "joining date",
            "when can you start",
            "when could you start",
        ),
    ),
    (
        "education",
        (
            "degree",
            "university",
            "college",
            "school",
            "education",
            "graduation",
            "graduate",
            "cgpa",
            "gpa",
            "major",
            "field of study",
            "academic",
        ),
    ),
    (
        "company_relationship",
        (
            "worked for",
            "worked at",
            "previously worked",
            "former employee",
            "employee of",
            "affiliate",
            "subsidiary",
            "previous application",
            "applied before",
        ),
    ),
    (
        "background_check",
        (
            "background check",
            "background verification",
            "criminal record",
            "background screening",
        ),
    ),
    (
        "legal_consent",
        (
            "consent",
            "privacy policy",
            "terms and conditions",
            "data processing",
            "data retention",
            "gdpr",
            "agree to",
            "acknowledge",
        ),
    ),
    (
        "references",
        (
            "reference",
            "referee",
            "professional reference",
        ),
    ),
    (
        "company_interest",
        (
            "why this company",
            "why our company",
            "why do you want to work here",
            "why interested in our company",
            "what interests you about our company",
        ),
    ),
    (
        "role_interest",
        (
            "why this role",
            "why this position",
            "why are you interested in this role",
            "why interested in this position",
        ),
    ),
    (
        "motivation",
        (
            "motivation",
            "what motivates you",
            "why do you want",
            "why are you interested",
        ),
    ),
    (
        "cover_letter",
        (
            "cover letter",
            "letter of motivation",
        ),
    ),
    (
        "behavioral",
        (
            "tell me about a time",
            "describe a time",
            "give an example",
            "conflict",
            "leadership",
            "failure",
            "challenge",
            "strength",
            "weakness",
            "teamwork",
        ),
    ),
    (
        "technical_experience",
        (
            "experience with",
            "experience in",
            "years experience",
            "technical experience",
            "programming experience",
            "development experience",
        ),
    ),
    (
        "projects",
        (
            "project",
            "projects",
            "built",
            "developed",
            "application you built",
        ),
    ),
]


# ============================================================
# Dataclasses
# ============================================================

@dataclass
class QuestionOccurrence:
    text: str
    normalized: str
    job_id: str
    company: str
    job_title: str
    job_url: str
    required: bool
    field_type: str
    field_id: str
    value_options: list[str] = field(default_factory=list)


@dataclass
class QuestionGroup:
    group_id: str
    canonical_question: str
    category: str
    variants: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    occurrences: list[QuestionOccurrence] = field(
        default_factory=list
    )


# ============================================================
# Text utilities
# ============================================================

def normalize_text(text: Any) -> str:
    if text is None:
        return ""

    text = str(text)

    text = unicodedata.normalize(
        "NFKC",
        text,
    )

    text = text.replace("\u00a0", " ")
    text = text.replace("\u2018", "'")
    text = text.replace("\u2019", "'")
    text = text.replace("\u201c", '"')
    text = text.replace("\u201d", '"')
    text = text.replace("\u2013", "-")
    text = text.replace("\u2014", "-")

    text = text.lower().strip()

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    text = re.sub(
        r"\s*([?!.,:;])\s*",
        r"\1",
        text,
    )

    for pattern, replacement in REPLACEMENTS:
        text = re.sub(
            pattern,
            replacement,
            text,
            flags=re.IGNORECASE,
        )

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip(" .?!")


def clean_display_question(text: str) -> str:
    text = normalize_text(text)

    if not text:
        return ""

    text = text[0].upper() + text[1:]

    if not text.endswith("?"):
        text += "?"

    return text


def question_hash(text: str) -> str:
    return hashlib.sha1(
        text.encode("utf-8")
    ).hexdigest()[:12]


# ============================================================
# Question filtering
# ============================================================

def is_noise_question(text: str) -> bool:
    normalized = normalize_text(text)

    if not normalized:
        return True

    if normalized in NOISE_EXACT:
        return True

    for pattern in NOISE_PATTERNS:
        if re.search(
            pattern,
            normalized,
            flags=re.IGNORECASE,
        ):
            return True

    return False


# ============================================================
# Category detection
# ============================================================

def detect_category(
    question: str,
) -> str:
    text = normalize_text(question)

    for category, patterns in CATEGORY_PATTERNS:
        for pattern in patterns:
            if pattern in text:
                return category

    return "other"


# ============================================================
# Keyword extraction
# ============================================================

STOPWORDS = {
    "what",
    "is",
    "are",
    "do",
    "you",
    "your",
    "the",
    "a",
    "an",
    "to",
    "of",
    "with",
    "for",
    "in",
    "on",
    "have",
    "has",
    "how",
    "many",
    "years",
    "can",
    "will",
    "would",
    "could",
    "please",
    "tell",
    "me",
    "about",
    "and",
    "or",
    "this",
    "that",
    "role",
    "position",
}


def extract_keywords(
    questions: Iterable[str],
) -> list[str]:

    counter: Counter[str] = Counter()

    for question in questions:
        text = normalize_text(question)

        words = re.findall(
            r"[a-zA-Z][a-zA-Z0-9+#.-]*",
            text,
        )

        for word in words:
            if (
                len(word) >= 3
                and word not in STOPWORDS
            ):
                counter[word] += 1

    return [
        word
        for word, _ in counter.most_common(20)
    ]


# ============================================================
# JSONL loading
# ============================================================

def iter_jsonl(
    path: Path,
) -> Iterable[dict[str, Any]]:

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line_number, line in enumerate(
            file,
            start=1,
        ):
            line = line.strip()

            if not line:
                continue

            try:
                data = json.loads(line)

                if isinstance(data, dict):
                    yield data

            except json.JSONDecodeError as exc:
                print(
                    f"[warning] Invalid JSON at line "
                    f"{line_number}: {exc}",
                    file=sys.stderr,
                )


# ============================================================
# Extract questions
# ============================================================

def extract_questions(
    path: Path,
) -> tuple[
    list[QuestionOccurrence],
    dict[str, int],
]:

    occurrences: list[
        QuestionOccurrence
    ] = []

    stats = {
        "jobs": 0,
        "question_occurrences": 0,
        "noise_questions": 0,
        "invalid_questions": 0,
    }

    for job in iter_jsonl(path):

        stats["jobs"] += 1

        company = str(
            job.get("company")
            or job.get("company_name")
            or ""
        ).strip()

        job_title = str(
            job.get("job_title")
            or job.get("title")
            or job.get("name")
            or ""
        ).strip()

        job_url = str(
            job.get("job_url")
            or job.get("url")
            or job.get("application_url")
            or ""
        ).strip()

        job_id = str(
            job.get("job_id")
            or job.get("id")
            or job_url
            or f"{company}:{job_title}"
        )

        questions = job.get(
            "questions",
            [],
        )

        if not isinstance(
            questions,
            list,
        ):
            continue

        for raw_question in questions:

            if isinstance(
                raw_question,
                str,
            ):
                label = raw_question
                required = False
                field_type = "unknown"
                field_id = ""
                options = []

            elif isinstance(
                raw_question,
                dict,
            ):
                label = (
                    raw_question.get("label")
                    or raw_question.get("question")
                    or raw_question.get("text")
                    or raw_question.get("name")
                    or ""
                )

                required = bool(
                    raw_question.get(
                        "required",
                        False,
                    )
                )

                field_type = str(
                    raw_question.get(
                        "type",
                        raw_question.get(
                            "field_type",
                            "unknown",
                        ),
                    )
                    or "unknown"
                )

                field_id = str(
                    raw_question.get(
                        "id",
                        raw_question.get(
                            "field_id",
                            "",
                        ),
                    )
                    or ""
                )

                options = (
                    raw_question.get(
                        "options",
                        [],
                    )
                )

                if not isinstance(
                    options,
                    list,
                ):
                    options = []

                options = [
                    str(option)
                    for option in options
                ]

            else:
                stats["invalid_questions"] += 1
                continue

            label = str(label).strip()

            if not label:
                stats["invalid_questions"] += 1
                continue

            stats[
                "question_occurrences"
            ] += 1

            if is_noise_question(label):
                stats["noise_questions"] += 1
                continue

            normalized = normalize_text(label)

            if len(normalized) < 3:
                stats["invalid_questions"] += 1
                continue

            occurrences.append(
                QuestionOccurrence(
                    text=label,
                    normalized=normalized,
                    job_id=job_id,
                    company=company,
                    job_title=job_title,
                    job_url=job_url,
                    required=required,
                    field_type=field_type,
                    field_id=field_id,
                    value_options=options,
                )
            )

    return occurrences, stats


# ============================================================
# Exact deduplication
# ============================================================

def exact_deduplicate(
    occurrences: list[QuestionOccurrence],
) -> dict[str, QuestionGroup]:

    groups: dict[
        str,
        QuestionGroup
    ] = {}

    for occurrence in occurrences:

        key = occurrence.normalized

        if key not in groups:

            group_id = (
                "q_"
                + question_hash(key)
            )

            groups[key] = QuestionGroup(
                group_id=group_id,
                canonical_question=clean_display_question(
                    occurrence.text
                ),
                category=detect_category(
                    occurrence.text
                ),
            )

        groups[key].occurrences.append(
            occurrence
        )

    return groups


# ============================================================
# Rule-based semantic signatures
# ============================================================

def extract_technology(
    text: str,
) -> Optional[str]:

    technologies = (
        "python",
        "cpp",
        "c++",
        "c#",
        "java",
        "javascript",
        "typescript",
        "react",
        "next.js",
        "nextjs",
        "node.js",
        "nodejs",
        "django",
        "fastapi",
        "sql",
        "postgresql",
        "postgres",
        "mongodb",
        "redis",
        "docker",
        "kubernetes",
        "aws",
        "azure",
        "gcp",
        "golang",
        "rust",
        "php",
        "ruby",
        "swift",
        "kotlin",
        "flutter",
    )

    normalized = normalize_text(text)

    for technology in technologies:
        if technology in normalized:
            return technology

    return None


def semantic_signature(
    question: str,
) -> tuple[str, Optional[str]]:

    category = detect_category(
        question
    )

    technology = extract_technology(
        question
    )

    return category, technology


def can_rule_group(
    a: QuestionGroup,
    b: QuestionGroup,
) -> bool:

    category_a, tech_a = semantic_signature(
        a.canonical_question
    )

    category_b, tech_b = semantic_signature(
        b.canonical_question
    )

    if category_a != category_b:
        return False

    if tech_a != tech_b:
        return False

    # Only aggressively merge categories where
    # wording differences are usually harmless.
    mergeable_categories = {
        "salary",
        "notice_period",
        "availability",
        "work_authorization",
        "visa_sponsorship",
        "relocation",
        "company_relationship",
        "background_check",
        "references",
        "company_interest",
        "role_interest",
        "technical_experience",
        "education",
    }

    return category_a in mergeable_categories


# ============================================================
# Ollama embeddings
# ============================================================

class OllamaEmbedder:

    def __init__(
        self,
        base_url: str,
        model: str,
        timeout: int = 60,
    ) -> None:

        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def embed(
        self,
        text: str,
    ) -> list[float]:

        payload = json.dumps(
            {
                "model": self.model,
                "prompt": text,
            }
        ).encode("utf-8")

        request = Request(
            f"{self.base_url}/api/embeddings",
            data=payload,
            headers={
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(
                request,
                timeout=self.timeout,
            ) as response:

                data = json.loads(
                    response.read().decode(
                        "utf-8"
                    )
                )

        except (
            HTTPError,
            URLError,
            TimeoutError,
            OSError,
        ) as exc:

            raise RuntimeError(
                f"Ollama embedding failed: {exc}"
            ) from exc

        embedding = data.get(
            "embedding"
        )

        if not embedding:
            raise RuntimeError(
                "Ollama returned no embedding."
            )

        return [
            float(value)
            for value in embedding
        ]


def cosine_similarity(
    a: list[float],
    b: list[float],
) -> float:

    if not a or not b:
        return 0.0

    if len(a) != len(b):
        return 0.0

    dot = sum(
        x * y
        for x, y in zip(a, b)
    )

    norm_a = math.sqrt(
        sum(x * x for x in a)
    )

    norm_b = math.sqrt(
        sum(x * x for x in b)
    )

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot / (
        norm_a * norm_b
    )


# ============================================================
# Semantic grouping
# ============================================================

def semantic_group(
    groups: dict[str, QuestionGroup],
    embedder: Optional[OllamaEmbedder],
    threshold: float,
) -> list[QuestionGroup]:

    original = list(
        groups.values()
    )

    if not embedder:
        return original

    # Process category/technology buckets separately.
    buckets: dict[
        tuple[str, Optional[str]],
        list[QuestionGroup],
    ] = defaultdict(list)

    for group in original:

        signature = semantic_signature(
            group.canonical_question
        )

        buckets[signature].append(
            group
        )

    final_groups: list[
        QuestionGroup
    ] = []

    total = len(original)
    processed = 0

    for bucket_key, bucket in buckets.items():

        if len(bucket) <= 1:
            final_groups.extend(bucket)
            processed += len(bucket)
            continue

        representatives: list[
            tuple[QuestionGroup, list[float]]
        ] = []

        for group in bucket:

            processed += 1

            if processed % 25 == 0:
                print(
                    f"[semantic] "
                    f"{processed}/{total}"
                )

            try:
                vector = embedder.embed(
                    group.canonical_question
                )
            except RuntimeError as exc:
                print(
                    f"[warning] Embedding failed: "
                    f"{exc}",
                    file=sys.stderr,
                )

                final_groups.append(
                    group
                )

                continue

            matched = False

            best_index = -1
            best_score = -1.0

            for index, (
                representative,
                representative_vector,
            ) in enumerate(
                representatives
            ):

                if (
                    len(
                        representative.occurrences
                    )
                    >= MAX_CLUSTER_SIZE
                ):
                    continue

                score = cosine_similarity(
                    vector,
                    representative_vector,
                )

                if score > best_score:
                    best_score = score
                    best_index = index

            if (
                best_index >= 0
                and best_score >= threshold
            ):

                representative = (
                    representatives[
                        best_index
                    ][0]
                )

                representative.occurrences.extend(
                    group.occurrences
                )

                for occurrence in group.occurrences:
                    if (
                        occurrence.text
                        not in representative.variants
                        and occurrence.text
                        != representative.canonical_question
                    ):
                        representative.variants.append(
                            occurrence.text
                        )

                matched = True

            if not matched:
                representatives.append(
                    (
                        group,
                        vector,
                    )
                )

        final_groups.extend(
            group
            for group, _ in representatives
        )

    return final_groups


# ============================================================
# Group cleanup
# ============================================================

def finalize_groups(
    groups: list[QuestionGroup],
) -> list[dict[str, Any]]:

    results = []

    for group in groups:

        all_questions = [
            occurrence.text
            for occurrence in group.occurrences
        ]

        unique_variants = []

        seen = set()

        for question in all_questions:

            normalized = normalize_text(
                question
            )

            if normalized in seen:
                continue

            seen.add(normalized)

            if (
                normalize_text(question)
                != normalize_text(
                    group.canonical_question
                )
            ):
                unique_variants.append(
                    question
                )

        group.variants = unique_variants

        keywords = extract_keywords(
            all_questions
        )

        companies = sorted(
            {
                occurrence.company
                for occurrence
                in group.occurrences
                if occurrence.company
            }
        )

        examples = []

        seen_examples = set()

        for occurrence in group.occurrences:

            key = (
                occurrence.company,
                occurrence.job_title,
                occurrence.job_url,
            )

            if key in seen_examples:
                continue

            seen_examples.add(key)

            examples.append(
                {
                    "company": occurrence.company,
                    "job_title": occurrence.job_title,
                    "job_url": occurrence.job_url,
                    "required": occurrence.required,
                }
            )

            if len(examples) >= 10:
                break

        required_count = sum(
            1
            for occurrence
            in group.occurrences
            if occurrence.required
        )

        optional_count = (
            len(group.occurrences)
            - required_count
        )

        results.append(
            {
                "question_id": group.group_id,
                "canonical_question": (
                    group.canonical_question
                ),
                "category": group.category,
                "technology": extract_technology(
                    group.canonical_question
                ),
                "variants": group.variants,
                "keywords": keywords,
                "answer": None,
                "answer_status": "unanswered",
                "stats": {
                    "frequency": len(
                        group.occurrences
                    ),
                    "required_count": (
                        required_count
                    ),
                    "optional_count": (
                        optional_count
                    ),
                    "company_count": len(
                        companies
                    ),
                },
                "companies": companies[
                    :50
                ],
                "examples": examples,
            }
        )

    results.sort(
        key=lambda item: (
            -item["stats"]["frequency"],
            item["canonical_question"].lower(),
        )
    )

    return results


# ============================================================
# Knowledge matching
# ============================================================

def load_knowledge(
    path: Optional[Path],
) -> dict[str, Any]:

    if path is None:
        return {}

    if not path.exists():
        print(
            f"[warning] Knowledge file not found: "
            f"{path}"
        )
        return {}

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        data = json.load(file)

    if not isinstance(
        data,
        dict,
    ):
        return {}

    # Support:
    #
    # {
    #   "answers": {...}
    # }
    #
    # and direct:
    #
    # {
    #   "python_experience": {...}
    # }

    answers = data.get(
        "answers"
    )

    if isinstance(
        answers,
        dict,
    ):
        return answers

    return data


def knowledge_text(
    entry: Any,
) -> str:

    if isinstance(
        entry,
        str,
    ):
        return entry

    if not isinstance(
        entry,
        dict,
    ):
        return ""

    return str(
        entry.get("question")
        or entry.get("canonical")
        or entry.get("semantic_key")
        or ""
    )


def match_knowledge(
    questions: list[dict[str, Any]],
    knowledge: dict[str, Any],
) -> int:

    if not knowledge:
        return 0

    matched = 0

    # Cheap keyword/canonical matching.
    for question in questions:

        canonical = normalize_text(
            question["canonical_question"]
        )

        keywords = set(
            question.get(
                "keywords",
                [],
            )
        )

        best_key = None
        best_score = 0

        for key, entry in knowledge.items():

            candidate = normalize_text(
                str(key)
            )

            entry_text = normalize_text(
                knowledge_text(entry)
            )

            score = 0

            if candidate and candidate in canonical:
                score += 5

            if (
                entry_text
                and entry_text in canonical
            ):
                score += 5

            candidate_words = set(
                re.findall(
                    r"[a-z0-9+#.-]+",
                    candidate,
                )
            )

            score += len(
                candidate_words
                & keywords
            )

            if score > best_score:
                best_score = score
                best_key = key

        if (
            best_key is not None
            and best_score >= 2
        ):

            entry = knowledge[
                best_key
            ]

            answer = (
                entry.get("answer")
                if isinstance(
                    entry,
                    dict,
                )
                else entry
            )

            if answer not in (
                None,
                "",
                [],
                {},
            ):
                question[
                    "answer"
                ] = answer

                question[
                    "answer_status"
                ] = "answered"

                question[
                    "knowledge_key"
                ] = best_key

                matched += 1

    return matched


# ============================================================
# Report
# ============================================================

def build_report(
    extraction_stats: dict[str, int],
    questions: list[dict[str, Any]],
    matched: int,
    semantic_enabled: bool,
) -> dict[str, Any]:

    total_occurrences = (
        extraction_stats[
            "question_occurrences"
        ]
    )

    answered = sum(
        1
        for question in questions
        if question[
            "answer_status"
        ]
        == "answered"
    )

    unanswered = len(
        questions
    ) - answered

    categories = Counter(
        question["category"]
        for question in questions
    )

    required_groups = sum(
        1
        for question in questions
        if question[
            "stats"
        ]["required_count"] > 0
    )

    return {
        "pipeline": {
            "name": "career_question_bank",
            "version": "1.0",
            "semantic_enabled": semantic_enabled,
        },
        "jobs": extraction_stats[
            "jobs"
        ],
        "question_occurrences": (
            total_occurrences
        ),
        "noise_questions_removed": (
            extraction_stats[
                "noise_questions"
            ]
        ),
        "invalid_questions": (
            extraction_stats[
                "invalid_questions"
            ]
        ),
        "canonical_question_groups": len(
            questions
        ),
        "required_question_groups": (
            required_groups
        ),
        "answered_question_groups": (
            answered
        ),
        "unanswered_question_groups": (
            unanswered
        ),
        "coverage": (
            answered / len(questions)
            if questions
            else 0.0
        ),
        "categories": dict(
            categories.most_common()
        ),
        "top_questions": [
            {
                "question": question[
                    "canonical_question"
                ],
                "frequency": question[
                    "stats"
                ]["frequency"],
                "category": question[
                    "category"
                ],
            }
            for question in questions[:50]
        ],
    }


# ============================================================
# Write files
# ============================================================

def write_json(
    path: Path,
    data: Any,
) -> None:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False,
        )


# ============================================================
# Main
# ============================================================

def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Build a normalized and grouped "
            "career application question bank."
        )
    )

    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        default=DEFAULT_INPUT,
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
    )

    parser.add_argument(
        "--knowledge",
        type=Path,
        default=None,
        help=(
            "Optional knowledge.json used "
            "to mark known answers."
        ),
    )

    parser.add_argument(
        "--ollama-url",
        default=DEFAULT_OLLAMA_URL,
    )

    parser.add_argument(
        "--model",
        default=DEFAULT_EMBED_MODEL,
    )

    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_SEMANTIC_THRESHOLD,
        help=(
            "Semantic grouping threshold. "
            "Default: 0.82"
        ),
    )

    parser.add_argument(
        "--no-semantic",
        action="store_true",
        help=(
            "Disable Ollama semantic grouping."
        ),
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help=(
            "Process only the first N jobs."
        ),
    )

    args = parser.parse_args()

    input_path = args.input

    if not input_path.exists():

        print(
            f"[error] Input file does not exist: "
            f"{input_path}",
            file=sys.stderr,
        )

        return 1

    print("=" * 72)
    print("CAREER QUESTION BANK BUILDER")
    print("=" * 72)
    print(f"Input:       {input_path}")
    print(f"Output:      {args.output_dir}")
    print(
        f"Semantic:    "
        f"{'DISABLED' if args.no_semantic else 'ENABLED'}"
    )

    if not args.no_semantic:
        print(
            f"Embedding:   {args.model}"
        )
        print(
            f"Threshold:   {args.threshold}"
        )

    print("=" * 72)

    # --------------------------------------------------------
    # Extraction
    # --------------------------------------------------------

    print(
        "\n[1/6] Extracting questions..."
    )

    occurrences, extraction_stats = (
        extract_questions(
            input_path
        )
    )

    if args.limit is not None:

        # This is intentionally applied after extraction
        # only for simple testing. For production, omit --limit.
        job_ids = []

        for occurrence in occurrences:

            if occurrence.job_id not in job_ids:
                job_ids.append(
                    occurrence.job_id
                )

        allowed = set(
            job_ids[: args.limit]
        )

        occurrences = [
            occurrence
            for occurrence in occurrences
            if occurrence.job_id in allowed
        ]

    print(
        f"[extract] Jobs: "
        f"{extraction_stats['jobs']}"
    )

    print(
        f"[extract] Question occurrences: "
        f"{len(occurrences)}"
    )

    print(
        f"[extract] Noise removed: "
        f"{extraction_stats['noise_questions']}"
    )

    # --------------------------------------------------------
    # Exact dedupe
    # --------------------------------------------------------

    print(
        "\n[2/6] Exact deduplication..."
    )

    groups = exact_deduplicate(
        occurrences
    )

    print(
        f"[dedupe] Unique normalized questions: "
        f"{len(groups)}"
    )

    # --------------------------------------------------------
    # Rule grouping
    # --------------------------------------------------------

    print(
        "\n[3/6] Rule-based grouping..."
    )

    group_list = list(
        groups.values()
    )

    merged: list[
        QuestionGroup
    ] = []

    consumed = set()

    for index, group in enumerate(
        group_list
    ):

        if index in consumed:
            continue

        current = group

        for other_index in range(
            index + 1,
            len(group_list),
        ):

            if other_index in consumed:
                continue

            other = group_list[
                other_index
            ]

            if can_rule_group(
                current,
                other,
            ):

                current.occurrences.extend(
                    other.occurrences
                )

                consumed.add(
                    other_index
                )

        merged.append(
            current
        )

    print(
        f"[rules] Groups after rule merging: "
        f"{len(merged)}"
    )

    # --------------------------------------------------------
    # Semantic grouping
    # --------------------------------------------------------

    print(
        "\n[4/6] Semantic grouping..."
    )

    embedder = None

    if not args.no_semantic:

        embedder = OllamaEmbedder(
            base_url=args.ollama_url,
            model=args.model,
        )

        try:
            # Cheap health check.
            embedder.embed(
                "test question"
            )

            print(
                "[semantic] Ollama is available."
            )

        except RuntimeError as exc:

            print(
                f"[warning] Ollama unavailable: "
                f"{exc}"
            )

            print(
                "[semantic] Continuing without "
                "semantic grouping."
            )

            embedder = None

    semantic_groups = semantic_group(
        {
            group.group_id: group
            for group in merged
        },
        embedder,
        args.threshold,
    )

    print(
        f"[semantic] Final groups: "
        f"{len(semantic_groups)}"
    )

    # --------------------------------------------------------
    # Finalize
    # --------------------------------------------------------

    print(
        "\n[5/6] Building final question bank..."
    )

    questions = finalize_groups(
        semantic_groups
    )

    # --------------------------------------------------------
    # Knowledge matching
    # --------------------------------------------------------

    print(
        "\n[6/6] Matching existing knowledge..."
    )

    knowledge = load_knowledge(
        args.knowledge
    )

    matched = match_knowledge(
        questions,
        knowledge,
    )

    print(
        f"[knowledge] Existing answers matched: "
        f"{matched}"
    )

    unanswered = [
        question
        for question in questions
        if question[
            "answer_status"
        ]
        != "answered"
    ]

    # --------------------------------------------------------
    # Output
    # --------------------------------------------------------

    args.output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    questions_path = (
        args.output_dir
        / "questions.json"
    )

    unanswered_path = (
        args.output_dir
        / "unanswered.json"
    )

    report_path = (
        args.output_dir
        / "report.json"
    )

    write_json(
        questions_path,
        {
            "version": "1.0",
            "generated_at": time.strftime(
                "%Y-%m-%dT%H:%M:%SZ",
                time.gmtime(),
            ),
            "questions": questions,
        },
    )

    write_json(
        unanswered_path,
        {
            "version": "1.0",
            "count": len(unanswered),
            "questions": unanswered,
        },
    )

    report = build_report(
        extraction_stats,
        questions,
        matched,
        semantic_enabled=(
            embedder is not None
        ),
    )

    write_json(
        report_path,
        report,
    )

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print("QUESTION BANK COMPLETE")
    print("=" * 72)

    print(
        f"Jobs processed:           "
        f"{report['jobs']}"
    )

    print(
        f"Question occurrences:     "
        f"{report['question_occurrences']}"
    )

    print(
        f"Noise removed:            "
        f"{report['noise_questions_removed']}"
    )

    print(
        f"Canonical groups:         "
        f"{report['canonical_question_groups']}"
    )

    print(
        f"Answered:                 "
        f"{report['answered_question_groups']}"
    )

    print(
        f"Unanswered:               "
        f"{report['unanswered_question_groups']}"
    )

    print(
        f"Coverage:                 "
        f"{report['coverage'] * 100:.1f}%"
    )

    print()
    print(
        f"Questions:   {questions_path}"
    )

    print(
        f"Unanswered:  {unanswered_path}"
    )

    print(
        f"Report:      {report_path}"
    )

    print("=" * 72)

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )