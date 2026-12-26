
import asyncio
import json

from backend.brain.llm import generate_tool_call_response
from backend.brain.tool_registry import get_available_tools


async def main():

    print("\nTRUPE V3.2 Dynamic Tool Selection")
    print("--------------------------------")

    user_request = "Open Google Chrome on my computer."

    print("User request:", user_request)

    tools = get_available_tools()

    messages = [
        {
            "role": "user",
            "content": user_request
        }
    ]

    response = await generate_tool_call_response(
        messages=messages,
        tools=tools,
        tool_choice="auto"
    )

    tool_calls = response.get("tool_calls", [])

    if not tool_calls:
        print("\nLLM response:", response.get("content"))
        raise AssertionError("The LLM did not select a tool.")

    for tool_call in tool_calls:

        function = tool_call["function"]

        tool_name = function["name"]
        arguments = json.loads(function["arguments"])

        print("\nSelected tool:", tool_name)
        print("Arguments:", arguments)

        assert tool_name == "open_application"
        assert arguments["application"] == "chrome"

    print("\nTRUPE Dynamic Tool Selection: PASS")
    print("Note: No application was launched by this test.")


if __name__ == "__main__":
    asyncio.run(main())
