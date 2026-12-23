
from openai import AsyncOpenAI
from backend.config.settings import settings

client = AsyncOpenAI(
    api_key=settings.OPENROUTER_API_KEY,
    base_url=settings.OPENROUTER_BASE_URL
)


async def generate_response(message: str) -> str:

    response = await client.chat.completions.create(
        model=settings.AI_MODEL,

        # Allow enough tokens for reasoning and the final answer
        max_tokens=4096,

        # Request shorter reasoning where supported
        extra_body={
            "reasoning": {
                "effort": "low"
            }
        },

        messages=[
            {
                "role": "system",
                "content": """
                You are TRUPE, a smart and professional personal AI assistant.

                Guidelines:
                - Keep responses short and meaningful.
                - Use simple, natural language.
                - Avoid unnecessary introductions.
                - Do not repeat the user's question.
                - Give detailed explanations only when requested.
                - Be friendly and professional.
                - Prefer 2-4 sentences for normal conversations.
                """
            },
            {
                "role": "user",
                "content": message
            }
        ]
    )

    choice = response.choices[0]

    # Debug information
    print("Model:", response.model)
    print("Finish reason:", choice.finish_reason)
    print("Usage:", response.usage)

    reply = choice.message.content

    if not reply:
        raise ValueError(
            f"Empty AI response. Finish reason: {choice.finish_reason}"
        )

    return reply
