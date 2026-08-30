from __future__ import annotations

import json
import struct
import sys
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy import select
import requests

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from apps.knowledge.db import (
    Base,
    Question,
    QuestionAlias,
    QuestionKeyword,
    engine,
    get_session,
)


KNOWLEDGE_PATH = ROOT / "config" / "knowledge.json"
SEMANTIC_INDEX_PATH = ROOT / "config" / "semantic_index.json"

EMBEDDING_MODEL = "nomic-embed-text:latest"
EMBEDDING_URL = "http://127.0.0.1:11434/api/embeddings"

EMBEDDING_TIMEOUT = 120

EMBEDDING_RETRIES = 3

def embedding_to_blob(
    embedding: list[float] | None,
) -> bytes | None:

    if not embedding:
        return None

    values = [
        float(value)
        for value in embedding
    ]

    return struct.pack(
        f"<{len(values)}f",
        *values,
    )

def generate_embedding(
    text: str,
) -> list[float]:

    last_error = None

    for attempt in range(
        1,
        EMBEDDING_RETRIES + 1,
    ):

        try:

            response = requests.post(
                EMBEDDING_URL,
                json={
                    "model": EMBEDDING_MODEL,
                    "prompt": text,
                },
                timeout=EMBEDDING_TIMEOUT,
            )

            response.raise_for_status()

            data = response.json()

            embedding = data.get(
                "embedding"
            )

            if not embedding:
                raise RuntimeError(
                    "Ollama returned no embedding"
                )

            return [
                float(value)
                for value in embedding
            ]

        except Exception as exc:

            last_error = exc

            print(
                f"[embedding] "
                f"attempt {attempt}/"
                f"{EMBEDDING_RETRIES} failed: "
                f"{exc}"
            )

    raise RuntimeError(
        "Failed to generate embedding "
        f"after {EMBEDDING_RETRIES} attempts"
    ) from last_error
    
    
def build_embedding_text(
    question: Question,
) -> str:

    parts = [
        question.question
    ]

    if question.canonical:
        parts.append(
            f"Canonical: {question.canonical}"
        )

    if question.category:
        parts.append(
            f"Category: {question.category}"
        )

    if question.technology:
        parts.append(
            f"Technology: {question.technology}"
        )

    aliases = [
        alias.alias
        for alias in question.aliases
        if alias.alias
    ]

    if aliases:
        parts.append(
            "Related questions: "
            + "; ".join(aliases)
        )

    keywords = [
        keyword.keyword
        for keyword in question.keywords
        if keyword.keyword
    ]

    if keywords:
        parts.append(
            "Keywords: "
            + ", ".join(keywords)
        )

    return "\n".join(parts)



def as_int(value) -> int:

    try:
        return int(value or 0)

    except (TypeError, ValueError):
        return 0


def as_float(value) -> float:

    try:
        return float(value or 0)

    except (TypeError, ValueError):
        return 0.0


def answer_to_string(answer) -> str:

    if answer is None:
        return ""

    if isinstance(answer, str):
        return answer

    return json.dumps(
        answer,
        ensure_ascii=False,
    )


def load_json(path: Path):

    if not path.exists():
        raise FileNotFoundError(
            f"Missing file: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        return json.load(file)


def migrate():

    print("=" * 72)
    print("JOBAGENT KNOWLEDGE + SEMANTIC INDEX → SQLITE")
    print("=" * 72)

    print(
        f"[load] Knowledge: {KNOWLEDGE_PATH}"
    )

    knowledge = load_json(
        KNOWLEDGE_PATH
    )

    answers = knowledge.get(
        "answers",
        {},
    )

    if not isinstance(answers, dict):
        raise ValueError(
            "knowledge.json 'answers' must be an object"
        )

    print(
        f"[load] Knowledge entries: {len(answers)}"
    )

    print(
        f"[load] Semantic index: {SEMANTIC_INDEX_PATH}"
    )

    semantic_index = load_json(
        SEMANTIC_INDEX_PATH
    )

    if not isinstance(
        semantic_index,
        list,
    ):
        raise ValueError(
            "semantic_index.json must contain a list"
        )

    print(
        f"[load] Semantic entries: {len(semantic_index)}"
    )

    # --------------------------------------------------------
    # Build semantic lookup
    # --------------------------------------------------------

    semantic_by_key: dict[str, dict] = {}

    for entry in semantic_index:

        if not isinstance(entry, dict):
            continue

        key = (
            entry.get("canonical")
            or entry.get("semantic_key")
        )

        if key:
            semantic_by_key[str(key)] = entry

    print(
        f"[load] Embedding entries: "
        f"{len(semantic_by_key)}"
    )

    # --------------------------------------------------------
    # Create database
    # --------------------------------------------------------

    print("[db] Creating tables...")

    Base.metadata.create_all(
        engine
    )

    session = get_session()

    inserted = 0
    updated = 0
    embeddings_imported = 0
    embeddings_generated = 0
    aliases_imported = 0
    keywords_imported = 0

    try:

        for index, (
            fallback_key,
            entry,
        ) in enumerate(
            answers.items(),
            start=1,
        ):

            if not isinstance(
                entry,
                dict,
            ):
                continue

            semantic_key = str(
                entry.get("semantic_key")
                or entry.get("canonical")
                or fallback_key
            )

            question_text = str(
                entry.get("question")
                or entry.get("canonical")
                or fallback_key
            )

            metadata = (
                entry.get(
                    "question_metadata"
                )
                or {}
            )

            if not isinstance(
                metadata,
                dict,
            ):
                metadata = {}

            answer = answer_to_string(
                entry.get("answer")
            )

            answer_status = (
                entry.get(
                    "answer_status"
                )
                or (
                    "answered"
                    if answer.strip()
                    else "unanswered"
                )
            )

            # ------------------------------------------------
            # Find existing question
            # ------------------------------------------------

            question = session.scalar(
                select(Question).where(
                    Question.semantic_key
                    == semantic_key
                )
            )

            if question is None:

                question = Question(
                    semantic_key=semantic_key,
                    canonical=entry.get(
                        "canonical"
                    ),
                    question=question_text,
                    answer=answer,
                    answer_status=answer_status,
                    source=entry.get(
                        "source"
                    ),
                    confidence=as_float(
                        entry.get(
                            "confidence"
                        )
                    ),
                    category=entry.get(
                        "category"
                    ),
                    technology=entry.get(
                        "technology"
                    ),
                    frequency=as_int(
                        metadata.get(
                            "frequency"
                        )
                    ),
                    required_count=as_int(
                        metadata.get(
                            "required_count"
                        )
                    ),
                    optional_count=as_int(
                        metadata.get(
                            "optional_count"
                        )
                    ),
                    company_count=as_int(
                        metadata.get(
                            "company_count"
                        )
                    ),
                    question_id=entry.get(
                        "question_id"
                    ),
                )

                session.add(
                    question
                )

                session.flush()

                inserted += 1

            else:

                # IMPORTANT:
                # Do not overwrite answers already
                # entered through Streamlit.

                if not question.answer.strip():

                    question.answer = answer

                    question.answer_status = (
                        answer_status
                    )

                question.question = (
                    question_text
                )

                question.canonical = (
                    entry.get(
                        "canonical"
                    )
                )

                question.source = (
                    entry.get(
                        "source"
                    )
                )

                question.confidence = (
                    as_float(
                        entry.get(
                            "confidence"
                        )
                    )
                )

                question.category = (
                    entry.get(
                        "category"
                    )
                )

                question.technology = (
                    entry.get(
                        "technology"
                    )
                )

                question.frequency = (
                    as_int(
                        metadata.get(
                            "frequency"
                        )
                    )
                )

                question.required_count = (
                    as_int(
                        metadata.get(
                            "required_count"
                        )
                    )
                )

                question.optional_count = (
                    as_int(
                        metadata.get(
                            "optional_count"
                        )
                    )
                )
                updated += 1
                
            # ------------------------------------------------
            # Import or generate embedding
            # ------------------------------------------------

            semantic_entry = semantic_by_key.get(
                semantic_key
            )

            embedding = None

            # ------------------------------------------------
            # First preference:
            # existing embedding from semantic_index.json
            # ------------------------------------------------

            if semantic_entry:

                embedding = semantic_entry.get(
                    "embedding"
                )

                if embedding:

                    print(
                        f"[embedding] "
                        f"{semantic_key}: importing existing"
                    )

            # ------------------------------------------------
            # Second preference:
            # generate missing embedding
            # ------------------------------------------------

            if not embedding:

                embedding_text = build_embedding_text(
                    question
                )

                print(
                    f"[embedding] "
                    f"{semantic_key}: generating..."
                )

                embedding = generate_embedding(
                    embedding_text
                )

            # ------------------------------------------------
            # Store embedding
            # ------------------------------------------------

            if embedding:

                question.embedding = (
                    embedding_to_blob(
                        embedding
                    )
                )

                question.embedding_model = (
                    EMBEDDING_MODEL
                )

                question.embedding_dimension = (
                    len(embedding)
                )

                question.embedding_updated_at = (
                    datetime.now(
                        timezone.utc
                    )
                )

                if semantic_entry and semantic_entry.get(
                    "embedding"
                ):
                    embeddings_imported += 1

                else:
                    embeddings_generated += 1
                    
        
        # ------------------------------------------------
            # Aliases
            # ------------------------------------------------

            question.aliases.clear()

            aliases = (
                entry.get("aliases")
                or []
            )

            if isinstance(
                aliases,
                str,
            ):
                aliases = [
                    aliases
                ]

            for alias in aliases:

                alias_text = str(
                    alias
                ).strip()

                if not alias_text:
                    continue

                question.aliases.append(
                    QuestionAlias(
                        alias=alias_text
                    )
                )

                aliases_imported += 1

            # ------------------------------------------------
            # Keywords
            # ------------------------------------------------

            question.keywords.clear()

            keywords = (
                entry.get("keywords")
                or []
            )

            if isinstance(
                keywords,
                str,
            ):
                keywords = [
                    keywords
                ]

            for keyword in keywords:

                keyword_text = str(
                    keyword
                ).strip()

                if not keyword_text:
                    continue

                question.keywords.append(
                    QuestionKeyword(
                        keyword=keyword_text
                    )
                )

                keywords_imported += 1

            # ------------------------------------------------
            # Progress
            # ------------------------------------------------

            if (
                index % 25 == 0
                or index == len(answers)
            ):

                print(
                    f"[migrate] "
                    f"{index}/{len(answers)}"
                )

        session.commit()

    except Exception:

        session.rollback()

        raise

    finally:

        session.close()

    # --------------------------------------------------------
    # Report
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print("MIGRATION COMPLETE")
    print("=" * 72)

    print(
        f"Knowledge entries:      {len(answers)}"
    )

    print(
        f"Inserted:                {inserted}"
    )

    print(
        f"Updated:                 {updated}"
    )

    print(
        f"Embeddings imported:     {embeddings_imported}"
    )

    print(
        f"Embeddings missing:      {embeddings_generated}"
    )

    print(
        f"Aliases imported:        {aliases_imported}"
    )

    print(
        f"Keywords imported:       {keywords_imported}"
    )

    print(
        f"Embedding model:         {EMBEDDING_MODEL}"
    )

    print(
        f"Database:                "
        f"{ROOT / 'data' / 'jobagent.db'}"
    )

    print("=" * 72)


if __name__ == "__main__":
    migrate()