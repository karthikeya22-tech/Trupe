"""Shared personal-memory context assembly for TRUPE prompts."""

from pathlib import Path

from backend.memory.personal_memory import (
    list_memories,
)
from backend.memory.relevance import rank_memories


DEFAULT_MEMORY_LIMIT = 8
DEFAULT_CONTEXT_BUDGET = 1600


def build_memory_context(
    query: str,
    limit: int = DEFAULT_MEMORY_LIMIT,
    context_budget: int = DEFAULT_CONTEXT_BUDGET,
    db_path: Path | str | None = None,
) -> dict:
    """Retrieve, rank, and format memories within a character budget."""
    if not isinstance(query, str) or not query.strip():
        return _empty_context(context_budget)
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError("limit must be a positive integer.")
    if (
        not isinstance(context_budget, int)
        or isinstance(context_budget, bool)
        or context_budget < 1
    ):
        raise ValueError("context_budget must be a positive integer.")

    ranked = rank_memories(
        query=query,
        memories=list_memories(db_path=db_path),
        limit=None,
    )

    selected: list[dict] = []
    lines: list[str] = []
    budget_used = 0

    for memory in ranked:
        if len(selected) >= limit:
            break
        line = (
            f"- {memory['category']}/{memory['key']}: "
            f"{memory['value']} "
            f"(confidence {float(memory['confidence']):.2f})"
        )
        if lines:
            line_cost = len(line) + 1
        else:
            line_cost = len(line)
        if budget_used + line_cost > context_budget:
            continue

        lines.append(line)
        budget_used += line_cost
        selected.append(memory)

    text = "\n".join(lines)
    return {
        "text": text,
        "memories": selected,
        "count": len(selected),
        "budget_used": budget_used,
        "budget_limit": context_budget,
    }


def _empty_context(context_budget: int) -> dict:
    return {
        "text": "",
        "memories": [],
        "count": 0,
        "budget_used": 0,
        "budget_limit": context_budget,
    }
