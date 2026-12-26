
from backend.brain.dependency_planner import create_dependency_plan


async def create_context_aware_plan(
    message: str,
    conversation_history: list
) -> dict:
    """
    Generate a dependency-aware plan using previous
    conversation messages to understand the current request.

    This module only creates plans. It does not execute tasks.
    """

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Task request cannot be empty.")

    if not isinstance(conversation_history, list):
        raise ValueError("Conversation history must be a list.")

    # Keep the most recent conversation messages.
    recent_history = conversation_history[-10:]

    context_lines = []

    for item in recent_history:

        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        if role not in {"user", "assistant"}:
            continue

        if not isinstance(content, str) or not content.strip():
            continue

        context_lines.append(
            f"{role.title()}: {content.strip()}"
        )

    # Build a context-aware request.
    if context_lines:
        contextualized_request = (
            "Previous conversation:\n"
            + "\n".join(context_lines)
            + "\n\nCurrent user request:\n"
            + message.strip()
        )
    else:
        contextualized_request = message.strip()

    # Generate a dependency-aware plan.
    plan = await create_dependency_plan(
        contextualized_request
    )

    # Preserve the actual current user request in the result.
    plan["original_request"] = message.strip()

    return plan
