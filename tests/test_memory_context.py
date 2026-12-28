import gc
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from backend.memory.context_builder import build_memory_context
from backend.memory.personal_memory import (
    add_memory,
    initialize_personal_memory,
)
from backend.brain.agent import run_agent


class TestMemoryContext(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_directory.name) / "memory.db"
        initialize_personal_memory(self.db_path)

    def tearDown(self):
        gc.collect()
        self.temp_directory.cleanup()

    def test_empty_memory_database(self):
        context = build_memory_context(
            "What is my name?",
            db_path=self.db_path,
        )
        self.assertEqual(context["text"], "")
        self.assertEqual(context["count"], 0)

    def test_context_contains_only_relevant_memories(self):
        add_memory(
            "profile", "name", "Karthikeya", 0.99, self.db_path
        )
        add_memory(
            "education", "education",
            "Computer Science student", 0.95, self.db_path
        )

        context = build_memory_context(
            "What is my name?",
            db_path=self.db_path,
        )

        self.assertEqual(context["count"], 1)
        self.assertIn("Karthikeya", context["text"])
        self.assertNotIn("Computer Science", context["text"])

    def test_maximum_memory_limit(self):
        for index in range(5):
            add_memory(
                "education",
                f"course_{index}",
                f"Computer Science course {index}",
                0.9,
                self.db_path,
            )

        context = build_memory_context(
            "What course am I studying?",
            limit=2,
            db_path=self.db_path,
        )

        self.assertEqual(context["count"], 2)

    def test_context_budget_limit(self):
        add_memory(
            "profile", "name",
            "A very long personal name that should consume the budget",
            0.99,
            self.db_path,
        )

        context = build_memory_context(
            "What is my name?",
            context_budget=20,
            db_path=self.db_path,
        )

        self.assertLessEqual(
            context["budget_used"],
            context["budget_limit"],
        )
        self.assertEqual(context["count"], 0)

    def test_alias_and_category_selection(self):
        add_memory(
            "career", "career_goal", "AI engineer",
            0.96, self.db_path
        )
        add_memory(
            "preference", "favorite_programming_language",
            "Python", 0.95, self.db_path
        )

        career_context = build_memory_context(
            "What career am I aiming for?",
            db_path=self.db_path,
        )
        preference_context = build_memory_context(
            "What is my favourite programming language?",
            db_path=self.db_path,
        )

        self.assertIn("AI engineer", career_context["text"])
        self.assertIn("Python", preference_context["text"])

    @patch(
        "backend.brain.agent.generate_tool_call_response",
        new_callable=AsyncMock,
    )
    async def test_agent_integration_with_built_context(self, mock_llm):
        add_memory(
            "preference",
            "favorite_programming_language",
            "Python",
            0.95,
            self.db_path,
        )
        memory_context = build_memory_context(
            "What is my favourite programming language?",
            db_path=self.db_path,
        )["text"]
        mock_llm.return_value = {
            "content": "Your favourite programming language is Python.",
        }

        result = await run_agent(
            "What is my favourite programming language?",
            personal_context=memory_context,
        )

        self.assertEqual(result["status"], "success")
        messages = mock_llm.await_args.kwargs["messages"]
        self.assertTrue(any(
            "Relevant personal memories" in message["content"]
            for message in messages
            if message["role"] == "system"
        ))


if __name__ == "__main__":
    unittest.main()
