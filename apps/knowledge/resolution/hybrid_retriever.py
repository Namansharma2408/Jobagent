"""Hybrid BM25 + embedding retrieval with metadata filters and reranking (contract §21).

Supports:
- BM25 keyword search over question/question_metadata
- Embedding-based semantic search
- Metadata filters (context, source, fact_key, answer_mode, technology, field_kind, etc.)
- Scored reranking: combined = w1*embedding + w2*bm25 + w3*metadata_bonus
- Deterministic, reproducible ordering
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

# BM25 constant (Robertson-Spargish approximation)
BM25_K1 = 1.5
BM25_B = 0.75

# Reranking weights
W_EMBEDDING = 0.5
W_BM25 = 0.35
W_METADATA = 0.15

INDEX_PATH = Path("config/semantic_index.json")


class BM25Index:
    """Simple BM25 index for keyword search over questions and metadata."""

    def __init__(self, entries: list[dict], get_text_fn=None):
        self.N = len(entries)  # total documents
        self.doc_freqs: Dict[str, int] = defaultdict(int)  # how many docs contain term
        self.doc_len: Dict[int, int] = {}  # length of each doc (term count)
        self.term_freqs: Dict[int, Dict[str, int]] = defaultdict(  # term freq per doc
            lambda: defaultdict(int)
        )
        self.get_text = get_text_fn or (lambda e: json.dumps(e) if isinstance(e, dict) else str(e))
        self.entries = entries  # store entries for search
        self._build(entries)

    def _build(self, entries: list[dict]) -> None:
        avg_doc_len = 0
        # First pass: compute doc frequencies and doc lengths
        for i, entry in enumerate(entries):
            text = self.get_text(entry)
            terms = self._tokenize(text)
            unique_terms = set(terms)
            for term in unique_terms:
                self.doc_freqs[term] += 1
            self.doc_len[i] = len(terms)
            avg_doc_len += self.doc_len[i]
            for term in terms:
                self.term_freqs[i][term] += 1

        avg_doc_len = avg_doc_len / self.N if self.N > 0 else 0
        self.avg_doc_len = avg_doc_len

    def _tokenize(self, text: str) -> list[str]:
        """Tokenize preserving tech tokens (c++, c#, node.js, e-mail).

        Phase 4 item 29: the old `split() + isalnum` filter silently
        dropped every tech token containing +/#/.-, so skill queries
        never matched on their most distinctive term.
        """
        import re as _re

        lowered = (text or "").lower().replace("-", " ").replace(".", " ")
        return _re.findall(r"[a-z0-9]+[+#]*", lowered)

    def bm25_score(self, doc_idx: int, query_terms: list[str]) -> float:
        """Compute BM25 score for a document given query terms."""
        dl = self.doc_len.get(doc_idx, 0)
        score = 0.0
        for term in query_terms:
            if term not in self.doc_freqs:
                continue
            df = self.doc_freqs[term]
            idf = math.log(
                (self.N - df + 0.5) / (df + 0.5) + 1.0
            )
            tf = self.term_freqs.get(doc_idx, {}).get(term, 0)
            numerator = tf * (BM25_K1 + 1)
            denominator = tf + BM25_K1 * (1 - BM25_B + BM25_B * dl / self.avg_doc_len + 1e-12)
            score += idf * numerator / (denominator + 1e-12)
        return score

    def search(self, query: str, top_k: int = 10) -> list[tuple[float, dict]]:
        """Return top-k (score, entry) pairs sorted by BM25 score."""
        query_terms = self._tokenize(query)
        scored = []
        for i, entry in enumerate(self.entries):
            bm25 = self.bm25_score(i, query_terms)
            if bm25 > 0:
                scored.append((bm25, entry))
        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[:top_k]


class HybridRetriever:
    """Hybrid BM25 + embedding retrieval with metadata filters and reranking."""

    def __init__(self, index_path: Path = INDEX_PATH, top_k: int = 10):
        self.top_k = top_k
        self.index = json.loads(index_path.read_text(encoding="utf-8"))
        self.bm25 = BM25Index(self.index)
        self._embedding_cache: dict[str, list[float]] = {}

    def _embed(self, text: str) -> list[float]:
        """Get embedding for text, with simple cache."""
        if text in self._embedding_cache:
            return self._embedding_cache[text]
        try:
            import requests
            url = "http://127.0.0.1:11434/api/embeddings"
            model = "nomic-embed-text:latest"
            response = requests.post(
                url,
                json={"model": model, "prompt": text},
                timeout=30,
            )
            response.raise_for_status()
            embedding = response.json()["embedding"]
            self._embedding_cache[text] = embedding
            return embedding
        except Exception:
            # Fallback zero vector if Ollama unavailable
            return [0.0] * 768

    def _cosine_similarity(self, a: list[float], b: list[float]) -> float:
        if len(a) != len(b):
            return -1.0
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def _get_text(self, entry: dict) -> str:
        """Extract searchable text from an index entry."""
        parts: list[str] = []
        for key in ("question", "canonical", "answer", "semantic_key", "technology",
                     "category", "field_kind"):
            if key in entry and entry[key]:
                parts.append(f"{key}: {entry[key]}")
        return " | ".join(parts)

    def _metadata_bonus(self, entry: dict, query_terms: list[str], filter_keys: list[str]) -> float:
        """Give a bonus if the entry matches metadata filter keys."""
        bonus = 0.0
        for fk in filter_keys:
            if fk in entry:
                val = str(entry[fk] or "").lower()
                for qt in query_terms:
                    if qt.lower() in val:
                        bonus += 0.05
        return bonus

    def retrieve(
        self,
        question: str,
        *,
        filter_metadata: Optional[dict[str, Any]] = None,
        filter_keys: Optional[list[str]] = None,
        return_count: int = 5,
    ) -> list[dict]:
        """Retrieve top-k entries using hybrid BM25 + embedding + reranking.

        Args:
            question: The user question to search for.
            filter_metadata: Optional dict of {key: value} that entries must match.
            filter_keys: Optional list of metadata keys to check for bonus (e.g.
                "context", "source", "technology", "field_kind").
            return_count: Number of results to return.

        Returns:
            List of entries sorted by hybrid reranking score, highest first.
        """
        query_terms = self._tokenize(question)

        # 1. BM25 retrieval
        bm25_results = self.bm25.search(question, top_k=self.top_k * 2)

        # 2. Embedding retrieval — Phase 4 item 29: when Ollama is
        # down _embed returns a zero vector whose cosine (0.0) passed
        # the old `> -0.5` gate, retrieving EVERY entry ranked by
        # noise. Skip embeddings entirely in that case.
        query_emb = self._embed(question)
        emb_results: list[tuple[float, dict]] = []
        _query_is_zero = not any(query_emb)
        if not _query_is_zero:
            for entry in self.index:
                emb = entry.get("embedding")
                if not emb:
                    continue
                sim = self._cosine_similarity(query_emb, emb)
                if sim > 0.15:  # genuine similarity, not noise
                    emb_results.append((sim, entry))

        # 3. Merge and deduplicate by canonical key
        seen: dict[str, dict] = {}  # canonical -> entry
        for score, entry in bm25_results + emb_results:
            canon = entry.get("canonical") or entry.get("question", "")
            if canon not in seen:
                seen[canon] = entry
                # store combined score components
                entry["_bm25_score"] = entry.get("_bm25_score", 0.0)
                entry["_emb_score"] = score
            else:
                # merge: keep the higher-scoring entry
                existing = seen[canon]
                new_score = score if score > existing.get("_emb_score", 0) else existing.get("_emb_score", 0)
                # keep bm25 from first seen
                if "_bm25_score" not in existing and bm25_results:
                    existing["_bm25_score"] = bm25_results[0][0] if bm25_results else 0

        # 4. Apply metadata filters and compute hybrid scores
        filtered: list[tuple[float, dict]] = []
        for canon, entry in seen.items():
            # Check hard filters (must-match)
            if filter_metadata:
                passes = True
                for fk, fv in filter_metadata.items():
                    if fk not in entry or str(entry[fk] or "").lower() != str(fv).lower():
                        passes = False
                        break
                if not passes:
                    continue

            # Compute hybrid score
            bm25_score_val = entry.get("_bm25_score", 0.0)
            emb_score_val = entry.get("_emb_score", 0.0)

            # Metadata bonus
            mb = self._metadata_bonus(entry, query_terms, filter_keys or [])

            hybrid = (
                W_EMBEDDING * emb_score_val +
                W_BM25 * bm25_score_val +
                W_METADATA * mb
            )

            filtered.append((hybrid, entry))

        # 5. Sort by hybrid score, highest first
        filtered.sort(key=lambda item: item[0], reverse=True)

        # 6. Return top-k, stripping internal _* fields
        results = []
        for score, entry in filtered[:return_count]:
            clean = {k: v for k, v in entry.items() if not k.startswith("_")}
            results.append(clean)

        return results

    def search_with_filters(
        self,
        question: str,
        *,
        context: Optional[str] = None,
        source: Optional[str] = None,
        technology: Optional[str] = None,
        field_kind: Optional[str] = None,
        return_count: int = 5,
    ) -> list[dict]:
        """Convenience method with common metadata filters for question resolution.

        Args:
            question: The user question.
            context: Filter by location/context (e.g. "current_living", "college",
                "permanent_home", "birth").
            source: Filter by source (e.g. "cv", "profile", "application", "knowledge_base").
            technology: Filter by technology (e.g. "python", "react", "docker").
            field_kind: Filter by field kind (e.g. "skill", "education", "employment", "project").
            return_count: Number of results to return.

        Returns:
            List of matching entries sorted by hybrid score.
        """
        filter_metadata: dict[str, Any] = {}
        filter_keys: list[str] = []

        if context:
            filter_metadata["context"] = context
            filter_keys.append("context")
        if source:
            filter_metadata["source"] = source
            filter_keys.append("source")
        if technology:
            filter_metadata["technology"] = technology
            filter_keys.append("technology")
        if field_kind:
            filter_metadata["field_kind"] = field_kind
            filter_keys.append("field_kind")

        return self.retrieve(
            question,
            filter_metadata=filter_metadata,
            filter_keys=filter_keys,
            return_count=return_count,
        )