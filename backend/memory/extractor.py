
import re


_VALUE_END = r"([^.!?\n]+)"


def extract_memory_candidates(message: str) -> list[dict]:
    """Extract explicit, persistent user facts from a single message."""
    if not isinstance(message, str) or not message.strip():
        return []

    text = message.strip()
    candidates: list[dict] = []

    patterns = [
        (
            "profile",
            "name",
            rf"\b(?:my name is|i am called|call me)\s+{_VALUE_END}",
            0.99,
        ),
        (
            "preference",
            "favorite_programming_language",
            r"\bi now prefer\s+([A-Za-z][A-Za-z0-9+#.]*)"
            r"(?:\s+over\s+[^.!?\n]+)?",
            0.96,
        ),
        (
            "education",
            "education",
            rf"\b(?:i am (?:a |an )?|i study |i am studying )"
            rf"([^.!?\n]+(?:student|engineering|science|computer science|course|degree)[^.!?\n]*)",
            0.95,
        ),
        (
            "career",
            "career_goal",
            rf"\b(?:i want to become|my goal is to become|i am aiming to become|"
            rf"i aim to become|my career goal is)\s+(?:an?\s+)?{_VALUE_END}",
            0.96,
        ),
        (
            "preference",
            "favorite_programming_language",
            rf"\b(?:my )?(?:favourite|favorite) (?:programming )?language is\s+"
            rf"{_VALUE_END}",
            0.95,
        ),
        (
            "preference",
            "backend_language",
            rf"\bi (?:prefer|like)\s+([A-Za-z][A-Za-z0-9+#.]*)"
            rf"(?:\s+for\s+(?:backend|back-end)\s+development)?",
            0.92,
        ),
        (
            "preference",
            "preference",
            rf"\bi (?:prefer|strongly prefer)\s+{_VALUE_END}",
            0.90,
        ),
        (
            "skills",
            "technical_skill",
            rf"\b(?:i know|i am skilled in|i am proficient in|i can use)\s+"
            rf"{_VALUE_END}",
            0.90,
        ),
        (
            "education",
            "learning",
            rf"\bi am learning\s+{_VALUE_END}",
            0.88,
        ),
        (
            "long_term_goal",
            "long_term_goal",
            rf"\b(?:i want to|i plan to)\s+{_VALUE_END}",
            0.82,
        ),
    ]

    seen: set[tuple[str, str]] = set()
    for category, key, pattern, confidence in patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            value = _clean_value(match.group(1))
            if not value:
                continue
            identity = (category, key)
            if identity in seen:
                continue
            seen.add(identity)
            candidates.append({
                "category": category,
                "key": key,
                "value": value,
                "confidence": confidence,
            })

    keys = {
        candidate["key"]
        for candidate in candidates
    }
    if (
        "favorite_programming_language" in keys
        or "backend_language" in keys
    ):
        candidates = [
            candidate
            for candidate in candidates
            if candidate["key"] != "preference"
        ]

    return candidates


def extract_facts(message: str) -> dict:
    """Backward-compatible key/value view of extracted facts."""
    facts: dict[str, str] = {}
    legacy_keys = {
        ("profile", "name"): "name",
        ("education", "education"): "education",
        ("career", "career_goal"): "career_goal",
        ("preference", "favorite_programming_language"):
            "favorite_language",
        ("preference", "backend_language"): "preference",
        ("preference", "preference"): "preference",
        ("skills", "technical_skill"): "technical_skill",
        ("education", "learning"): "learning",
    }

    for candidate in extract_memory_candidates(message):
        legacy_key = legacy_keys.get(
            (candidate["category"], candidate["key"])
        )
        if legacy_key:
            facts[legacy_key] = candidate["value"]

    return facts


def _clean_value(value: str) -> str:
    value = re.sub(r"\s+", " ", value).strip(" \t,-")
    value = re.split(r"\b(?:and|but)\b", value, maxsplit=1,
                     flags=re.IGNORECASE)[0].strip()
    if len(value) > 120:
        value = value[:120].rstrip()
    return value
