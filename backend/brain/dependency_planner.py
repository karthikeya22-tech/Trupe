
from backend.brain.llm import generate_json_response


SUPPORTED_APPLICATIONS = {
    "chrome": ["chrome", "google chrome"],
    "notepad": ["notepad"],
    "calculator": ["calculator"],
    "file explorer": ["file explorer", "explorer"],
    "command prompt": ["command prompt", "cmd"],
}


def _normalize_task_action(action: str, description: str) -> str:
    """
    Normalize clearly identifiable application-opening tasks.

    Only converts general_task when the description explicitly
    requests opening a supported application.
    """

    normalized_action = action.strip().lower()
    text = description.strip().lower()

    if normalized_action != "general_task":
        return normalized_action

    if not text.startswith(("open ", "launch ", "start ")):
        return normalized_action

    for application, aliases in SUPPORTED_APPLICATIONS.items():
        for alias in aliases:
            if alias in text:
                return "open_application"

    return normalized_action


async def create_dependency_plan(message: str) -> dict:
    """
    Generate and validate a dependency-aware task plan.

    This module only plans tasks. It does not execute them.
    """

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Task request cannot be empty.")

    system_prompt = """
    You are TRUPE V3, an advanced dependency-aware task planner.

    Convert the user's request into smaller, ordered tasks.

    Return ONLY valid JSON in this format:

    {
        "tasks": [
            {
                "task_id": "task_1",
                "action": "open_application",
                "description": "Open Chrome",
                "depends_on": []
            },
            {
                "task_id": "task_2",
                "action": "open_application",
                "description": "Open Notepad",
                "depends_on": ["task_1"]
            }
        ]
    }

    SUPPORTED ACTION TYPES:

    1. open_application:
       Use this when the user asks to open, launch or start
       an application supported by TRUPE.

       Supported applications:
       - Chrome
       - Notepad
       - Calculator
       - File Explorer
       - Command Prompt

    2. general_task:
       Use this for tasks that are not supported by the
       application-opening capability.

    IMPORTANT:
    - Never label an application-opening task as general_task.
    - Use open_application for each supported application.
    - Keep descriptions clear and specific.
    - Do not invent actions that the user did not request.

    PLANNING RULES:

    1. Break complex requests into clear individual tasks.
    2. Assign every task a unique ID.
    3. Use depends_on to identify prerequisite tasks.
    4. Use an empty list when a task has no dependencies.
    5. Only reference task IDs that exist in the plan.
    6. Do not create circular dependencies.
    7. Preserve the logical order of the user's request.
    8. Do not invent completed results or claim execution.
    9. This is planning only. Do not execute tasks.
    10. If the request cannot be converted into tasks,
        return {"tasks": []}.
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

    plan = await generate_json_response(messages)

    if not isinstance(plan, dict):
        raise ValueError("Invalid dependency plan format.")

    tasks = plan.get("tasks")

    if not isinstance(tasks, list):
        raise ValueError("Plan must contain a tasks list.")

    validated_tasks = []
    task_ids = set()

    # Validate task structure and unique IDs.
    for task in tasks:

        if not isinstance(task, dict):
            raise ValueError("Each task must be a JSON object.")

        task_id = task.get("task_id")
        action = task.get("action")
        description = task.get("description")
        depends_on = task.get("depends_on")

        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("Every task must have a valid task_id.")

        task_id = task_id.strip()

        if task_id in task_ids:
            raise ValueError(f"Duplicate task ID: {task_id}")

        if not isinstance(action, str) or not action.strip():
            raise ValueError(f"Invalid action in task {task_id}.")

        if not isinstance(description, str) or not description.strip():
            raise ValueError(f"Invalid description in task {task_id}.")

        if not isinstance(depends_on, list):
            raise ValueError(
                f"Dependencies must be a list in task {task_id}."
            )

        if not all(
            isinstance(dependency, str) and dependency.strip()
            for dependency in depends_on
        ):
            raise ValueError(
                f"Invalid dependency ID in task {task_id}."
            )

        if len(depends_on) != len(set(depends_on)):
            raise ValueError(
                f"Duplicate dependencies in task {task_id}."
            )

        if task_id in depends_on:
            raise ValueError(
                f"Task {task_id} cannot depend on itself."
            )

        normalized_action = _normalize_task_action(
            action,
            description
        )

        task_ids.add(task_id)

        validated_tasks.append({
            "task_id": task_id,
            "action": normalized_action,
            "description": description.strip(),
            "depends_on": [
                dependency.strip()
                for dependency in depends_on
            ],
            "status": "pending"
        })

    # Validate that all dependency references exist.
    for task in validated_tasks:
        for dependency in task["depends_on"]:
            if dependency not in task_ids:
                raise ValueError(
                    f"Unknown dependency '{dependency}' "
                    f"in task '{task['task_id']}'."
                )

    # Calculate topological execution order.
    completed = set()
    execution_order = []

    while len(completed) < len(validated_tasks):

        ready_tasks = [
            task for task in validated_tasks
            if task["task_id"] not in completed
            and all(
                dependency in completed
                for dependency in task["depends_on"]
            )
        ]

        if not ready_tasks:
            raise ValueError(
                "Circular dependency detected in task plan."
            )

        for task in ready_tasks:
            execution_order.append(task["task_id"])
            completed.add(task["task_id"])

    return {
        "original_request": message.strip(),
        "total_tasks": len(validated_tasks),
        "tasks": validated_tasks,
        "execution_order": execution_order
    }
