
import json
import re

from openai import AsyncOpenAI
from backend.config.settings import settings


client = AsyncOpenAI(
    api_key=settings.OPENROUTER_API_KEY,
    base_url=settings.OPENROUTER_BASE_URL
)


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
                "content": """
                You are TRUPE, a smart and professional AI assistant.

                Use conversation history to maintain context.
                Remember information shared earlier in this conversation.
                Keep normal responses short and meaningful.
                Give detailed explanations when requested.
                Be friendly and professional.

                Never claim to have executed an action unless it
                has actually been executed.
                """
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

    # Remove optional Markdown code fences.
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
