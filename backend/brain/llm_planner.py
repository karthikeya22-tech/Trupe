
from backend.brain.llm import generate_json_response


# Only these actions are currently permitted.
ALLOWED_ACTIONS = {
    "open_application"
}


# Map application names and aliases to canonical names.
APPLICATION_ALIASES = {
    "notepad": "notepad",
    "calculator": "calculator",
    "calc": "calculator",
    "chrome": "chrome",
    "google chrome": "chrome",
    "file explorer": "file explorer",
    "explorer": "file explorer",
    "command prompt": "command prompt",
    "cmd": "command prompt"
}


async def create_llm_task_plan(message: str) -> dict:
    """
    Generate and validate a structured task plan using an LLM.

    The planner only creates plans. It does not execute actions.
    """

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Task request cannot be empty.")

    system_prompt = """
    You are TRUPE's intelligent task planning engine.

    Convert the user's request into a structured JSON task plan.

    Return ONLY valid JSON using this exact structure:

    {
        "tasks": [
            {
                "step": 1,
                "action": "open_application",
                "target": "chrome",
                "description": "Launch Google Chrome"
            },
            {
                "step": 2,
                "action": "open_application",
                "target": "notepad",
                "description": "Launch Notepad"
            }
        ]
    }

    Rules:
    1. Identify individual tasks in execution order.
    2. Use only the action "open_application".
    3. Supported applications:
       notepad, calculator, chrome, file explorer, command prompt.
    4. Always use the canonical lowercase application name as target.
    5. Never invent an application.
    6. Never create shell commands or executable code.
    7. If the request cannot be represented using supported actions,
       return {"tasks": []}.
    8. Do not execute any action.
    9. Every task must contain step, action, target and description.
    10. Return JSON only. Do not include Markdown or explanations.
    """

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": message.strip()
        }
    ]

    # Generate structured plan.
    plan = await generate_json_response(messages)

    # Validate top-level structure.
    if not isinstance(plan, dict):
        raise ValueError("Invalid task plan format.")

    tasks = plan.get("tasks")

    if not isinstance(tasks, list):
        raise ValueError("Task plan must contain a tasks list.")

    validated_tasks = []

    for index, task in enumerate(tasks, start=1):

        if not isinstance(task, dict):
            raise ValueError("Each task must be a JSON object.")

        action = task.get("action")
        target = task.get("target")
        description = task.get("description", "")

        # Validate action.
        if not isinstance(action, str):
            raise ValueError("Task action must be a string.")

        action = action.strip().lower()

        if action not in ALLOWED_ACTIONS:
            raise ValueError(
                f"Unsupported action: {action}"
            )

        # Validate application target.
        if not isinstance(target, str):
            raise ValueError("Task target must be a string.")

        normalized_target = target.strip().lower()

        if normalized_target not in APPLICATION_ALIASES:
            raise ValueError(
                f"Unsupported application: {target}"
            )

        # Convert aliases to canonical application names.
        normalized_target = APPLICATION_ALIASES[normalized_target]

        # Validate description.
        if not isinstance(description, str):
            raise ValueError(
                "Task description must be a string."
            )

        validated_tasks.append({
            "step": index,
            "action": action,
            "target": normalized_target,
            "description": description.strip()
        })

    return {
        "original_request": message.strip(),
        "total_steps": len(validated_tasks),
        "tasks": validated_tasks
    }
