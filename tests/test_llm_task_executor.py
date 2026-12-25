
import asyncio
from unittest.mock import AsyncMock, patch

from backend.brain.task_executor import execute_llm_task


async def test_successful_execution():
    mock_plan = {
        "tasks": [
            {
                "step": 1,
                "action": "open_application",
                "target": "chrome",
                "description": "Launch Chrome"
            },
            {
                "step": 2,
                "action": "open_application",
                "target": "notepad",
                "description": "Launch Notepad"
            }
        ]
    }

    with patch(
        "backend.brain.task_executor.create_llm_task_plan",
        new_callable=AsyncMock,
        return_value=mock_plan
    ), patch(
        "backend.brain.task_executor.handle_system_command",
        return_value="Successfully launched application."
    ) as mock_handler:

        report = await execute_llm_task(
            "Open Chrome and Notepad"
        )

        assert report["total_steps"] == 2
        assert report["completed_steps"] == 2
        assert report["overall_status"] == "completed"
        assert mock_handler.call_count == 2

    print("PASS: Successful LLM execution")


async def test_partial_failure():
    mock_plan = {
        "tasks": [
            {
                "step": 1,
                "action": "open_application",
                "target": "chrome",
                "description": "Launch Chrome"
            },
            {
                "step": 2,
                "action": "open_application",
                "target": "notepad",
                "description": "Launch Notepad"
            }
        ]
    }

    with patch(
        "backend.brain.task_executor.create_llm_task_plan",
        new_callable=AsyncMock,
        return_value=mock_plan
    ), patch(
        "backend.brain.task_executor.handle_system_command",
        side_effect=[
            "Successfully launched application.",
            "Application could not be launched."
        ]
    ):

        report = await execute_llm_task(
            "Open Chrome and Notepad"
        )

        assert report["completed_steps"] == 1
        assert report["failed_steps"] == 1
        assert report["overall_status"] == "partially_completed"

    print("PASS: Partial failure handling")


async def test_unsupported_action():
    mock_plan = {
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
        "backend.brain.task_executor.create_llm_task_plan",
        new_callable=AsyncMock,
        return_value=mock_plan
    ), patch(
        "backend.brain.task_executor.handle_system_command"
    ) as mock_handler:

        report = await execute_llm_task("Run a command")

        assert report["failed_steps"] == 1
        assert report["overall_status"] == "failed"
        mock_handler.assert_not_called()

    print("PASS: Unsupported action rejection")


async def main():
    print("\nTRUPE LLM Task Executor Tests")
    print("-----------------------------")

    await test_successful_execution()
    await test_partial_failure()
    await test_unsupported_action()

    print("\nAll LLM Task Executor Tests: PASS")


if __name__ == "__main__":
    asyncio.run(main())
