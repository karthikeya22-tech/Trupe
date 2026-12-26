
import asyncio
from unittest.mock import AsyncMock, patch

from backend.brain.dependency_planner import create_dependency_plan


async def test_valid_dependencies():
    mock_plan = {
        "tasks": [
            {
                "task_id": "task_1",
                "action": "research",
                "description": "Search for Python courses",
                "depends_on": []
            },
            {
                "task_id": "task_2",
                "action": "planning",
                "description": "Prepare a learning plan",
                "depends_on": ["task_1"]
            },
            {
                "task_id": "task_3",
                "action": "documentation",
                "description": "Document the learning plan",
                "depends_on": ["task_2"]
            }
        ]
    }

    with patch(
        "backend.brain.dependency_planner.generate_json_response",
        new_callable=AsyncMock,
        return_value=mock_plan
    ):
        result = await create_dependency_plan(
            "Research Python courses and prepare a learning plan"
        )

    assert result["total_tasks"] == 3
    assert result["execution_order"] == [
        "task_1", "task_2", "task_3"
    ]

    print("PASS: Valid dependency planning")


async def test_missing_dependency():
    mock_plan = {
        "tasks": [
            {
                "task_id": "task_1",
                "action": "research",
                "description": "Research courses",
                "depends_on": ["task_99"]
            }
        ]
    }

    with patch(
        "backend.brain.dependency_planner.generate_json_response",
        new_callable=AsyncMock,
        return_value=mock_plan
    ):
        try:
            await create_dependency_plan("Research courses")
            assert False, "Missing dependency was accepted."
        except ValueError as error:
            assert "Unknown dependency" in str(error)

    print("PASS: Missing dependency rejection")


async def test_duplicate_task_ids():
    mock_plan = {
        "tasks": [
            {
                "task_id": "task_1",
                "action": "research",
                "description": "Research courses",
                "depends_on": []
            },
            {
                "task_id": "task_1",
                "action": "planning",
                "description": "Prepare a plan",
                "depends_on": []
            }
        ]
    }

    with patch(
        "backend.brain.dependency_planner.generate_json_response",
        new_callable=AsyncMock,
        return_value=mock_plan
    ):
        try:
            await create_dependency_plan("Prepare a plan")
            assert False, "Duplicate task IDs were accepted."
        except ValueError as error:
            assert "Duplicate task ID" in str(error)

    print("PASS: Duplicate task ID rejection")


async def test_circular_dependencies():
    mock_plan = {
        "tasks": [
            {
                "task_id": "task_1",
                "action": "research",
                "description": "Research courses",
                "depends_on": ["task_2"]
            },
            {
                "task_id": "task_2",
                "action": "planning",
                "description": "Prepare a plan",
                "depends_on": ["task_1"]
            }
        ]
    }

    with patch(
        "backend.brain.dependency_planner.generate_json_response",
        new_callable=AsyncMock,
        return_value=mock_plan
    ):
        try:
            await create_dependency_plan("Prepare a plan")
            assert False, "Circular dependencies were accepted."
        except ValueError as error:
            assert "Circular dependency" in str(error)

    print("PASS: Circular dependency detection")


async def test_empty_request():
    try:
        await create_dependency_plan("")
        assert False, "Empty request was accepted."
    except ValueError as error:
        assert "cannot be empty" in str(error)

    print("PASS: Empty request rejection")


async def main():
    print("\nTRUPE Dependency Planner Tests")
    print("--------------------------------")

    await test_valid_dependencies()
    await test_missing_dependency()
    await test_duplicate_task_ids()
    await test_circular_dependencies()
    await test_empty_request()

    print("\nAll Dependency Planner Tests: PASS")


if __name__ == "__main__":
    asyncio.run(main())
