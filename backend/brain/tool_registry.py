
"""
TRUPE Dynamic Tool Registry

Maintains the tools available to the LLM.
The registry describes tools but does not execute them.
"""

from backend.brain.task_executor import (
    ALLOWED_ACTIONS,
    ALLOWED_APPLICATIONS
)


# Registry of tools available to TRUPE.
TOOL_REGISTRY = {

    "open_application": {
        "name": "open_application",
        "description": (
            "Open a supported desktop application on the user's computer."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "application": {
                    "type": "string",
                    "enum": sorted(ALLOWED_APPLICATIONS),
                    "description": (
                        "The application that the user wants to open."
                    )
                }
            },
            "required": ["application"],
            "additionalProperties": False
        }
    }

}


def get_available_tools() -> list:
    """
    Return tool definitions in OpenAI-compatible format
    for OpenRouter function calling.
    """

    available_tools = []

    for tool_name, tool_data in TOOL_REGISTRY.items():

        if tool_name not in ALLOWED_ACTIONS:
            continue

        available_tools.append({
            "type": "function",
            "function": {
                "name": tool_data["name"],
                "description": tool_data["description"],
                "parameters": tool_data["parameters"]
            }
        })

    return available_tools


def get_tool_definition(tool_name: str) -> dict | None:
    """
    Retrieve a registered tool definition.
    """

    if tool_name not in ALLOWED_ACTIONS:
        return None

    return TOOL_REGISTRY.get(tool_name)


def is_tool_registered(tool_name: str) -> bool:
    """
    Check whether a tool is registered and allowlisted.
    """

    return (
        tool_name in TOOL_REGISTRY
        and tool_name in ALLOWED_ACTIONS
    )


def validate_tool_arguments(
    tool_name: str,
    arguments: dict
) -> tuple[bool, str]:

    """
    Validate tool arguments before execution.
    """

    if not is_tool_registered(tool_name):
        return False, f"Unregistered or unsupported tool: {tool_name}"

    if not isinstance(arguments, dict):
        return False, "Tool arguments must be a dictionary."

    if tool_name == "open_application":

        if set(arguments.keys()) != {"application"}:
            return False, "Invalid application arguments."

        application = arguments.get("application")

        if not isinstance(application, str):
            return False, "Application must be a string."

        if application not in ALLOWED_APPLICATIONS:
            return False, f"Application is not allowed: {application}"

        return True, "Tool arguments validated."

    return False, "No validation rule exists for this tool."
