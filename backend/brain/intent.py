
def detect_intent(message: str) -> str:
    text = message.lower().strip()

    # Memory-related intents
    if any(phrase in text for phrase in [
        "what do you remember about me",
        "show my memory",
        "show what you know about me",
        "view my profile"
    ]):
        return "memory_view"

    if any(phrase in text for phrase in [
        "forget my name",
        "forget my learning interest",
        "forget my career goal",
        "forget my preference",
        "forget everything about me",
        "delete all my memories",
        "clear my memory"
    ]):
        return "memory_delete"

    # Personal information
    if any(phrase in text for phrase in [
        "my name is",
        "i am learning",
        "my goal is to become",
        "i prefer"
    ]):
        return "personal_information"

    # System commands
    if any(phrase in text for phrase in [
        "open ",
        "close ",
        "launch "
    ]):
        return "system_command"

    # Task requests
    if any(phrase in text for phrase in [
        "help me build",
        "create a project",
        "write code",
        "make a plan",
        "schedule"
    ]):
        return "task_request"

    # Default intent
    return "question"
