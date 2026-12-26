
import unittest

from backend.brain.tool_registry import (
    get_available_tools,
    get_tool_definition,
    is_tool_registered,
    validate_tool_arguments
)


class TestToolRegistry(unittest.TestCase):

    def test_available_tools(self):
        tools = get_available_tools()

        self.assertEqual(len(tools), 1)
        self.assertEqual(
            tools[0]["function"]["name"],
            "open_application"
        )

    def test_registered_tool(self):
        self.assertTrue(
            is_tool_registered("open_application")
        )

    def test_unknown_tool(self):
        self.assertFalse(
            is_tool_registered("delete_files")
        )

    def test_get_tool_definition(self):
        tool = get_tool_definition("open_application")

        self.assertIsNotNone(tool)
        self.assertEqual(tool["name"], "open_application")

    def test_valid_arguments(self):
        valid, message = validate_tool_arguments(
            "open_application",
            {"application": "chrome"}
        )

        self.assertTrue(valid)

    def test_invalid_application(self):
        valid, message = validate_tool_arguments(
            "open_application",
            {"application": "unknown_app"}
        )

        self.assertFalse(valid)

    def test_invalid_tool(self):
        valid, message = validate_tool_arguments(
            "delete_files",
            {"application": "chrome"}
        )

        self.assertFalse(valid)


if __name__ == "__main__":
    unittest.main()
