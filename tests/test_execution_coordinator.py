
import unittest
from unittest.mock import AsyncMock, patch

from backend.brain.execution_coordinator import execute_dependency_plan
from backend.brain.approval_manager import (
    create_approval_request,
    decide_approval,
    clear_approval_requests,
)


class TestExecutionCoordinator(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        clear_approval_requests()

    def make_plan(self, tasks):
        return {
            "original_request": "Test request",
            "total_tasks": len(tasks),
            "tasks": tasks,
            "execution_order": [
                task["task_id"] for task in tasks
            ],
        }

    @patch("backend.brain.execution_coordinator.handle_system_command")
    @patch(
        "backend.brain.execution_coordinator.create_dependency_plan",
        new_callable=AsyncMock,
    )
    async def test_successful_execution(self, mock_plan, mock_handler):
        tasks = [{
            "task_id": "task_1",
            "action": "open_application",
            "description": "Open Notepad",
            "depends_on": [],
        }]

        mock_plan.return_value = self.make_plan(tasks)
        mock_handler.return_value = "Successfully launched Notepad"

        result = await execute_dependency_plan("Open Notepad")

        self.assertEqual(result["completed"], 1)
        self.assertEqual(result["results"][0]["status"], "completed")
        mock_handler.assert_called_once_with("notepad")

    @patch("backend.brain.execution_coordinator.handle_system_command")
    @patch(
        "backend.brain.execution_coordinator.create_dependency_plan",
        new_callable=AsyncMock,
    )
    async def test_dependent_task_runs_after_success(
        self, mock_plan, mock_handler
    ):
        tasks = [
            {
                "task_id": "task_1",
                "action": "open_application",
                "description": "Open Notepad",
                "depends_on": [],
            },
            {
                "task_id": "task_2",
                "action": "open_application",
                "description": "Open Calculator",
                "depends_on": ["task_1"],
            },
        ]

        mock_plan.return_value = self.make_plan(tasks)
        mock_handler.return_value = "Successfully launched application"

        result = await execute_dependency_plan("Open two applications")

        self.assertEqual(result["completed"], 2)
        self.assertEqual(mock_handler.call_count, 2)

    @patch("backend.brain.execution_coordinator.handle_system_command")
    @patch(
        "backend.brain.execution_coordinator.create_dependency_plan",
        new_callable=AsyncMock,
    )
    async def test_failed_dependency_blocks_next_task(
        self, mock_plan, mock_handler
    ):
        tasks = [
            {
                "task_id": "task_1",
                "action": "open_application",
                "description": "Open Notepad",
                "depends_on": [],
            },
            {
                "task_id": "task_2",
                "action": "open_application",
                "description": "Open Calculator",
                "depends_on": ["task_1"],
            },
        ]

        mock_plan.return_value = self.make_plan(tasks)
        mock_handler.return_value = "Application launch failed"

        result = await execute_dependency_plan("Open applications")

        self.assertEqual(result["results"][0]["status"], "failed")
        self.assertEqual(result["results"][1]["status"], "blocked")
        mock_handler.assert_called_once()

    @patch(
        "backend.brain.execution_coordinator.create_dependency_plan",
        new_callable=AsyncMock,
    )
    async def test_high_risk_task_requests_approval(self, mock_plan):
        tasks = [{
            "task_id": "task_1",
            "action": "delete_file",
            "description": "Delete an old file",
            "depends_on": [],
        }]

        mock_plan.return_value = self.make_plan(tasks)

        result = await execute_dependency_plan("Delete an old file")

        self.assertEqual(result["awaiting_approval"], 1)
        self.assertEqual(
            result["results"][0]["status"],
            "awaiting_approval",
        )
        self.assertEqual(len(result["approval_requests"]), 1)

    @patch("backend.brain.execution_coordinator.handle_system_command")
    @patch(
        "backend.brain.execution_coordinator.create_dependency_plan",
        new_callable=AsyncMock,
    )
    async def test_rejected_approval_prevents_execution(
        self, mock_plan, mock_handler
    ):
        task = {
            "task_id": "task_1",
            "action": "delete_file",
            "description": "Delete an old file",
            "depends_on": [],
        }

        mock_plan.return_value = self.make_plan([task])

        approval = create_approval_request(task)
        decide_approval(approval["approval_id"], "rejected")

        result = await execute_dependency_plan(
            "Delete an old file",
            {"task_1": approval["approval_id"]},
        )

        self.assertEqual(
            result["results"][0]["status"],
            "approval_denied",
        )
        mock_handler.assert_not_called()

    @patch("backend.brain.execution_coordinator.handle_system_command")
    @patch(
        "backend.brain.execution_coordinator.create_dependency_plan",
        new_callable=AsyncMock,
    )
    async def test_unsupported_action_never_executes(
        self, mock_plan, mock_handler
    ):
        tasks = [{
            "task_id": "task_1",
            "action": "unknown_action",
            "description": "Perform an unknown operation",
            "depends_on": [],
        }]

        mock_plan.return_value = self.make_plan(tasks)

        result = await execute_dependency_plan("Unknown operation")

        self.assertEqual(result["awaiting_approval"], 1)
        mock_handler.assert_not_called()

    @patch(
        "backend.brain.execution_coordinator.create_dependency_plan",
        new_callable=AsyncMock,
    )
    async def test_invalid_approval_id_is_rejected(self, mock_plan):
        tasks = [{
            "task_id": "task_1",
            "action": "delete_file",
            "description": "Delete an old file",
            "depends_on": [],
        }]

        mock_plan.return_value = self.make_plan(tasks)

        result = await execute_dependency_plan(
            "Delete an old file",
            {"task_1": "invalid-approval-id"},
        )

        self.assertEqual(
            result["results"][0]["status"],
            "approval_invalid",
        )

    @patch("backend.brain.execution_coordinator.handle_system_command")
    @patch(
        "backend.brain.execution_coordinator.create_dependency_plan",
        new_callable=AsyncMock,
    )
    async def test_approved_task_still_respects_allowlist(
        self, mock_plan, mock_handler
    ):
        task = {
            "task_id": "task_1",
            "action": "delete_file",
            "description": "Delete an old file",
            "depends_on": [],
        }

        mock_plan.return_value = self.make_plan([task])

        approval = create_approval_request(task)
        decide_approval(approval["approval_id"], "approved")

        result = await execute_dependency_plan(
            "Delete an old file",
            {"task_1": approval["approval_id"]},
        )

        self.assertEqual(
            result["results"][0]["status"],
            "unsupported",
        )
        mock_handler.assert_not_called()

    @patch("backend.brain.execution_coordinator.handle_system_command")
    @patch(
        "backend.brain.execution_coordinator.create_dependency_plan",
        new_callable=AsyncMock,
    )
    async def test_pending_approval_blocks_dependent_task(
        self, mock_plan, mock_handler
    ):
        tasks = [
            {
                "task_id": "task_1",
                "action": "delete_file",
                "description": "Delete an old file",
                "depends_on": [],
            },
            {
                "task_id": "task_2",
                "action": "open_application",
                "description": "Open Notepad",
                "depends_on": ["task_1"],
            },
        ]

        mock_plan.return_value = self.make_plan(tasks)

        result = await execute_dependency_plan(
            "Delete a file and then open Notepad"
        )

        self.assertEqual(
            result["results"][0]["status"],
            "awaiting_approval",
        )
        self.assertEqual(
            result["results"][1]["status"],
            "blocked",
        )
        mock_handler.assert_not_called()

    @patch("backend.brain.execution_coordinator.handle_system_command")
    @patch(
        "backend.brain.execution_coordinator.create_dependency_plan",
        new_callable=AsyncMock,
    )
    async def test_approved_allowlisted_task_executes(
        self, mock_plan, mock_handler
    ):
        task = {
            "task_id": "task_1",
            "action": "open_application",
            "description": "Open Chrome to purchase a product",
            "depends_on": [],
        }

        mock_plan.return_value = self.make_plan([task])
        mock_handler.return_value = "Successfully launched Chrome"

        approval = create_approval_request(task)
        decide_approval(approval["approval_id"], "approved")

        result = await execute_dependency_plan(
            "Open Chrome to purchase a product",
            {"task_1": approval["approval_id"]},
        )

        self.assertEqual(
            result["results"][0]["status"],
            "completed",
        )
        mock_handler.assert_called_once_with("chrome")


if __name__ == "__main__":
    unittest.main()
