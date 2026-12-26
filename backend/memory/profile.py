
"""Backward-compatible profile helpers built on personal memory storage."""

from backend.memory.personal_memory import (
    clear_memories,
    delete_memory,
    initialize_personal_memory,
    list_memories,
    add_memory,
)


LEGACY_KEY_CATEGORIES = {
    "name": "profile",
    "education": "education",
    "learning": "education",
    "career_goal": "career",
    "favorite_language": "preference",
    "preference": "preference",
    "technical_skill": "skills",
}


def initialize_profile():
    initialize_personal_memory()


def save_fact(key: str, value: str):
    category = LEGACY_KEY_CATEGORIES.get(key.strip().lower(), "profile")
    add_memory(category, key, value, confidence=0.95)


def get_profile():
    profile = {}
    for memory in list_memories():
        profile[memory["key"]] = memory["value"]
    return profile


def delete_fact(key: str):
    normalized = key.strip().lower().replace(" ", "_")
    for memory in list_memories():
        if memory["key"] == normalized:
            return delete_memory(memory["memory_id"])
    return False


def clear_profile():
    clear_memories()
