
import unittest
from unittest.mock import AsyncMock, patch

from backend.brain.agent import run_agent


class TestTrupeAgent(unittest.IsolatedAsyncioTestCase):

    @patch("backend.brain.agent.generate_tool_call_response",
           new_callable=AsyncMock)
    async def test_normal_response(self, mock_llm):

        mock_llm.return_value = {
            "content": "Hello! I am TRUPE."
        }

        result = await run_agent("Hello")

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["response"], "Hello! I am TRUPE.")
        self.assertEqual(result["tool_calls"], [])

    @patch("backend.brain.agent.execute_tool_call")
    @patch("backend.brain.agent.generate_tool_call_response",
           new_callable=AsyncMock)
    async def test_tool_execution_and_final_response(
        self, mock_llm, mock_executor
    ):

        mock_llm.side_effect = [
            {
                "role": "assistant",
                "tool_calls": [
                    {
                        "id": "call_123",
                        "type": "function",
                        "function": {
                            "name": "open_application",
                            "arguments": '{"application": "chrome"}'
                        }
                    }
                ]
            },
            {
                "content": "Chrome has been opened successfully."
            }
        ]

        mock_executor.return_value = {
            "status": "completed",
            "result": "Successfully launched chrome."
        }

        result = await run_agent("Open Chrome")

        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["tool_calls"]), 1)
        self.assertEqual(
            result["tool_calls"][0]["status"],
            "completed"
        )
        self.assertEqual(mock_executor.call_count, 1)
        self.assertEqual(mock_llm.call_count, 2)

    async def test_empty_message(self):

        with self.assertRaises(ValueError):
            await run_agent("")

    async def test_invalid_iteration_limit(self):

        with self.assertRaises(ValueError):
            await run_agent("Open Chrome", max_iterations=0)

    @patch("backend.brain.agent.generate_tool_call_response",
           new_callable=AsyncMock)
    async def test_iteration_limit(self, mock_llm):

        mock_llm.return_value = {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": "call_123",
                    "type": "function",
                    "function": {
                        "name": "open_application",
                        "arguments": '{"application": "chrome"}'
                    }
                }
            ]
        }

        with patch(
            "backend.brain.agent.execute_tool_call",
            return_value={
                "status": "completed",
                "result": "Successfully launched chrome."
            }
        ):

            result = await run_agent(
                "Open Chrome",
                max_iterations=2
            )

        self.assertEqual(
            result["status"],
            "iteration_limit_reached"
        )
        self.assertEqual(mock_llm.call_count, 2)


if __name__ == "__main__":
    unittest.main()
