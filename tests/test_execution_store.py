
import os
import tempfile
import unittest
from unittest.mock import patch

from backend.memory import execution_store


class TestExecutionStore(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_execution.db")

        self.db_patcher = patch.object(
            execution_store, "DB_PATH", self.db_path
        )
        self.db_patcher.start()

        execution_store.initialize_execution_store()

        self.execution_id = "test_execution_001"

        self.plan = {
            "original_request": "Open Chrome and then open Notepad",
            "total_tasks": 2,
            "tasks": [
                {
                    "task_id": "task_1",
                    "action": "open_application",
                    "description": "Open Chrome",
                    "depends_on": [],
                },
                {
                    "task_id": "task_2",
                    "action": "open_application",
                    "description": "Open Notepad",
                    "depends_on": ["task_1"],
                },
            ],
        }

    def tearDown(self):
        self.db_patcher.stop()
        self.temp_dir.cleanup()

    def test_save_and_retrieve_plan(self):
        execution_store.save_execution_plan(
            self.execution_id, self.plan
        )

        saved = execution_store.get_execution_plan(
            self.execution_id
        )

        self.assertIsNotNone(saved)
        self.assertEqual(
            saved["original_request"],
            self.plan["original_request"],
        )
        self.assertEqual(saved["total_tasks"], 2)

    def test_initial_task_states_are_pending(self):
        execution_store.save_execution_plan(
            self.execution_id, self.plan
        )

        saved = execution_store.get_execution_plan(
            self.execution_id
        )

        self.assertEqual(
            saved["task_states"]["task_1"]["status"],
            "pending",
        )
        self.assertEqual(
            saved["task_states"]["task_2"]["status"],
            "pending",
        )

    def test_update_task_status(self):
        execution_store.save_execution_plan(
            self.execution_id, self.plan
        )

        execution_store.update_execution_task(
            self.execution_id,
            "task_1",
            "completed",
            result="Chrome opened successfully",
        )

        saved = execution_store.get_execution_plan(
            self.execution_id
        )

        task = saved["task_states"]["task_1"]

        self.assertEqual(task["status"], "completed")
        self.assertEqual(
            task["result"],
            "Chrome opened successfully",
        )

    def test_update_execution_status(self):
        execution_store.save_execution_plan(
            self.execution_id, self.plan
        )

        execution_store.update_execution_status(
            self.execution_id, "running"
        )

        saved = execution_store.get_execution_plan(
            self.execution_id
        )

        self.assertEqual(saved["status"], "running")

    def test_unknown_execution_returns_none(self):
        saved = execution_store.get_execution_plan(
            "unknown_execution"
        )

        self.assertIsNone(saved)


if __name__ == "__main__":
    unittest.main()
