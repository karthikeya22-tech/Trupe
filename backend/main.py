
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from backend.brain.llm import generate_response

app = FastAPI(
    title="TRUPE AI",
    description="AI-Powered Personal Operating Environment",
    version="0.1.0"
)


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    assistant: str
    response: str
    status: str


@app.post(
    "/api/v1/chat",
    response_model=ChatResponse,
    summary="Chat with TRUPE"
)
async def chat(request: ChatRequest):

    try:
        reply = await generate_response(request.message)

        return ChatResponse(
            assistant="TRUPE",
            response=reply,
            status="success"
        )

    except Exception as e:
        print(f"TRUPE Error: {type(e).__name__}: {e}")

        raise HTTPException(
            status_code=502,
            detail="AI provider request failed."
        )
