
"""
TRUPE V3 - Task Safety Classifier

Classifies tasks before execution.
Does not execute tasks or grant permissions.
"""


HIGH_RISK_KEYWORDS = {
    "delete",
    "remove",
    "erase",
    "format",
    "uninstall",
    "shutdown",
    "restart",
    "purchase",
    "buy",
    "transfer money",
    "send email",
    "send message",
    "submit application",
    "install software",
    "modify registry"
}

MEDIUM_RISK_KEYWORDS = {
    "download",
    "upload",
    "edit file",
    "move file",
    "rename file",
    "change settings",
    "create file",
    "create folder"
}

LOW_RISK_ACTIONS = {
    "open_application",
    "research",
    "planning",
    "general_task",
    "documentation",
    "summarization"
}


def classify_task(task: dict) -> dict:
    """
    Classify a task based on its action and description.

    Returns:
        risk_level: low, medium, or high
        requires_confirmation: bool
        reason: explanation
    """

    if not isinstance(task, dict):
        raise ValueError("Task must be a dictionary.")

    action = task.get("action")
    description = task.get("description", "")

    if not isinstance(action, str) or not action.strip():
        raise ValueError("Task action must be a non-empty string.")

    if not isinstance(description, str):
        raise ValueError("Task description must be a string.")

    action = action.strip().lower()
    text = f"{action} {description}".lower()

    # High-risk operations always require approval.
    for keyword in HIGH_RISK_KEYWORDS:
        if keyword in text:
            return {
                "risk_level": "high",
                "requires_confirmation": True,
                "reason": f"Potentially sensitive operation: {keyword}"
            }

    # Medium-risk operations require approval.
    for keyword in MEDIUM_RISK_KEYWORDS:
        if keyword in text:
            return {
                "risk_level": "medium",
                "requires_confirmation": True,
                "reason": f"Operation may modify user data: {keyword}"
            }

    # Only recognized low-risk actions are automatically classified low.
    if action in LOW_RISK_ACTIONS:
        return {
            "risk_level": "low",
            "requires_confirmation": False,
            "reason": "Recognized low-risk task."
        }

    # Unknown actions must not be automatically trusted.
    return {
        "risk_level": "high",
        "requires_confirmation": True,
        "reason": "Unknown action requires user approval."
    }
