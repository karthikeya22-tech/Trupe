
import asyncio
from unittest.mock import AsyncMock, patch

from backend.brain.context_planner import create_context_aware_plan


async def test_context_is_passed():
    history = [
        {
            "role": "user",
            "content": "Research Python courses."
        },
        {
            "role": "assistant",
            "content": "I have created a research plan."
        }
    ]

    mock_plan = {
        "original_request": "placeholder",
        "total_tasks": 2,
        "tasks": [],
        "execution_order": []
    }

    with patch(
        "backend.brain.context_planner.create_dependency_plan",
        new_callable=AsyncMock,
        return_value=mock_plan
    ) as mock_planner:

        result = await create_context_aware_plan(
            "Add a weekly study schedule to that plan.",
            history
        )

        mock_planner.assert_awaited_once()

        contextual_request = mock_planner.call_args.args[0]

        assert "Research Python courses." in contextual_request
        assert "Add a weekly study schedule" in contextual_request

        assert (
            result["original_request"]
            == "Add a weekly study schedule to that plan."
        )

    print("PASS: Conversation context is passed correctly")


async def test_empty_request():
    try:
        await create_context_aware_plan("", [])
        assert False, "Empty request was accepted."
    except ValueError as error:
        assert "cannot be empty" in str(error)

    print("PASS: Empty request rejection")


async def test_invalid_history():
    try:
        await create_context_aware_plan(
            "Create a study schedule",
            "invalid history"
        )
        assert False, "Invalid history was accepted."
    except ValueError as error:
        assert "must be a list" in str(error)

    print("PASS: Invalid conversation history rejection")


async def test_empty_history():
    mock_plan = {
        "original_request": "placeholder",
        "total_tasks": 1,
        "tasks": [
            {
                "task_id": "task_1",
                "action": "general_task",
                "description": "Create a study schedule",
                "depends_on": [],
                "status": "pending"
            }
        ],
        "execution_order": ["task_1"]
    }

    with patch(
        "backend.brain.context_planner.create_dependency_plan",
        new_callable=AsyncMock,
        return_value=mock_plan
    ) as mock_planner:

        result = await create_context_aware_plan(
            "Create a study schedule",
            []
        )

        contextual_request = mock_planner.call_args.args[0]

        assert contextual_request == "Create a study schedule"
        assert result["total_tasks"] == 1

    print("PASS: Planning without previous context")


async def main():
    print("\nTRUPE Context Planner Tests")
    print("---------------------------")

    await test_context_is_passed()
    await test_empty_request()
    await test_invalid_history()
    await test_empty_history()

    print("\nAll Context Planner Tests: PASS")


if __name__ == "__main__":
    asyncio.run(main())
