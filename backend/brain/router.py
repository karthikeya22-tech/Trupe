
VALID_ROUTES = {
    "question": "llm",
    "personal_information": "memory",
    "memory_view": "memory",
    "memory_delete": "memory",
    "system_command": "tools",
    "task_request": "task"
}


def route_intent(intent: str) -> str:
    """
    Routes detected user intents to the appropriate TRUPE module.
    """

    if not isinstance(intent, str):
        return "llm"

    normalized_intent = intent.strip().lower()

    return VALID_ROUTES.get(normalized_intent, "llm")
