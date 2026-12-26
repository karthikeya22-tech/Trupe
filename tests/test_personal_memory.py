import tempfile
import gc
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from backend.memory.extractor import (
    extract_facts,
    extract_memory_candidates,
)
from backend.memory.personal_memory import (
    add_memory,
    clear_memories,
    delete_memory,
    initialize_personal_memory,
    list_memories,
    retrieve_relevant_memories,
    update_memory,
)
from backend.memory import personal_memory
from backend.memory import store
from backend.brain.agent import run_agent
from backend.main import (
    MemoryCreateRequest,
    MemoryUpdateRequest,
    create_memory,
    get_memories,
    change_memory,
    remove_memory,
    remove_all_memories,
)


class TestPersonalMemory(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_directory.name) / "memory.db"
        initialize_personal_memory(self.db_path)

    def tearDown(self):
        gc.collect()
        self.temp_directory.cleanup()

    def test_memory_extraction(self):
        candidates = extract_memory_candidates(
            "My name is Karthikeya. I am a Computer Science student."
        )
        keys = {(item["category"], item["key"]) for item in candidates}
        self.assertIn(("profile", "name"), keys)
        self.assertIn(("education", "education"), keys)
        self.assertEqual(
            extract_facts("My favourite programming language is Python")
            ["favorite_language"],
            "Python",
        )

    def test_memory_creation_and_duplicate_prevention(self):
        first = add_memory(
            "preference",
            "Favorite Programming Language",
            "Java",
            0.9,
            self.db_path,
        )
        second = add_memory(
            "preference",
            "favorite_programming_language",
            "Java",
            0.9,
            self.db_path,
        )
        self.assertEqual(first["memory_id"], second["memory_id"])
        self.assertEqual(len(list_memories(db_path=self.db_path)), 1)

    def test_memory_update(self):
        memory = add_memory(
            "preference",
            "favorite_programming_language",
            "Java",
            db_path=self.db_path,
        )
        updated = update_memory(
            memory["memory_id"],
            value="Python",
            db_path=self.db_path,
        )
        self.assertEqual(updated["value"], "Python")

        candidates = extract_memory_candidates(
            "I now prefer Python over Java."
        )
        for candidate in candidates:
            add_memory(
                candidate["category"],
                candidate["key"],
                candidate["value"],
                candidate["confidence"],
                self.db_path,
            )
        memories = retrieve_relevant_memories(
            "What is my favourite programming language?",
            db_path=self.db_path,
        )
        self.assertEqual(memories[0]["value"], "Python")

    def test_retrieval_and_cross_session_access(self):
        add_memory(
            "education",
            "education",
            "Computer Science student",
            db_path=self.db_path,
        )
        add_memory(
            "career",
            "career_goal",
            "AI Engineer",
            db_path=self.db_path,
        )

        session_a = retrieve_relevant_memories(
            "What am I studying?",
            db_path=self.db_path,
        )
        session_b = retrieve_relevant_memories(
            "What career am I aiming for?",
            db_path=self.db_path,
        )
        self.assertTrue(any(
            memory["key"] == "education"
            for memory in session_a
        ))
        self.assertTrue(any(
            memory["key"] == "career_goal"
            for memory in session_b
        ))

    def test_persistence_and_deletion(self):
        memory = add_memory(
            "profile",
            "name",
            "Karthikeya",
            db_path=self.db_path,
        )
        initialize_personal_memory(self.db_path)
        self.assertEqual(
            list_memories(db_path=self.db_path)[0]["value"],
            "Karthikeya",
        )
        self.assertTrue(
            delete_memory(memory["memory_id"], self.db_path)
        )
        self.assertEqual(clear_memories(self.db_path), 0)

    def test_clearing_memory_preserves_conversations(self):
        conversation_db = Path(self.temp_directory.name) / "conversation.db"
        original_db_path = store.DB_PATH
        store.DB_PATH = conversation_db
        try:
            store.initialize_memory()
            store.save_message("session-a", "user", "Hello")
            store.save_message("session-a", "assistant", "Hi")
            add_memory(
                "profile",
                "name",
                "Karthikeya",
                db_path=self.db_path,
            )
            clear_memories(self.db_path)
            self.assertEqual(
                store.get_history("session-a"),
                [
                    {"role": "user", "content": "Hello"},
                    {"role": "assistant", "content": "Hi"},
                ],
            )
        finally:
            store.DB_PATH = original_db_path

    @patch(
        "backend.brain.agent.generate_tool_call_response",
        new_callable=AsyncMock,
    )
    async def test_agent_receives_personal_memory_context(
        self,
        mock_llm,
    ):
        mock_llm.return_value = {
            "content": "Your favourite language is Python.",
        }
        result = await run_agent(
            "What is my favourite programming language?",
            personal_context=(
                "- preference/favorite_programming_language: "
                "Python (confidence 0.95)"
            ),
        )
        self.assertEqual(result["status"], "success")
        messages = mock_llm.await_args.kwargs["messages"]
        self.assertTrue(any(
            "Relevant personal memories" in message["content"]
            for message in messages
            if message["role"] == "system"
        ))

    async def test_memory_management_api(self):
        original_db_path = personal_memory.DB_PATH
        personal_memory.DB_PATH = self.db_path
        try:
            created = await create_memory(MemoryCreateRequest(
                category="profile",
                key="name",
                value="Karthikeya",
            ))
            memory_id = created["memory"]["memory_id"]

            listed = await get_memories()
            self.assertEqual(listed["count"], 1)

            changed = await change_memory(
                memory_id,
                MemoryUpdateRequest(value="Karthik"),
            )
            self.assertEqual(
                changed["memory"]["value"],
                "Karthik",
            )

            removed = await remove_memory(memory_id)
            self.assertEqual(removed["status"], "success")

            await create_memory(MemoryCreateRequest(
                category="profile",
                key="name",
                value="Karthikeya",
            ))
            cleared = await remove_all_memories()
            self.assertEqual(cleared["deleted_count"], 1)
        finally:
            personal_memory.DB_PATH = original_db_path


if __name__ == "__main__":
    unittest.main()
