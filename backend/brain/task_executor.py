
from backend.brain.task_planner import create_task_plan
from backend.tools.command_handler import handle_system_command


def execute_task(message: str) -> dict:
    """
    Executes a task plan sequentially and generates
    a structured execution report.
    """

    # 1. Generate task plan
    plan = create_task_plan(message)

    results = []

    # 2. Execute each step independently
    for step in plan["steps"]:

        instruction = step["instruction"]
        intent = step["intent"]

        try:
            # 3. Execute supported system commands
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

        # 4. Record individual step result
        results.append({
            "step": step["step"],
            "instruction": instruction,
            "intent": intent,
            "status": status,
            "result": result
        })

    # 5. Calculate execution statistics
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

    # 6. Determine overall execution status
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

    # 7. Return structured execution report
    return {
        "original_request": message,
        "total_steps": len(results),
        "completed_steps": completed,
        "failed_steps": failed,
        "unsupported_steps": unsupported,
        "overall_status": overall_status,
        "results": results
    }
