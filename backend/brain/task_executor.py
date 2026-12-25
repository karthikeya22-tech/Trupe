
from backend.brain.task_planner import create_task_plan
from backend.brain.llm_planner import create_llm_task_plan
from backend.tools.command_handler import handle_system_command


# Final execution allowlist.
ALLOWED_ACTIONS = {
    "open_application"
}

ALLOWED_APPLICATIONS = {
    "notepad",
    "calculator",
    "chrome",
    "file explorer",
    "command prompt"
}


def create_execution_report(message: str, results: list) -> dict:
    """
    Calculate execution statistics and generate a report.
    """

    completed = sum(
        1 for item in results
        if item["status"] == "completed"
    )

    failed = sum(
        1 for item in results
        if item["status"] == "failed"
    )

    unsupported = sum(
        1 for item in results
        if item["status"] == "unsupported"
    )

    if not results:
        overall_status = "empty"
    elif completed == len(results):
        overall_status = "completed"
    elif completed > 0:
        overall_status = "partially_completed"
    elif failed > 0:
        overall_status = "failed"
    else:
        overall_status = "unsupported"

    return {
        "original_request": message,
        "total_steps": len(results),
        "completed_steps": completed,
        "failed_steps": failed,
        "unsupported_steps": unsupported,
        "overall_status": overall_status,
        "results": results
    }


def execute_task(message: str) -> dict:
    """
    Execute a task using the existing rule-based planner.
    """

    plan = create_task_plan(message)
    results = []

    for step in plan["steps"]:

        instruction = step["instruction"]
        intent = step["intent"]

        try:
            if intent == "system_command":

                result = handle_system_command(instruction)

                if result.startswith("Successfully launched"):
                    status = "completed"
                else:
                    status = "failed"

            else:
                status = "unsupported"
                result = (
                    f"Execution for intent '{intent}' "
                    "is not supported yet."
                )

        except Exception as error:
            status = "failed"
            result = (
                f"Execution error: "
                f"{type(error).__name__}: {error}"
            )

        results.append({
            "step": step["step"],
            "instruction": instruction,
            "intent": intent,
            "status": status,
            "result": result
        })

    return create_execution_report(message, results)


async def execute_llm_task(message: str) -> dict:
    """
    Generate and execute a validated LLM task plan.

    Only explicitly allowlisted application-opening actions
    are permitted. The LLM does not execute anything itself.
    """

    # 1. Generate a validated LLM task plan.
    plan = await create_llm_task_plan(message)

    results = []

    # 2. Execute tasks sequentially.
    for task in plan["tasks"]:

        step_number = task["step"]
        action = task["action"]
        target = task["target"]
        description = task["description"]

        try:
            # 3. Apply final execution-time validation.
            if action not in ALLOWED_ACTIONS:
                raise ValueError(
                    f"Unsupported action: {action}"
                )

            if target not in ALLOWED_APPLICATIONS:
                raise ValueError(
                    f"Unsupported application: {target}"
                )

            # 4. Execute through the existing command handler.
            if action == "open_application":

                result = handle_system_command(target)

                if result.startswith("Successfully launched"):
                    status = "completed"
                else:
                    status = "failed"

            else:
                status = "unsupported"
                result = "Unsupported execution action."

        except Exception as error:
            status = "failed"
            result = (
                f"Execution error: "
                f"{type(error).__name__}: {error}"
            )

        # 5. Record execution result.
        results.append({
            "step": step_number,
            "instruction": description,
            "intent": action,
            "target": target,
            "status": status,
            "result": result
        })

    # 6. Generate structured execution report.
    return create_execution_report(message, results)
