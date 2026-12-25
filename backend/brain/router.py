
def route_intent(intent: str) -> str:

    routes = {
        "question": "llm",
        "personal_information": "memory",
        "memory_view": "memory",
        "memory_delete": "memory",
        "system_command": "tools",
        "task_request": "task"
    }

    return routes.get(intent, "llm")
