
import unittest
from unittest.mock import patch

from backend.brain.dynamic_tool_executor import (
    execute_dynamic_tool,
    execute_tool_call
)


class TestDynamicToolExecutor(unittest.TestCase):

    @patch(
        "backend.brain.dynamic_tool_executor.handle_system_command"
    )
    def test_successful_application_launch(self, mock_handler):

        mock_handler.return_value = "Successfully launched chrome."

        result = execute_dynamic_tool(
            "open_application",
            {"application": "chrome"}
        )

        self.assertEqual(result["status"], "completed")
        mock_handler.assert_called_once_with("chrome")

    @patch(
        "backend.brain.dynamic_tool_executor.handle_system_command"
    )
    def test_failed_application_launch(self, mock_handler):

        mock_handler.return_value = "Application could not be launched."

        result = execute_dynamic_tool(
            "open_application",
            {"application": "chrome"}
        )

        self.assertEqual(result["status"], "failed")

    @patch(
        "backend.brain.dynamic_tool_executor.handle_system_command"
    )
    def test_unsupported_application(self, mock_handler):

        result = execute_dynamic_tool(
            "open_application",
            {"application": "unknown_app"}
        )

        self.assertEqual(result["status"], "rejected")
        mock_handler.assert_not_called()

    @patch(
        "backend.brain.dynamic_tool_executor.handle_system_command"
    )
    def test_unregistered_tool(self, mock_handler):

        result = execute_dynamic_tool(
            "delete_files",
            {"path": "test.txt"}
        )

        self.assertEqual(result["status"], "rejected")
        mock_handler.assert_not_called()

    @patch(
        "backend.brain.dynamic_tool_executor.handle_system_command"
    )
    def test_execute_tool_call(self, mock_handler):

        mock_handler.return_value = "Successfully launched notepad."

        tool_call = {
            "id": "call_123",
            "type": "function",
            "function": {
                "name": "open_application",
                "arguments": '{"application": "notepad"}'
            }
        }

        result = execute_tool_call(tool_call)

        self.assertEqual(result["status"], "completed")
        mock_handler.assert_called_once_with("notepad")

    def test_invalid_tool_call(self):

        result = execute_tool_call({})

        self.assertEqual(result["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
