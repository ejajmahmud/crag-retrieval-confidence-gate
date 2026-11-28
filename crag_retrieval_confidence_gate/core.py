"""Grades retrieved RAG chunks and routes CORRECT, AMBIGUOUS, or INCORRECT."""
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Tuple


_WORD_RE = re.compile(r"[a-zA-Z0-9_.\-]+")
_STOPWORDS = frozenset({"the", "is", "are", "a", "an", "of", "to", "in", "for", "with", "on", "how", "what", "why", "and", "or"})


class CragAction(str, Enum):
    CORRECT = "correct"
    AMBIGUOUS = "ambiguous"
    INCORRECT = "incorrect"


@dataclass
class CragDecision:
    action: CragAction
    top_score: float
    kept_chunks: List[str]
    dropped_chunks: List[str]
    rewritten_query: str
    chunk_scores: List[Tuple[int, float]] = field(default_factory=list)


class CragConfidenceGate:
    """Deterministic Corrective RAG grader with query-rewrite fallback."""

    def __init__(self, correct_threshold: float = 0.60, incorrect_threshold: float = 0.25):
        self.correct_threshold = correct_threshold
        self.incorrect_threshold = incorrect_threshold

    @staticmethod
    def _key_terms(text: str) -> List[str]:
        return [w.lower() for w in _WORD_RE.findall(text) if w.lower() not in _STOPWORDS and len(w) > 1]

    def score_chunk(self, query: str, chunk: str) -> float:
        q_terms = self._key_terms(query)
        if not q_terms:
            return 0.0
        c_terms = set(self._key_terms(chunk))
        hits = sum(1 for t in q_terms if t in c_terms)
        coverage = hits / len(q_terms)
        # Boost exact uppercase/numeric entities (versions, RFCs, acronyms)
        entities = [w for w in _WORD_RE.findall(query) if any(ch.isdigit() or ch.isupper() for ch in w)]
        if entities:
            ent_hits = sum(1 for e in entities if e.lower() in c_terms)
            ent_ratio = ent_hits / len(entities)
            score = 0.65 * coverage + 0.35 * ent_ratio
        else:
            score = coverage
        return round(min(1.0, score), 4)

    def rewrite_query(self, query: str) -> str:
        terms = self._key_terms(query)
        deduped = list(dict.fromkeys(terms))
        return " ".join(deduped)

    def evaluate(self, query: str, chunks: List[str]) -> CragDecision:
        scored = [(idx, self.score_chunk(query, ch)) for idx, ch in enumerate(chunks)]
        top_score = max((s for _, s in scored), default=0.0)

        kept: List[str] = []
        dropped: List[str] = []
        for idx, sc in scored:
            if sc >= self.incorrect_threshold:
                kept.append(chunks[idx])
            else:
                dropped.append(chunks[idx])

        if top_score >= self.correct_threshold:
            action = CragAction.CORRECT
        elif top_score >= self.incorrect_threshold:
            action = CragAction.AMBIGUOUS
        else:
            action = CragAction.INCORRECT
            kept = []
            dropped = list(chunks)

        return CragDecision(
            action=action,
            top_score=top_score,
            kept_chunks=kept,
            dropped_chunks=dropped,
            rewritten_query=self.rewrite_query(query),
            chunk_scores=scored,
        )
