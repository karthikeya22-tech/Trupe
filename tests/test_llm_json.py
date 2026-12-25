
import asyncio

from backend.brain.llm import generate_json_response


async def main():
    messages = [
        {
            "role": "system",
            "content": (
                "Return only valid JSON with a key called tasks "
                "containing an array of task objects."
            )
        },
        {
            "role": "user",
            "content": (
                "Create a plan to open Chrome and then open Notepad."
            )
        }
    ]

    result = await generate_json_response(messages)

    print("\nTRUPE JSON Response")
    print("-------------------")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
