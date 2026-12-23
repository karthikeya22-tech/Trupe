
from openai import AsyncOpenAI
from backend.config.settings import settings

client = AsyncOpenAI(
    api_key=settings.OPENROUTER_API_KEY,
    base_url=settings.OPENROUTER_BASE_URL
)



async def generate_response(messages: list) -> str:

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

                Use the conversation history to maintain context.
                Remember information shared earlier in this conversation.
                Keep normal responses short and meaningful.
                Give detailed explanations when requested.
                Be friendly and professional.
                """
            },
            *messages
        ]
    )

    reply = response.choices[0].message.content

    if not reply:
        raise ValueError("AI returned an empty response.")

    return reply

