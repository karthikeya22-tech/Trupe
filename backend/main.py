
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.brain.llm import generate_response
from backend.brain.intent import detect_intent
from backend.brain.router import route_intent
from backend.brain.task_executor import (
    execute_task,
    execute_llm_task
)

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
    version="1.1.0"
)


@app.on_event("startup")
async def startup():
    initialize_memory()
    initialize_profile()


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1)
    message: str = Field(min_length=1)


class ChatResponse(BaseModel):
    assistant: str
    response: str
    status: str


def format_execution_report(report: dict) -> str:
    reply = (
        "TRUPE Task Execution Report\n"
        "--------------------------\n"
        f"Overall status: {report['overall_status']}\n"
        f"Total steps: {report['total_steps']}\n"
        f"Completed: {report['completed_steps']}\n"
        f"Failed: {report['failed_steps']}\n"
        f"Unsupported: {report['unsupported_steps']}\n"
    )

    for item in report["results"]:
        reply += (
            f"\nStep {item['step']}: {item['instruction']}\n"
            f"Intent: {item['intent']}\n"
            f"Status: {item['status']}\n"
            f"Result: {item['result']}\n"
        )

    return reply


def handle_memory_view() -> str:
    profile = get_profile()

    if not profile:
        return "I don't have any personal information saved yet."

    return (
        "Here is what I remember about you:\n"
        + "\n".join(
            f"- {key.replace('_', ' ').title()}: {value}"
            for key, value in profile.items()
        )
    )


def handle_memory_delete(message: str) -> str:
    text = message.lower().strip()

    if any(phrase in text for phrase in [
        "forget everything about me",
        "delete all my memories",
        "clear my memory",
        "clear my memories",
        "clear my profile"
    ]):
        clear_profile()
        return "All saved personal profile facts have been cleared."

    categories = {
        "name": ["name"],
        "learning": ["learning interest", "learning"],
        "career_goal": ["career goal"],
        "preference": ["preference"]
    }

    for key, keywords in categories.items():
        if any(keyword in text for keyword in keywords):
            deleted = delete_fact(key)

            if deleted:
                return (
                    f"I have removed your "
                    f"{key.replace('_', ' ')} from memory."
                )

            return (
                f"I don't have a saved "
                f"{key.replace('_', ' ')} to remove."
            )

    return (
        "I couldn't identify which personal information "
        "you want me to delete."
    )


@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        user_message = request.message.strip()

        if not user_message:
            raise HTTPException(
                status_code=400,
                detail="Message cannot be empty."
            )

        history = get_history(request.session_id)

        intent = detect_intent(user_message)
        route = route_intent(intent)

        print("Detected intent:", intent)
        print("Selected route:", route)

        # 1. Memory viewing
        if intent == "memory_view":
            reply = handle_memory_view()

        # 2. Memory deletion
        elif intent == "memory_delete":
            reply = handle_memory_delete(user_message)

        # 3. Personal information storage
        elif intent == "personal_information":
            facts = extract_facts(user_message)

            if facts:
                for key, value in facts.items():
                    save_fact(key, value)

                reply = (
                    "I've saved the following information:\n"
                    + "\n".join(
                        f"- {key.replace('_', ' ').title()}: {value}"
                        for key, value in facts.items()
                    )
                )
            else:
                reply = (
                    "I understood that you're sharing personal "
                    "information, but couldn't extract a "
                    "supported fact yet."
                )

        # 4. Rule-based system commands
        elif route == "tools":
            report = execute_task(user_message)
            reply = format_execution_report(report)

            print("Rule-based execution report:", report)

        # 5. LLM-based task planning and execution
        elif route == "task":
            report = await execute_llm_task(user_message)
            reply = format_execution_report(report)

            print("LLM execution report:", report)

        # 6. General AI conversation
        else:
            profile = get_profile()

            profile_context = (
                "You are TRUPE, an intelligent personal AI assistant.\n"
                f"Detected user intent: {intent}\n"
                f"Selected route: {route}\n"
                "Do not claim to have executed tools or system commands "
                "unless they were actually executed.\n"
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

            messages.extend(history)

            messages.append({
                "role": "user",
                "content": user_message
            })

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

    except HTTPException:
        raise

    except Exception as error:
        print(
            f"TRUPE Error: "
            f"{type(error).__name__}: {error}"
        )

        raise HTTPException(
            status_code=502,
            detail="TRUPE could not process the conversation."
        )
