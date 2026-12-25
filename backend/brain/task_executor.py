
from backend.brain.task_planner import create_task_plan
from backend.tools.command_handler import handle_system_command


def execute_task(message: str) -> dict:
    # 1. Generate task plan
    plan = create_task_plan(message)

    results = []

    # 2. Execute each step sequentially
    for step in plan["steps"]:

        instruction = step["instruction"]
        intent = step["intent"]

        # 3. Execute supported system commands
        if intent == "system_command":
            result = handle_system_command(instruction)

            results.append({
                "step": step["step"],
                "instruction": instruction,
                "status": "completed" if result.startswith(
                    "Successfully launched"
                ) else "failed",
                "result": result
            })

        else:
            results.append({
                "step": step["step"],
                "instruction": instruction,
                "status": "unsupported",
                "result": "This task step is not supported yet."
            })

    # 4. Return execution report
    completed = sum(
        1 for item in results
        if item["status"] == "completed"
    )

    return {
        "original_request": message,
        "total_steps": len(results),
        "completed_steps": completed,
        "results": results
    }
