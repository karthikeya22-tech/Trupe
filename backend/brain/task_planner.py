
from backend.brain.intent import detect_intent


def create_task_plan(message: str) -> dict:
    text = message.lower().strip()

    # Split simple sequential commands
    separators = [
        " and then ",
        " then ",
        " and "
    ]

    parts = [text]

    for separator in separators:
        new_parts = []

        for part in parts:
            new_parts.extend(part.split(separator))

        parts = new_parts

    steps = []

    for part in parts:
        command = part.strip()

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
