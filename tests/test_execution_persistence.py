
import os
import tempfile
import unittest
from unittest.mock import patch

from backend.memory import execution_store


class TestExecutionPersistence(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(
            self.temp_dir.name,
            "persistence_test.db"
        )

        self.patcher = patch.object(
            execution_store,
            "DB_PATH",
            self.db_path
        )
        self.patcher.start()

        execution_store.initialize_execution_store()

        self.execution_id = "persistence_test_001"

        self.plan = {
            "original_request": "Open Chrome and then Notepad",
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
            "execution_order": ["task_1", "task_2"],
        }

    def tearDown(self):
        self.patcher.stop()
        self.temp_dir.cleanup()

    def test_execution_survives_retrieval(self):
        execution_store.save_execution_plan(
            self.execution_id,
            self.plan
        )

        first_read = execution_store.get_execution_plan(
            self.execution_id
        )

        second_read = execution_store.get_execution_plan(
            self.execution_id
        )

        self.assertEqual(
            first_read["execution_id"],
            second_read["execution_id"]
        )
        self.assertEqual(
            first_read["plan"],
            second_read["plan"]
        )

    def test_completed_task_state_is_persisted(self):
        execution_store.save_execution_plan(
            self.execution_id,
            self.plan
        )

        execution_store.update_execution_task(
            self.execution_id,
            "task_1",
            "completed",
            result="Chrome opened successfully"
        )

        restored = execution_store.get_execution_plan(
            self.execution_id
        )

        self.assertEqual(
            restored["task_states"]["task_1"]["status"],
            "completed"
        )

        self.assertEqual(
            restored["task_states"]["task_1"]["result"],
            "Chrome opened successfully"
        )

    def test_approval_id_is_persisted(self):
        execution_store.save_execution_plan(
            self.execution_id,
            self.plan
        )

        execution_store.update_execution_task(
            self.execution_id,
            "task_1",
            "awaiting_approval",
            result="Waiting for approval",
            approval_id="approval_test_123"
        )

        restored = execution_store.get_execution_plan(
            self.execution_id
        )

        self.assertEqual(
            restored["task_states"]["task_1"]["approval_id"],
            "approval_test_123"
        )

    def test_execution_status_is_persisted(self):
        execution_store.save_execution_plan(
            self.execution_id,
            self.plan
        )

        execution_store.update_execution_status(
            self.execution_id,
            "running"
        )

        restored = execution_store.get_execution_plan(
            self.execution_id
        )

        self.assertEqual(restored["status"], "running")


if __name__ == "__main__":
    unittest.main()
