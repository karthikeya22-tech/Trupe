
import uuid

from backend.brain.dependency_planner import create_dependency_plan
from backend.brain.safety_classifier import classify_task
from backend.brain.approval_manager import (
    create_approval_request,
    get_approval_request,
)
from backend.brain.task_executor import (
    ALLOWED_ACTIONS,
    ALLOWED_APPLICATIONS,
)
from backend.tools.command_handler import handle_system_command
from backend.memory.execution_store import (
    save_execution_plan,
    get_execution_plan,
    update_execution_task,
    update_execution_status,
)


def _extract_application(description: str) -> str | None:
    """Identify exactly one allowlisted application."""

    text = description.lower()

    aliases = {
        "explorer": "file explorer",
        "cmd": "command prompt",
    }

    matches = set()

    for application in ALLOWED_APPLICATIONS:
        if application in text:
            matches.add(application)

    for alias, application in aliases.items():
        if alias in text:
            matches.add(application)

    if len(matches) != 1:
        return None

    return matches.pop()


def _validate_dependencies(task: dict, task_results: dict) -> bool:
    """A task can run only when every dependency is completed."""

    for dependency in task.get("depends_on", []):
        dependency_result = task_results.get(dependency)

        if not dependency_result:
            return False

        if dependency_result["status"] != "completed":
            return False

    return True


def _execute_allowed_task(task: dict) -> dict:
    """Execute only explicitly supported and allowlisted actions."""

    action = task["action"]
    description = task["description"]

    if action not in ALLOWED_ACTIONS:
        return {
            "status": "unsupported",
            "result": f"Unsupported action: {action}",
        }

    application = _extract_application(description)

    if application not in ALLOWED_APPLICATIONS:
        return {
            "status": "unsupported",
            "result": "No unique supported application was identified.",
        }

    try:
        result = handle_system_command(application)

        if result.startswith("Successfully launched"):
            return {
                "status": "completed",
                "result": result,
            }

        return {
            "status": "failed",
            "result": result,
        }

    except Exception as error:
        return {
            "status": "failed",
            "result": (
                f"Execution error: "
                f"{type(error).__name__}: {error}"
            ),
        }


def _save_task_result(
    execution_id: str,
    task_id: str,
    result: dict,
):
    """Persist a task's latest execution state."""

    update_execution_task(
        execution_id=execution_id,
        task_id=task_id,
        status=result["status"],
        result=result.get("result"),
        approval_id=result.get("approval_id"),
    )


async def execute_dependency_plan(
    message: str | None = None,
    approval_decisions: dict | None = None,
    execution_id: str | None = None,
) -> dict:
    """
    Create or resume a dependency-aware execution.

    Pass execution_id to resume an existing saved plan.
    approval_decisions maps task IDs to approval IDs.
    """

    if approval_decisions is None:
        approval_decisions = {}

    if not isinstance(approval_decisions, dict):
        raise ValueError("Approval decisions must be a dictionary.")

    # Load an existing execution or create a new one.
    if execution_id:
        saved_execution = get_execution_plan(execution_id)

        if saved_execution is None:
            raise ValueError("Saved execution was not found.")

        plan = saved_execution["plan"]

    else:
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Task request cannot be empty.")

        plan = await create_dependency_plan(message)

        execution_id = str(uuid.uuid4())

        save_execution_plan(execution_id, plan)

        saved_execution = get_execution_plan(execution_id)

    tasks = plan["tasks"]

    task_lookup = {
        task["task_id"]: task
        for task in tasks
    }

    # Restore previously saved task states.
    task_results = {}

    for task_id, state in saved_execution["task_states"].items():
        task_results[task_id] = {
            "task_id": task_id,
            "status": state["status"],
            "result": state["result"],
            "approval_id": state["approval_id"],
        }

    approval_requests = []

    for task_id in plan["execution_order"]:

        task = task_lookup[task_id]

        # Never repeat successfully completed tasks.
        previous = task_results.get(task_id)

        if previous and previous["status"] == "completed":
            continue

        # Check all prerequisites.
        if not _validate_dependencies(task, task_results):
            result = {
                "task_id": task_id,
                "status": "blocked",
                "result": "One or more dependencies did not complete.",
            }

            task_results[task_id] = result
            _save_task_result(execution_id, task_id, result)
            continue

        safety = classify_task(task)

        saved_approval_id = (
            previous.get("approval_id")
            if previous
            else None
        )

        provided_approval_id = approval_decisions.get(task_id)

        approval_id = provided_approval_id or saved_approval_id

        if safety["requires_confirmation"]:

            approval = (
                get_approval_request(approval_id)
                if approval_id
                else None
            )

            # Reject an explicitly supplied invalid approval ID.
            if provided_approval_id and not approval:
                result = {
                    "task_id": task_id,
                    "status": "approval_invalid",
                    "result": "The supplied approval ID is invalid or expired.",
                }

                task_results[task_id] = result
                _save_task_result(execution_id, task_id, result)
                continue

            # Verify approval belongs to this task.
            if approval and approval["task"].get("task_id") != task_id:
                result = {
                    "task_id": task_id,
                    "status": "approval_invalid",
                    "result": "Approval request does not match this task.",
                }

                task_results[task_id] = result
                _save_task_result(execution_id, task_id, result)
                continue

            # A previously saved approval may be unavailable
            # after a backend restart. Request fresh approval.
            if not approval:
                approval = create_approval_request(task)
                approval_id = approval["approval_id"]
                approval_requests.append(approval)

                result = {
                    "task_id": task_id,
                    "status": "awaiting_approval",
                    "approval_id": approval_id,
                    "risk": safety,
                    "result": "Waiting for user approval.",
                }

                task_results[task_id] = result
                _save_task_result(execution_id, task_id, result)
                continue

            if approval["status"] == "pending":
                result = {
                    "task_id": task_id,
                    "status": "awaiting_approval",
                    "approval_id": approval_id,
                    "risk": safety,
                    "result": "Waiting for user approval.",
                }

                task_results[task_id] = result
                _save_task_result(execution_id, task_id, result)
                continue

            if approval["status"] != "approved":
                result = {
                    "task_id": task_id,
                    "status": "approval_denied",
                    "approval_id": approval_id,
                    "result": f"Approval status: {approval['status']}",
                }

                task_results[task_id] = result
                _save_task_result(execution_id, task_id, result)
                continue

        # Final execution allowlist.
        execution = _execute_allowed_task(task)

        result = {
            "task_id": task_id,
            "status": execution["status"],
            "risk": safety,
            "result": execution["result"],
        }

        task_results[task_id] = result
        _save_task_result(execution_id, task_id, result)

    results = [
        task_results[task_id]
        for task_id in plan["execution_order"]
    ]

    completed = sum(
        item["status"] == "completed"
        for item in results
    )

    awaiting_approval = sum(
        item["status"] == "awaiting_approval"
        for item in results
    )

    failed = sum(
        item["status"] in {
            "failed",
            "unsupported",
            "approval_denied",
            "approval_invalid",
        }
        for item in results
    )

    blocked = sum(
        item["status"] == "blocked"
        for item in results
    )

    if completed == len(results):
        overall_status = "completed"
    elif awaiting_approval:
        overall_status = "awaiting_approval"
    elif failed or blocked:
        overall_status = "incomplete"
    else:
        overall_status = "running"

    update_execution_status(execution_id, overall_status)

    return {
        "execution_id": execution_id,
        "original_request": plan["original_request"],
        "total_tasks": plan["total_tasks"],
        "completed": completed,
        "awaiting_approval": awaiting_approval,
        "failed": failed,
        "blocked": blocked,
        "overall_status": overall_status,
        "results": results,
        "approval_requests": approval_requests,
        "execution_order": plan["execution_order"],
    }
