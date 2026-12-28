"""Deterministic relevance ranking for personal memories."""

from datetime import datetime
from typing import Iterable


KEY_ALIASES = {
    "favorite_programming_language": (
        "favourite", "favorite", "language", "programming",
        "coding", "programming language",
    ),
    "backend_language": (
        "backend", "back-end", "server", "language",
    ),
    "career_goal": (
        "career", "goal", "aspire", "aim", "engineer",
        "profession", "job",
    ),
    "education": (
        "study", "studying", "student", "education",
        "course", "degree", "college", "university",
    ),
    "name": ("name", "called"),
    "preference": (
        "prefer", "preference", "like", "favorite",
        "favourite", "likes",
    ),
    "technical_skill": (
        "skill", "skills", "know", "proficient",
        "experienced", "able",
    ),
    "learning": (
        "learn", "learning", "study", "studying",
    ),
    "long_term_goal": (
        "future", "long term", "long-term", "plan",
        "goal", "want",
    ),
}

CATEGORY_ALIASES = {
    "profile": ("name", "profile", "personal"),
    "preference": (
        "prefer", "preference", "favorite", "favourite",
        "like", "likes",
    ),
    "career": (
        "career", "goal", "job", "profession",
        "engineer", "work",
    ),
    "education": (
        "study", "education", "student", "course",
        "degree", "college", "university",
    ),
    "skills": (
        "skill", "skills", "know", "proficient",
        "experienced", "able",
    ),
    "learning": (
        "learn", "learning", "study", "studying",
    ),
    "long_term_goal": (
        "future", "long term", "long-term", "plan", "goal",
    ),
}

INTENT_CATEGORY_ALIASES = {
    "career": ("career", "goal", "profession", "job", "engineer"),
    "education": ("study", "education", "student", "course", "degree"),
    "preference": ("prefer", "preference", "favorite", "favourite", "like"),
    "profile": ("name", "called", "personal"),
    "skills": ("skill", "skills", "know", "proficient", "experienced"),
}


def normalize_terms(text: str) -> set[str]:
    """Normalize text into searchable alphanumeric terms."""
    if not isinstance(text, str):
        return set()

    import re

    terms = set(re.findall(r"[a-z0-9]+", text.lower()))
    return {term for term in terms if len(term) > 2}


def _parse_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.strip())
    except ValueError:
        for date_format in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(value.strip(), date_format)
            except ValueError:
                continue
    return None


def _recency_score(updated_at: object, now: datetime | None = None) -> float:
    timestamp = _parse_timestamp(updated_at)
    if timestamp is None:
        return 0.0

    current = now or datetime.now()
    try:
        age_days = max(0.0, (current - timestamp).total_seconds() / 86400)
    except TypeError:
        return 0.0
    return max(0.0, 2.0 * (1.0 - min(age_days / 365.0, 1.0)))


def score_memory(
    query: str,
    memory: dict,
    now: datetime | None = None,
) -> float:
    """Return a deterministic relevance score for one memory."""
    query_lower = query.lower()
    query_terms = normalize_terms(query)

    category = str(memory.get("category", "")).lower()
    key = str(memory.get("key", "")).lower()
    value = str(memory.get("value", "")).lower()
    haystack = " ".join((category, key.replace("_", " "), value))
    haystack_terms = normalize_terms(haystack)

    exact_overlap = query_terms.intersection(haystack_terms)
    score = float(len(exact_overlap) * 4)

    for alias in KEY_ALIASES.get(key, ()) + CATEGORY_ALIASES.get(category, ()):
        alias_terms = normalize_terms(alias)
        if alias_terms and alias_terms.issubset(query_terms):
            score += 3.0
        elif alias in query_lower:
            score += 3.0

    if exact_overlap:
        key_terms = normalize_terms(key.replace("_", " "))
        if key_terms.intersection(query_terms):
            score += 2.0

    intent_terms = set()
    for intent_category, aliases in INTENT_CATEGORY_ALIASES.items():
        if intent_category == category:
            intent_terms = normalize_terms(" ".join(aliases))
            break
    if intent_terms.intersection(query_terms):
        score += 5.0

    has_relevance_signal = bool(exact_overlap or score > 0)
    if not has_relevance_signal:
        return 0.0

    try:
        confidence = float(memory.get("confidence", 0.0))
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = min(1.0, max(0.0, confidence))
    score += confidence * 3.0

    score += _recency_score(memory.get("updated_at"), now)
    return round(score, 4)


def rank_memories(
    query: str,
    memories: Iterable[dict],
    limit: int | None = None,
    min_score: float = 1.0,
    now: datetime | None = None,
) -> list[dict]:
    """Rank and filter memories, returning copies with relevance_score."""
    if not isinstance(query, str) or not query.strip():
        return []
    if limit is not None:
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("limit must be a positive integer.")

    ranked: list[dict] = []
    for memory in memories:
        if not isinstance(memory, dict):
            continue
        relevance_score = score_memory(query, memory, now)
        if relevance_score < min_score:
            continue
        ranked.append({
            **memory,
            "relevance_score": relevance_score,
        })

    ranked.sort(
        key=lambda item: (
            item["relevance_score"],
            float(item.get("confidence", 0.0)),
            str(item.get("updated_at") or ""),
            int(item.get("memory_id") or 0),
        ),
        reverse=True,
    )

    if limit is not None:
        return ranked[:limit]
    return ranked
