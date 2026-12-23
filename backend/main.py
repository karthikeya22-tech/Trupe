
import re

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from backend.brain.llm import generate_response

from backend.memory.store import (
    initialize_memory,
    save_message,
    get_history
)

from backend.memory.profile import (
    initialize_profile,
    save_fact,
    get_profile
)


app = FastAPI(
    title="TRUPE AI",
    description="AI-Powered Personal Operating Environment",
    version="0.3.0"
)


# Initialize both memory systems
@app.on_event("startup")
async def startup():
    initialize_memory()
    initialize_profile()


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    assistant: str
    response: str
    status: str


@app.post(
    "/api/v1/chat",
    response_model=ChatResponse
)
async def chat(request: ChatRequest):
    try:
        # 1. Retrieve conversation history
        history = get_history(request.session_id)

        # 2. Detect and save user's name
        name_match = re.search(
            r"\bmy name is ([A-Za-z]+(?:\s+[A-Za-z]+)*)",
            request.message,
            re.IGNORECASE
        )

        if name_match:
            detected_name = name_match.group(1).strip()
            save_fact("name", detected_name)
            print("Saved name:", detected_name)
        else:
            print("No name detected in the message.")
            
        # 3. Retrieve user profile
        profile = get_profile()
        print("Retrieved profile:", profile)
        # 4. Prepare profile context
        messages = []

        if profile:
            profile_context = (
                "The following information is known about the user:\n"
                + "\n".join(
                    f"{key}: {value}"
                    for key, value in profile.items()
                )
                + "\nUse this information naturally when relevant."
            )

            messages.append({
                "role": "system",
                "content": profile_context
            })

        # 5. Add conversation history and current message
        messages.extend(history)

        messages.append({
            "role": "user",
            "content": request.message
        })

        # 6. Generate AI response
        reply = await generate_response(messages)

        # 7. Save conversation messages
        save_message(
            request.session_id,
            "user",
            request.message
        )

        save_message(
            request.session_id,
            "assistant",
            reply
        )

        return ChatResponse(
            assistant="TRUPE",
            response=reply,
            status="success"
        )

    except Exception as e:
        print(f"TRUPE Error: {type(e).__name__}: {e}")

        raise HTTPException(
            status_code=502,
            detail="TRUPE could not process the conversation."
        )
