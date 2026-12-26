
import json
import re

from openai import AsyncOpenAI
from backend.config.settings import settings


client = AsyncOpenAI(
    api_key=settings.OPENROUTER_API_KEY,
    base_url=settings.OPENROUTER_BASE_URL
)


SYSTEM_PROMPT = """
You are TRUPE, a smart and professional AI assistant.

Use conversation history to maintain context.
Remember information shared earlier in this conversation.
Keep normal responses short and meaningful.
Give detailed explanations when requested.
Be friendly and professional.

Never claim to have executed an action unless it
has actually been executed.

When tools are available, select an appropriate tool
when it is genuinely needed to fulfil the user's request.
Never invent tool names or arguments.
"""


async def generate_response(messages: list) -> str:
    """
    Generate a normal conversational response using OpenRouter.
    """

    response = await client.chat.completions.create(
        model=settings.AI_MODEL,
        max_tokens=4096,
        extra_body={
            "reasoning": {
                "effort": "low"
            }
        },
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            *messages
        ]
    )

    reply = response.choices[0].message.content

    if not reply or not reply.strip():
        raise ValueError("AI returned an empty response.")

    return reply.strip()


async def generate_json_response(messages: list) -> dict:
    """
    Generate and parse a structured JSON response using OpenRouter.
    """

    response = await client.chat.completions.create(
        model=settings.AI_MODEL,
        max_tokens=4096,
        extra_body={
            "reasoning": {
                "effort": "low"
            }
        },
        messages=messages
    )

    content = response.choices[0].message.content

    if not content or not content.strip():
        raise ValueError("AI returned an empty JSON response.")

    content = content.strip()

    if content.startswith("```"):
        content = re.sub(
            r"^```(?:json)?\s*",
            "",
            content,
            count=1,
            flags=re.IGNORECASE
        )
        content = re.sub(r"\s*```$", "", content, count=1)

    try:
        result = json.loads(content)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"AI returned invalid JSON: {error}"
        ) from error

    if not isinstance(result, dict):
        raise ValueError(
            "AI JSON response must be an object."
        )

    return result


async def generate_tool_call_response(
    messages: list,
    tools: list,
    tool_choice: str | dict = "auto"
) -> dict:
    """
    Ask OpenRouter to select tools based on the conversation.

    This function only requests tool calls.
    It does not execute any tools.
    """

    if not isinstance(messages, list):
        raise ValueError("Messages must be a list.")

    if not isinstance(tools, list) or not tools:
        raise ValueError("At least one tool definition is required.")

    if tool_choice not in ("auto", "none", "required") and not isinstance(
        tool_choice, dict
    ):
        raise ValueError("Invalid tool_choice value.")

    response = await client.chat.completions.create(
        model=settings.AI_MODEL,
        max_tokens=4096,
        tools=tools,
        tool_choice=tool_choice,
        extra_body={
            "reasoning": {
                "effort": "low"
            }
        },
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            *messages
        ]
    )

    if not response.choices:
        raise ValueError("OpenRouter returned no response choices.")

    message = response.choices[0].message

    # Preserve tool calls and other message fields for the
    # future execution and conversation loop.
    result = message.model_dump(exclude_none=True)

    if not result.get("content") and not result.get("tool_calls"):
        raise ValueError("AI returned neither a response nor tool calls.")

    return result
