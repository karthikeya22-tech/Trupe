
"""
TRUPE Agent Loop

Connects OpenRouter reasoning, dynamic tool selection,
validated tool execution, and conversational history.
"""

import json

from backend.brain.llm import generate_tool_call_response
from backend.brain.tool_registry import get_available_tools
from backend.brain.dynamic_tool_executor import execute_tool_call


MAX_TOOL_ITERATIONS = 5


async def run_agent(
    message: str,
    conversation_history: list | None = None,
    max_iterations: int = MAX_TOOL_ITERATIONS,
    personal_context: str | None = None
) -> dict:

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Message cannot be empty.")

    if (
        not isinstance(max_iterations, int)
        or isinstance(max_iterations, bool)
        or not 1 <= max_iterations <= 10
    ):
        raise ValueError("max_iterations must be between 1 and 10.")

    if conversation_history is None:
        conversation_history = []

    if not isinstance(conversation_history, list):
        raise ValueError("Conversation history must be a list.")

    messages = []

    if personal_context:
        if not isinstance(personal_context, str):
            raise ValueError("personal_context must be a string.")
        messages.append({
            "role": "system",
            "content": (
                "Relevant personal memories:\n"
                f"{personal_context.strip()}\n"
                "Use these facts naturally when relevant. "
                "Do not claim facts beyond this memory context."
            )
        })

    for item in conversation_history[-20:]:
        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        if (
            role in ("user", "assistant")
            and isinstance(content, str)
            and content.strip()
        ):
            messages.append({
                "role": role,
                "content": content
            })

    messages.append({
        "role": "user",
        "content": message.strip()
    })

    tools = get_available_tools()
    execution_results = []

    for iteration in range(max_iterations):

        response = await generate_tool_call_response(
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )

        tool_calls = response.get("tool_calls", [])

        if not tool_calls:
            final_response = response.get("content")

            if not final_response:
                raise ValueError("AI returned an empty response.")

            return {
                "status": "success",
                "response": final_response.strip(),
                "tool_iterations": iteration + 1,
                "tool_calls": execution_results
            }

        messages.append(response)

        for tool_call in tool_calls:

            result = execute_tool_call(tool_call)

            execution_results.append({
                "tool_call_id": tool_call.get("id"),
                "tool": tool_call.get(
                    "function", {}
                ).get("name"),
                "status": result["status"],
                "result": result.get("result")
            })

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.get("id"),
                "content": json.dumps(result)
            })

    return {
        "status": "iteration_limit_reached",
        "response": (
            "I reached the maximum tool execution limit. "
            "Please refine your request."
        ),
        "tool_iterations": max_iterations,
        "tool_calls": execution_results
    }
