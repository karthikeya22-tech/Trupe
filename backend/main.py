
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from backend.brain.llm import generate_response
from backend.brain.intent import detect_intent
from backend.brain.router import route_intent
from backend.brain.task_executor import execute_task

from backend.memory.extractor import extract_facts

from backend.memory.store import (
    initialize_memory,
    save_message,
    get_history
)

from backend.memory.profile import (
    initialize_profile,
    save_fact,
    get_profile,
    delete_fact,
    clear_profile
)


app = FastAPI(
    title="TRUPE AI",
    description="AI-Powered Personal Operating Environment",
    version="0.9.0"
)


# Initialize memory systems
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

        user_message = request.message.strip()
        message = user_message.lower()

        # 2. Detect intent and select route
        intent = detect_intent(user_message)
        route = route_intent(intent)

        print("Detected intent:", intent)
        print("Selected route:", route)

        reply = None
        memory_action = False

        # 3. Handle memory viewing
        if route == "memory" and message in [
            "what do you remember about me",
            "show my memory",
            "show what you know about me",
            "view my profile"
        ]:
            profile = get_profile()
            memory_action = True

            if profile:
                reply = "Here is what I remember about you:\n"
                reply += "\n".join(
                    f"- {key.replace('_', ' ').title()}: {value}"
                    for key, value in profile.items()
                )
            else:
                reply = "I don't have any personal information saved yet."

        # 4. Handle deletion of all memories
        elif route == "memory" and message in [
            "forget everything about me",
            "delete all my memories",
            "clear my memory"
        ]:
            clear_profile()
            memory_action = True
            reply = "I have cleared all your saved personal profile facts."

        # 5. Handle deletion of individual facts
        elif route == "memory":
            delete_commands = {
                "learning": [
                    "forget my learning interest",
                    "forget what i am learning",
                    "delete my learning interest"
                ],
                "career_goal": [
                    "forget my career goal",
                    "delete my career goal"
                ],
                "preference": [
                    "forget my preference",
                    "delete my preference"
                ],
                "name": [
                    "forget my name",
                    "delete my name"
                ]
            }

            for key, commands in delete_commands.items():
                if message in commands:
                    deleted = delete_fact(key)
                    memory_action = True

                    if deleted:
                        reply = (
                            f"I have removed your "
                            f"{key.replace('_', ' ')} from memory."
                        )
                    else:
                        reply = (
                            f"I don't have a saved "
                            f"{key.replace('_', ' ')} to remove."
                        )
                    break

        # 6. Handle remaining requests
        if not memory_action:

            # Execute single or multi-step system tasks
            if route == "tools":
                report = execute_task(user_message)

                reply = (
                    "Task execution report:\n"
                    f"Total steps: {report['total_steps']}\n"
                    f"Completed steps: {report['completed_steps']}\n"
                )

                for item in report["results"]:
                    reply += (
                        f"\nStep {item['step']}: "
                        f"{item['instruction']}\n"
                        f"Status: {item['status']}\n"
                        f"Result: {item['result']}\n"
                    )

                print("Task execution report:", report)

            else:
                # Extract personal facts only for memory route
                if route == "memory":
                    facts = extract_facts(user_message)

                    for key, value in facts.items():
                        save_fact(key, value)

                    print("Extracted facts:", facts)

                # Retrieve updated profile
                profile = get_profile()
                print("Retrieved profile:", profile)

                # Prepare system context
                profile_context = (
                    "You are TRUPE, an intelligent personal AI assistant.\n"
                    f"Detected user intent: {intent}\n"
                    f"Selected route: {route}\n"
                    "Do not claim to have executed tools or system commands "
                    "unless they were actually executed. "
                    "Do not invent personal information."
                )

                if profile:
                    profile_context += (
                        "\nKnown user information:\n"
                        + "\n".join(
                            f"{key}: {value}"
                            for key, value in profile.items()
                        )
                        + "\nUse this information naturally when relevant."
                    )

                messages = [
                    {
                        "role": "system",
                        "content": profile_context
                    }
                ]

                # Add conversation history
                messages.extend(history)

                # Add current user message
                messages.append({
                    "role": "user",
                    "content": user_message
                })

                # Generate response
                reply = await generate_response(messages)

        # 7. Save conversation
        save_message(
            request.session_id,
            "user",
            user_message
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
