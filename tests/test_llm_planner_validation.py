
import asyncio
from unittest.mock import AsyncMock, patch

from backend.brain.llm_planner import create_llm_task_plan


async def test_unsupported_application():
    """Planner must reject unsupported applications."""

    mock_response = {
        "tasks": [
            {
                "step": 1,
                "action": "open_application",
                "target": "spotify",
                "description": "Open Spotify"
            }
        ]
    }

    with patch(
        "backend.brain.llm_planner.generate_json_response",
        new_callable=AsyncMock,
        return_value=mock_response
    ):
        try:
            await create_llm_task_plan("Open Spotify")
            assert False, "Unsupported application was accepted."
        except ValueError as error:
            assert "Unsupported application" in str(error)

    print("Unsupported application test: PASS")


async def test_unsupported_action():
    """Planner must reject unsupported actions."""

    mock_response = {
        "tasks": [
            {
                "step": 1,
                "action": "run_command",
                "target": "notepad",
                "description": "Run a command"
            }
        ]
    }

    with patch(
        "backend.brain.llm_planner.generate_json_response",
        new_callable=AsyncMock,
        return_value=mock_response
    ):
        try:
            await create_llm_task_plan("Run a command")
            assert False, "Unsupported action was accepted."
        except ValueError as error:
            assert "Unsupported action" in str(error)

    print("Unsupported action test: PASS")


async def test_invalid_task_structure():
    """Planner must reject malformed task objects."""

    mock_response = {
        "tasks": ["Open Notepad"]
    }

    with patch(
        "backend.brain.llm_planner.generate_json_response",
        new_callable=AsyncMock,
        return_value=mock_response
    ):
        try:
            await create_llm_task_plan("Open Notepad")
            assert False, "Invalid task structure was accepted."
        except ValueError as error:
            assert "JSON object" in str(error)

    print("Invalid task structure test: PASS")


async def test_empty_request():
    """Planner must reject empty requests."""

    try:
        await create_llm_task_plan("")
        assert False, "Empty request was accepted."
    except ValueError as error:
        assert "cannot be empty" in str(error)

    print("Empty request test: PASS")


async def main():
    print("\nTRUPE LLM Planner Validation Tests")
    print("----------------------------------")

    await test_unsupported_application()
    await test_unsupported_action()
    await test_invalid_task_structure()
    await test_empty_request()

    print("\nAll LLM Planner Validation Tests: PASS")


if __name__ == "__main__":
    asyncio.run(main())
