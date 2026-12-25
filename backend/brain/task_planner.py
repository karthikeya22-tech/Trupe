
import re

from backend.brain.intent import detect_intent


def create_task_plan(message: str) -> dict:
    """
    Converts a user request into an ordered sequence of tasks.
    """

    if not isinstance(message, str):
        raise TypeError("Task request must be a string.")

    text = message.strip()

    if not text:
        return {
            "original_request": message,
            "total_steps": 0,
            "steps": []
        }

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text)

    # Split sequential instructions.
    # 'and' is only treated as a separator when followed by
    # another recognizable system command.
    separator_pattern = (
        r"\s+and then\s+"
        r"|\s+then\s+"
        r"|\s+and\s+(?=(?:please\s+)?"
        r"(?:can you\s+|could you\s+|would you\s+)?"
        r"(?:open|launch|start|run|close)\b)"
    )

    parts = re.split(separator_pattern, text, flags=re.IGNORECASE)

    steps = []

    for part in parts:
        command = part.strip(" .,!?\t")

        if not command:
            continue

        intent = detect_intent(command)

        steps.append({
            "step": len(steps) + 1,
            "instruction": command,
            "intent": intent
        })

    return {
        "original_request": message,
        "total_steps": len(steps),
        "steps": steps
    }
