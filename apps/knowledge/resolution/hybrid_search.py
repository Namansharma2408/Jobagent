from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


# ============================================================
# Technology / entity aliases
# ============================================================

TECH_ALIASES: dict[str, str] = {
    # C++
    "cpp": "c++",
    "c plus plus": "c++",
    "c++": "c++",

    # JavaScript
    "js": "javascript",
    "javascript": "javascript",
    "javascript.js": "javascript",

    # TypeScript
    "ts": "typescript",
    "typescript": "typescript",

    # React
    "reactjs": "react",
    "react.js": "react",
    "react": "react",

    # Next.js
    "nextjs": "next.js",
    "next.js": "next.js",
    "next": "next.js",

    # Node
    "nodejs": "node.js",
    "node.js": "node.js",
    "node": "node.js",

    # PostgreSQL
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "psql": "postgresql",

    # MongoDB
    "mongo": "mongodb",
    "mongodb": "mongodb",

    # FastAPI
    "fast api": "fastapi",
    "fastapi": "fastapi",

    # Django
    "django": "django",

    # MERN
    "mern": "mern",

    # APIs
    "rest api": "rest api",
    "rest apis": "rest api",
    "restful api": "rest api",
    "restful apis": "rest api",

    # AI / ML
    "ai": "artificial intelligence",
    "artificial intelligence": "artificial intelligence",

    "ml": "machine learning",
    "machine learning": "machine learning",

    # RAG
    "rag": "rag",
    "retrieval augmented generation": "rag",

    # LangChain
    "langchain": "langchain",

    # Ollama
    "ollama": "ollama",

    # Docker
    "docker": "docker",

    # Kubernetes
    "k8s": "kubernetes",
    "kubernetes": "kubernetes",

    # Linux
    "linux": "linux",

    # SQL
    "sql": "sql",

    # AWS
    "aws": "aws",
    "amazon web services": "aws",
}


# ============================================================
# Common spelling normalization
# ============================================================

SPELLING_ALIASES: dict[str, str] = {
    "experiance": "experience",
    "experince": "experience",
    "expirience": "experience",

    "yrs": "years",
    "yr": "year",

    "compensation": "salary",
    "ctc": "ctc",
}


# ============================================================
# Stop words
#
# We don't want generic application-form words to dominate
# keyword matching.
# ============================================================

STOP_WORDS = {
    "a",
    "an",
    "the",
    "of",
    "do",
    "does",
    "did",
    "you",
    "your",
    "i",
    "me",
    "my",
    "we",
    "our",
    "are",
    "is",
    "am",
    "have",
    "has",
    "had",
    "with",
    "for",
    "to",
    "in",
    "on",
    "at",
    "and",
    "or",
    "how",
    "what",
    "when",
    "where",
    "why",
    "which",
    "would",
    "could",
    "can",
    "will",
    "please",
    "tell",
    "describe",
}


# ============================================================
# Result object
# ============================================================

@dataclass(slots=True)
class HybridSearchResult:
    canonical: str
    question: str
    answer: Any

    semantic_score: float
    keyword_score: float
    entity_score: float
    metadata_score: float
    final_score: float

    direct_match: bool
    entity_mismatch: bool

    entry: dict[str, Any]


# ============================================================
# Normalization
# ============================================================

def normalize_text(text: str) -> str:
    """
    Normalize text while preserving important technology names
    such as C++, .NET, etc.
    """

    if not text:
        return ""

    text = str(text).lower().strip()

    # Unicode punctuation normalization.
    text = text.replace("–", "-")
    text = text.replace("—", "-")
    text = text.replace("’", "'")

    # Common spelling mistakes seen in job forms.
    for source, target in SPELLING_ALIASES.items():
        text = re.sub(
            rf"(?<!\w){re.escape(source)}(?!\w)",
            target,
            text,
        )

    # Normalize technology aliases.
    #
    # Longest first so:
    #
    # "c plus plus"
    #
    # gets normalized before "c".
    for source, target in sorted(
        TECH_ALIASES.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    ):
        text = re.sub(
            rf"(?<!\w){re.escape(source)}(?!\w)",
            target,
            text,
        )

    # Collapse whitespace.
    text = re.sub(r"\s+", " ", text)

    return text


# ============================================================
# Tokenization
# ============================================================

def tokenize(text: str) -> set[str]:
    """
    Convert text into useful lexical tokens.

    Special technology tokens are preserved through normalization.
    """

    text = normalize_text(text)

    if not text:
        return set()

    tokens = re.findall(
        r"[a-zA-Z0-9]+(?:[+#.]*)",
        text,
    )

    return {
        token
        for token in tokens
        if token not in STOP_WORDS
    }


# ============================================================
# Entity extraction
# ============================================================

def extract_entities(text: str) -> set[str]:
    """
    Extract known technology/domain entities.

    Example:

        "How many years of C++ experience?"

    -> {"c++"}
    """

    normalized = normalize_text(text)

    if not normalized:
        return set()

    entities: set[str] = set()

    # Check canonical values rather than aliases because
    # normalize_text() already converts aliases.
    canonical_entities = set(
        TECH_ALIASES.values()
    )

    for entity in canonical_entities:

        pattern = (
            rf"(?<!\w)"
            rf"{re.escape(entity)}"
            rf"(?!\w)"
        )

        if re.search(pattern, normalized):
            entities.add(entity)

    return entities


# ============================================================
# Candidate text
# ============================================================

def build_search_text(
    entry: dict[str, Any],
) -> str:
    """
    Construct the searchable representation of a knowledge entry.

    This is deliberately richer than just the question.
    """

    parts: list[str] = []

    canonical = entry.get(
        "canonical",
        "",
    )

    question = entry.get(
        "question",
        "",
    )

    semantic_terms = entry.get(
        "semantic_terms",
        [],
    )

    category = entry.get(
        "category",
        "",
    )

    metadata = entry.get(
        "metadata",
        {},
    )

    parts.append(str(canonical))
    parts.append(str(question))

    if isinstance(semantic_terms, list):
        parts.extend(
            str(term)
            for term in semantic_terms
        )

    if category:
        parts.append(str(category))

    if isinstance(metadata, dict):
        for key, value in metadata.items():

            parts.append(str(key))

            if value is not None:
                parts.append(str(value))

    return " ".join(parts)


# ============================================================
# Keyword score
# ============================================================

def calculate_keyword_score(
    query: str,
    entry: dict[str, Any],
) -> float:

    query_tokens = tokenize(query)

    if not query_tokens:
        return 0.0

    candidate_text = build_search_text(
        entry
    )

    candidate_tokens = tokenize(
        candidate_text
    )

    if not candidate_tokens:
        return 0.0

    overlap = (
        query_tokens
        & candidate_tokens
    )

    return min(
        1.0,
        len(overlap)
        / len(query_tokens),
    )


# ============================================================
# Semantic-term score
# ============================================================

def calculate_semantic_term_score(
    query: str,
    entry: dict[str, Any],
) -> float:

    semantic_terms = entry.get(
        "semantic_terms",
        [],
    )

    if not isinstance(
        semantic_terms,
        list,
    ):
        return 0.0

    if not semantic_terms:
        return 0.0

    query_normalized = normalize_text(
        query
    )

    if not query_normalized:
        return 0.0

    best = 0.0

    query_tokens = tokenize(
        query_normalized
    )

    for term in semantic_terms:

        term_normalized = normalize_text(
            str(term)
        )

        if not term_normalized:
            continue

        # Exact phrase match is extremely strong.
        if term_normalized in query_normalized:
            best = max(
                best,
                1.0,
            )
            continue

        term_tokens = tokenize(
            term_normalized
        )

        if not term_tokens:
            continue

        overlap = (
            query_tokens
            & term_tokens
        )

        score = (
            len(overlap)
            / len(term_tokens)
        )

        best = max(
            best,
            min(1.0, score),
        )

    return best


# ============================================================
# Entity score
# ============================================================

def calculate_entity_score(
    query: str,
    entry: dict[str, Any],
) -> tuple[float, bool, bool]:

    query_entities = extract_entities(
        query
    )

    if not query_entities:
        # No entity means entity matching should
        # neither help nor hurt.
        return 0.5, False, False

    candidate_text = build_search_text(
        entry
    )

    candidate_entities = extract_entities(
        candidate_text
    )

    if not candidate_entities:
        return 0.0, False, True

    matched = (
        query_entities
        & candidate_entities
    )

    if matched == query_entities:
        return 1.0, True, False

    if matched:
        return 0.5, False, False

    return 0.0, False, True


# ============================================================
# Direct canonical/entity matching
# ============================================================

def is_direct_match(
    query: str,
    entry: dict[str, Any],
) -> bool:

    normalized_query = normalize_text(
        query
    )

    canonical = normalize_text(
        str(
            entry.get(
                "canonical",
                "",
            )
        )
    )

    if canonical and canonical in normalized_query:
        return True

    query_entities = extract_entities(
        query
    )

    if not query_entities:
        return False

    candidate_entities = extract_entities(
        build_search_text(entry)
    )

    return bool(
        query_entities
        & candidate_entities
    )


# ============================================================
# Metadata score
# ============================================================

def calculate_metadata_score(
    query: str,
    entry: dict[str, Any],
) -> float:

    """
    Lightweight metadata matching.

    Supports optional:

        entry["metadata"] = {
            "category": "...",
            "domain": "...",
            "entity": "...",
            "question_type": "..."
        }

    We intentionally keep this conservative.
    """

    metadata = entry.get(
        "metadata",
        {},
    )

    if not isinstance(
        metadata,
        dict,
    ):
        return 0.0

    if not metadata:
        return 0.0

    query_normalized = normalize_text(
        query
    )

    score = 0.0
    checks = 0

    for key, value in metadata.items():

        if value is None:
            continue

        checks += 1

        value_normalized = normalize_text(
            str(value)
        )

        if (
            value_normalized
            and value_normalized
            in query_normalized
        ):
            score += 1.0

    if checks == 0:
        return 0.0

    return min(
        1.0,
        score / checks,
    )


# ============================================================
# Final hybrid score
# ============================================================

def calculate_hybrid_score(
    query: str,
    entry: dict[str, Any],
    semantic_score: float,
) -> tuple[
    float,
    float,
    float,
    float,
    float,
    bool,
    bool,
]:

    keyword = calculate_keyword_score(
        query,
        entry,
    )

    semantic_terms = (
        calculate_semantic_term_score(
            query,
            entry,
        )
    )

    entity, direct_entity, entity_mismatch = (
        calculate_entity_score(
            query,
            entry,
        )
    )

    metadata = calculate_metadata_score(
        query,
        entry,
    )

    direct = is_direct_match(
        query,
        entry,
    )

    # --------------------------------------------------------
    # Base hybrid score
    # --------------------------------------------------------

    final = (
        0.30 * semantic_score
        + 0.20 * keyword
        + 0.20 * semantic_terms
        + 0.20 * entity
        + 0.10 * metadata
    )

    # --------------------------------------------------------
    # Direct entity/canonical boost
    # --------------------------------------------------------

    if direct:
        final += 0.20

    # --------------------------------------------------------
    # Entity mismatch penalty
    #
    # If question explicitly mentions Python, a candidate
    # about Django should not win merely because its sentence
    # embedding happens to be similar.
    # --------------------------------------------------------

    if entity_mismatch:
        final *= 0.45

    final = max(
        0.0,
        min(1.0, final),
    )

    return (
        final,
        keyword,
        semantic_terms,
        entity,
        metadata,
        direct,
        entity_mismatch,
    )


# ============================================================
# Hybrid Search
# ============================================================

class HybridSearch:
    """
    Hybrid lexical + semantic retriever.

    `entries` should contain the knowledge entries.

    `semantic_search` must be a callable:

        semantic_search(query, top_k)

    returning:

        [
            {
                "canonical": "...",
                "similarity": 0.82
            }
        ]
    """

    def __init__(
        self,
        entries: list[dict[str, Any]],
        semantic_search,
    ) -> None:

        self.entries = entries

        self.by_canonical = {
            str(
                entry.get(
                    "canonical",
                    "",
                )
            ): entry
            for entry in entries
            if entry.get("canonical")
        }

        self.semantic_search = (
            semantic_search
        )

    # --------------------------------------------------------
    # Keyword candidates
    # --------------------------------------------------------

    def _keyword_candidates(
        self,
        query: str,
        limit: int = 20,
    ) -> list[tuple[str, float]]:

        scored: list[
            tuple[str, float]
        ] = []

        for entry in self.entries:

            canonical = entry.get(
                "canonical"
            )

            if not canonical:
                continue

            keyword = (
                calculate_keyword_score(
                    query,
                    entry,
                )
            )

            semantic_terms = (
                calculate_semantic_term_score(
                    query,
                    entry,
                )
            )

            entity, _, mismatch = (
                calculate_entity_score(
                    query,
                    entry,
                )
            )

            # Lexical retrieval score.
            score = (
                0.35 * keyword
                + 0.35 * semantic_terms
                + 0.30 * entity
            )

            if mismatch:
                score *= 0.5

            if score > 0:
                scored.append(
                    (
                        str(canonical),
                        score,
                    )
                )

        scored.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        return scored[:limit]

    # --------------------------------------------------------
    # Search
    # --------------------------------------------------------

    def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        semantic_top_k: int = 20,
        keyword_top_k: int = 20,
    ) -> list[HybridSearchResult]:

        # ----------------------------------------------------
        # Semantic candidates
        # ----------------------------------------------------

        semantic_results = (
            self.semantic_search(
                query,
                semantic_top_k,
            )
        )

        semantic_by_canonical: dict[
            str,
            float,
        ] = {}

        for result in semantic_results:

            canonical = result.get(
                "canonical"
            )

            if not canonical:
                continue

            similarity = float(
                result.get(
                    "similarity",
                    0.0,
                )
            )

            semantic_by_canonical[
                str(canonical)
            ] = similarity

        # ----------------------------------------------------
        # Keyword candidates
        # ----------------------------------------------------

        keyword_results = (
            self._keyword_candidates(
                query,
                keyword_top_k,
            )
        )

        # ----------------------------------------------------
        # Union candidate set
        # ----------------------------------------------------

        candidate_ids = set(
            semantic_by_canonical
        )

        candidate_ids.update(
            canonical
            for canonical, _ in keyword_results
        )

        # ----------------------------------------------------
        # Rerank
        # ----------------------------------------------------

        ranked: list[
            HybridSearchResult
        ] = []

        for canonical in candidate_ids:

            entry = self.by_canonical.get(
                canonical
            )

            if entry is None:
                continue

            semantic_score = (
                semantic_by_canonical.get(
                    canonical,
                    0.0,
                )
            )

            (
                final_score,
                keyword_score_value,
                semantic_term_score,
                entity_score_value,
                metadata_score,
                direct,
                entity_mismatch,
            ) = calculate_hybrid_score(
                query,
                entry,
                semantic_score,
            )

            ranked.append(
                HybridSearchResult(
                    canonical=canonical,
                    question=str(
                        entry.get(
                            "question",
                            "",
                        )
                    ),
                    answer=entry.get(
                        "answer"
                    ),
                    semantic_score=semantic_score,
                    keyword_score=(
                        keyword_score_value
                    ),
                    entity_score=(
                        entity_score_value
                    ),
                    metadata_score=(
                        metadata_score
                    ),
                    final_score=final_score,
                    direct_match=direct,
                    entity_mismatch=(
                        entity_mismatch
                    ),
                    entry=entry,
                )
            )

        ranked.sort(
            key=lambda result: (
                result.final_score,
                result.entity_score,
                result.semantic_score,
            ),
            reverse=True,
        )

        return ranked[:top_k]