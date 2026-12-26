
"""
TRUPE Dynamic Tool Executor

Validates LLM-selected tools and executes only
explicitly registered and allowlisted operations.
"""

import json

from backend.brain.tool_registry import (
    is_tool_registered,
    validate_tool_arguments
)

from backend.brain.task_executor import (
    ALLOWED_APPLICATIONS
)

from backend.tools.command_handler import handle_system_command


def execute_dynamic_tool(
    tool_name: str,
    arguments: dict
) -> dict:
    """
    Validate and execute an LLM-selected tool.

    The LLM cannot directly execute system commands.
    Every tool must pass registry and allowlist validation.
    """

    # 1. Verify tool registration.
    if not is_tool_registered(tool_name):
        return {
            "status": "rejected",
            "tool": tool_name,
            "result": "Tool is not registered or allowed."
        }

    # 2. Validate arguments.
    valid, validation_message = validate_tool_arguments(
        tool_name,
        arguments
    )

    if not valid:
        return {
            "status": "rejected",
            "tool": tool_name,
            "result": validation_message
        }

    # 3. Execute only explicitly supported tools.
    if tool_name == "open_application":

        application = arguments["application"]

        if application not in ALLOWED_APPLICATIONS:
            return {
                "status": "rejected",
                "tool": tool_name,
                "result": "Application is not in the execution allowlist."
            }

        try:
            result = handle_system_command(application)

            if result.startswith("Successfully launched"):
                status = "completed"
            else:
                status = "failed"

            return {
                "status": status,
                "tool": tool_name,
                "arguments": arguments,
                "result": result
            }

        except Exception as error:
            return {
                "status": "failed",
                "tool": tool_name,
                "arguments": arguments,
                "result": (
                    f"Execution error: "
                    f"{type(error).__name__}: {error}"
                )
            }

    # 4. Reject anything without an execution implementation.
    return {
        "status": "rejected",
        "tool": tool_name,
        "result": "No execution handler exists for this tool."
    }


def execute_tool_call(tool_call: dict) -> dict:
    """
    Process a tool call returned by the LLM.
    """

    if not isinstance(tool_call, dict):
        return {
            "status": "rejected",
            "result": "Invalid tool call format."
        }

    function = tool_call.get("function")

    if not isinstance(function, dict):
        return {
            "status": "rejected",
            "result": "Tool function definition is missing."
        }

    tool_name = function.get("name")
    raw_arguments = function.get("arguments")

    if not isinstance(tool_name, str):
        return {
            "status": "rejected",
            "result": "Invalid tool name."
        }

    try:
        arguments = (
            json.loads(raw_arguments)
            if isinstance(raw_arguments, str)
            else raw_arguments
        )
    except json.JSONDecodeError:
        return {
            "status": "rejected",
            "tool": tool_name,
            "result": "Tool arguments contain invalid JSON."
        }

    return execute_dynamic_tool(tool_name, arguments)
