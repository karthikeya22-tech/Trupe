
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.brain.llm import generate_response
from backend.brain.agent import run_agent
from backend.brain.intent import detect_intent
from backend.brain.router import route_intent

from backend.brain.task_executor import (
    execute_task,
    execute_llm_task
)

from backend.brain.execution_coordinator import (
    execute_dependency_plan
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

from backend.memory.personal_memory import (
    initialize_personal_memory,
    list_memories,
    get_memory,
    add_memory,
    update_memory,
    delete_memory,
    clear_memories,
    retrieve_relevant_memories,
)
from backend.memory.extractor import extract_memory_candidates

from backend.memory.execution_store import (
    initialize_execution_store,
    get_execution_plan
)


app = FastAPI(
    title="TRUPE AI",
    description="AI-Powered Personal Operating Environment",
    version="1.4.0"
)


# ---------------------------------
# Application Startup
# ---------------------------------

@app.on_event("startup")
async def startup():
    initialize_memory()
    initialize_profile()
    initialize_personal_memory()
    initialize_execution_store()

    print("TRUPE memory initialized.")
    print("TRUPE profile initialized.")
    print("TRUPE execution storage initialized.")
    print("TRUPE dynamic agent initialized.")


# ---------------------------------
# Request and Response Models
# ---------------------------------

class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1)
    message: str = Field(min_length=1)


class ChatResponse(BaseModel):
    assistant: str
    response: str
    status: str


class ExecutionRequest(BaseModel):
    message: str = Field(min_length=1)


class ExecutionResumeRequest(BaseModel):
    approval_decisions: dict[str, str] = Field(
        default_factory=dict
    )


class AgentRequest(BaseModel):
    session_id: str = Field(min_length=1)
    message: str = Field(min_length=1)


class MemoryCreateRequest(BaseModel):
    category: str = Field(min_length=1)
    key: str = Field(min_length=1)
    value: str = Field(min_length=1)
    confidence: float = Field(default=0.8, ge=0, le=1)


class MemoryUpdateRequest(BaseModel):
    category: str | None = Field(default=None, min_length=1)
    key: str | None = Field(default=None, min_length=1)
    value: str | None = Field(default=None, min_length=1)
    confidence: float | None = Field(default=None, ge=0, le=1)


# ---------------------------------
# Helper Functions
# ---------------------------------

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


def format_memory_context(memories: list[dict]) -> str:
    if not memories:
        return ""
    return "\n".join(
        f"- {memory['category']}/{memory['key']}: "
        f"{memory['value']} "
        f"(confidence {memory['confidence']:.2f})"
        for memory in memories
    )


def store_extracted_memories(message: str) -> list[dict]:
    stored = []
    for candidate in extract_memory_candidates(message):
        memory = add_memory(
            category=candidate["category"],
            key=candidate["key"],
            value=candidate["value"],
            confidence=candidate["confidence"],
        )
        stored.append(memory)
    return stored


# ---------------------------------
# Personal Memory API
# ---------------------------------

@app.get("/api/v1/memory")
async def get_memories(category: str | None = None):
    memories = list_memories(category=category)
    return {
        "status": "success",
        "count": len(memories),
        "memories": memories,
    }


@app.post("/api/v1/memory", status_code=201)
async def create_memory(request: MemoryCreateRequest):
    memory = add_memory(
        category=request.category,
        key=request.key,
        value=request.value,
        confidence=request.confidence,
    )
    return {
        "status": "success",
        "memory": memory,
    }


@app.put("/api/v1/memory/{memory_id}")
async def change_memory(memory_id: int, request: MemoryUpdateRequest):
    try:
        memory = update_memory(
            memory_id=memory_id,
            category=request.category,
            key=request.key,
            value=request.value,
            confidence=request.confidence,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )
    if memory is None:
        raise HTTPException(
            status_code=404,
            detail="Memory was not found.",
        )
    return {
        "status": "success",
        "memory": memory,
    }


@app.delete("/api/v1/memory/{memory_id}")
async def remove_memory(memory_id: int):
    deleted = delete_memory(memory_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Memory was not found.",
        )
    return {
        "status": "success",
        "message": "Memory deleted.",
    }


@app.delete("/api/v1/memory")
async def remove_all_memories():
    deleted_count = clear_memories()
    return {
        "status": "success",
        "deleted_count": deleted_count,
        "message": "All personal memories cleared.",
    }


# ---------------------------------
# Existing Chat API
# ---------------------------------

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

        if intent == "memory_view":

            reply = handle_memory_view()

        elif intent == "memory_delete":

            reply = handle_memory_delete(user_message)

        elif intent == "personal_information":
            stored = store_extracted_memories(user_message)
            if stored:
                reply = (
                    "I've saved the following information:\n"
                    + "\n".join(
                        f"- {memory['key'].replace('_', ' ').title()}: "
                        f"{memory['value']}"
                        for memory in stored
                    )
                )
            else:
                reply = (
                    "I understood that you're sharing personal "
                    "information, but couldn't extract a "
                    "supported fact yet."
                )

        elif route == "tools":

            report = execute_task(user_message)
            reply = format_execution_report(report)

            print("Rule-based execution report:", report)

        elif route == "task":

            report = await execute_llm_task(user_message)
            reply = format_execution_report(report)

            print("LLM execution report:", report)

        else:
            relevant_memories = retrieve_relevant_memories(
                user_message,
                limit=8,
            )
            memory_context = format_memory_context(relevant_memories)

            profile_context = (
                "You are TRUPE, an intelligent personal AI assistant.\n"
                f"Detected user intent: {intent}\n"
                f"Selected route: {route}\n"
                "Do not claim to have executed tools or system commands "
                "unless they were actually executed.\n"
                "Do not invent personal information."
            )

            if memory_context:
                profile_context += (
                    "\nKnown user information:\n"
                    + memory_context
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

        if intent != "personal_information":
            store_extracted_memories(user_message)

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


# ---------------------------------
# Dynamic Agent API
# ---------------------------------

@app.post("/api/v1/agent")
async def agent_endpoint(request: AgentRequest):

    try:

        user_message = request.message.strip()

        if not user_message:
            raise HTTPException(
                status_code=400,
                detail="Message cannot be empty."
            )

        # Retrieve conversation history BEFORE saving
        # the current user message.
        history = get_history(
            request.session_id,
            limit=20
        )

        print("TRUPE Agent Request:", user_message)
        print("Previous conversation messages:", len(history))

        relevant_memories = retrieve_relevant_memories(
            user_message,
            limit=8,
        )
        memory_context = format_memory_context(relevant_memories)

        # Execute agent with previous conversation context.
        report = await run_agent(
            message=user_message,
            conversation_history=history,
            personal_context=memory_context,
        )

        reply = report.get("response", "")

        if not reply:
            raise ValueError("Agent returned an empty response.")

        store_extracted_memories(user_message)

        # Save current user message.
        save_message(
            request.session_id,
            "user",
            user_message
        )

        # Save assistant response.
        save_message(
            request.session_id,
            "assistant",
            reply
        )

        print("TRUPE Agent Report:", report)

        return {
            "assistant": "TRUPE",
            "status": report["status"],
            "response": reply,
            "tool_iterations": report.get("tool_iterations", 0),
            "tool_calls": report.get("tool_calls", [])
        }

    except HTTPException:
        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        print(
            f"TRUPE Agent Error: "
            f"{type(error).__name__}: {error}"
        )

        raise HTTPException(
            status_code=502,
            detail="TRUPE agent could not process the request."
        )


# ---------------------------------
# Dependency-Aware Execution API
# ---------------------------------

@app.post("/api/v1/executions")
async def create_execution(request: ExecutionRequest):

    try:

        report = await execute_dependency_plan(
            message=request.message
        )

        return {
            "status": "success",
            "execution": report
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        print("Execution creation error:", error)

        raise HTTPException(
            status_code=502,
            detail="Could not create or execute the plan."
        )


@app.get("/api/v1/executions/{execution_id}")
async def retrieve_execution(execution_id: str):

    try:

        execution = get_execution_plan(execution_id)

        if execution is None:
            raise HTTPException(
                status_code=404,
                detail="Execution was not found."
            )

        return {
            "status": "success",
            "execution": execution
        }

    except HTTPException:
        raise

    except Exception as error:

        print("Execution retrieval error:", error)

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve execution."
        )


@app.post("/api/v1/executions/{execution_id}/resume")
async def resume_execution(
    execution_id: str,
    request: ExecutionResumeRequest
):

    try:

        report = await execute_dependency_plan(
            execution_id=execution_id,
            approval_decisions=request.approval_decisions
        )

        return {
            "status": "success",
            "execution": report
        }

    except ValueError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except Exception as error:

        print("Execution resume error:", error)

        raise HTTPException(
            status_code=502,
            detail="Could not resume execution."
        )
