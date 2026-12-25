
import re


def detect_intent(message: str) -> str:
    text = message.lower().strip()
    text = re.sub(r"\s+", " ", text)

    # 1. Memory viewing
    memory_view_patterns = [
        r"what do you remember about me",
        r"what do you know about me",
        r"show (me )?(my )?(memory|memories|profile)",
        r"view (my )?(memory|profile)",
        r"tell me what you remember",
        r"list my saved information"
    ]

    if any(re.search(pattern, text) for pattern in memory_view_patterns):
        return "memory_view"

    # 2. Memory deletion
    memory_delete_patterns = [
        r"forget (my )?(name|learning interest|career goal|preference)",
        r"delete (my )?(name|learning interest|career goal|preference)",
        r"remove (my )?(name|learning interest|career goal|preference)",
        r"forget everything about me",
        r"delete all my memories",
        r"clear (my )?(memory|memories|profile)"
    ]

    if any(re.search(pattern, text) for pattern in memory_delete_patterns):
        return "memory_delete"

    # 3. Personal information
    personal_info_patterns = [
        r"\bmy name is\b",
        r"\bi am learning\b",
        r"\bi'm learning\b",
        r"\bmy goal is to become\b",
        r"\bi want to become\b",
        r"\bi prefer\b",
        r"\bmy preference is\b"
    ]

    if any(re.search(pattern, text) for pattern in personal_info_patterns):
        return "personal_information"

    # 4. System commands
    system_command_patterns = [
        r"^(?:(?:please|can you|could you|would you|will you)\s+)*(?:please\s+)?(open|launch|start|run|close)\b"
    ]

    if any(re.search(pattern, text) for pattern in system_command_patterns):
        return "system_command"

    # 5. Task requests
    task_request_patterns = [
        r"\bhelp me (build|create|develop|design|implement)\b",
        r"\b(create|build|develop|design|implement)\s+(?:(?:a|an|the)\s+)?(?:[\w-]+\s+){0,4}(project|application|app|website|system|program|tool|chatbot|model|dashboard|platform)\b",
        r"\bwrite (some )?code\b",
        r"\bmake (me )?(a )?(plan|schedule)\b",
        r"\bcreate (me )?(a )?(plan|schedule)\b",
        r"\bschedule\b",
        r"\bautomate\b"
    ]

    if any(re.search(pattern, text) for pattern in task_request_patterns):
        return "task_request"

    # 6. Default intent
    return "question"
