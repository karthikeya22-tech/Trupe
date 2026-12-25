
import re


def extract_facts(message: str) -> dict:
    facts = {}

    patterns = {
        "name": r"\bmy name is ([A-Za-z]+(?:\s+[A-Za-z]+)*)",
        "learning": r"\bi am learning ([^.!?\n]+)",
        "career_goal": r"\bmy goal is to become (?:an? )?([^.!?\n]+)",
        "preference": r"\bi prefer ([^.!?\n]+)"
    }

    for key, pattern in patterns.items():
        match = re.search(
            pattern,
            message,
            re.IGNORECASE
        )

        if match:
            facts[key] = match.group(1).strip()

    return facts
