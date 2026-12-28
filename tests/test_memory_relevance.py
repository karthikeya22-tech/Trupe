import unittest
from datetime import datetime

from backend.memory.relevance import rank_memories, score_memory


class TestMemoryRelevance(unittest.TestCase):

    def setUp(self):
        self.now = datetime(2026, 1, 1, 12, 0, 0)

    def test_exact_keyword_matching(self):
        memories = [{
            "memory_id": 1,
            "category": "education",
            "key": "education",
            "value": "Computer Science student",
            "confidence": 0.95,
            "updated_at": "2026-01-01 11:00:00",
        }]

        ranked = rank_memories(
            "What am I studying?",
            memories,
            now=self.now,
        )

        self.assertEqual(len(ranked), 1)
        self.assertIn("relevance_score", ranked[0])

    def test_alias_matching(self):
        memories = [{
            "memory_id": 1,
            "category": "preference",
            "key": "favorite_programming_language",
            "value": "Python",
            "confidence": 0.95,
            "updated_at": "2026-01-01 11:00:00",
        }]

        ranked = rank_memories(
            "What is my favourite language?",
            memories,
            now=self.now,
        )

        self.assertEqual(ranked[0]["value"], "Python")

    def test_category_relevance(self):
        career = {
            "memory_id": 1,
            "category": "career",
            "key": "career_goal",
            "value": "AI engineer",
            "confidence": 0.8,
            "updated_at": "2026-01-01 11:00:00",
        }
        education = {
            "memory_id": 2,
            "category": "education",
            "key": "education",
            "value": "Computer Science",
            "confidence": 0.8,
            "updated_at": "2026-01-01 11:00:00",
        }

        ranked = rank_memories(
            "What career goal am I pursuing?",
            [education, career],
            now=self.now,
        )

        self.assertEqual(ranked[0]["category"], "career")

    def test_confidence_based_ranking(self):
        low = {
            "memory_id": 1,
            "category": "education",
            "key": "education",
            "value": "Computer Science",
            "confidence": 0.4,
            "updated_at": "2026-01-01 11:00:00",
        }
        high = {
            "memory_id": 2,
            "category": "education",
            "key": "education",
            "value": "Computer Science",
            "confidence": 0.9,
            "updated_at": "2026-01-01 11:00:00",
        }

        ranked = rank_memories(
            "What course am I studying?",
            [low, high],
            now=self.now,
        )

        self.assertEqual(ranked[0]["memory_id"], 2)

    def test_recency_based_ranking(self):
        older = {
            "memory_id": 1,
            "category": "preference",
            "key": "preference",
            "value": "concise answers",
            "confidence": 0.9,
            "updated_at": "2025-01-01 12:00:00",
        }
        newer = {
            "memory_id": 2,
            "category": "preference",
            "key": "preference",
            "value": "concise answers",
            "confidence": 0.9,
            "updated_at": "2026-01-01 11:59:00",
        }

        ranked = rank_memories(
            "Which answer style do I prefer?",
            [older, newer],
            now=self.now,
        )

        self.assertEqual(ranked[0]["memory_id"], 2)

    def test_irrelevant_memory_is_filtered(self):
        memory = {
            "memory_id": 1,
            "category": "education",
            "key": "education",
            "value": "Computer Science student",
            "confidence": 0.99,
            "updated_at": "2026-01-01 11:00:00",
        }

        ranked = rank_memories(
            "Show me the weather forecast",
            [memory],
            now=self.now,
        )

        self.assertEqual(ranked, [])
        self.assertEqual(
            score_memory("Show me the weather forecast", memory, self.now),
            0.0,
        )


if __name__ == "__main__":
    unittest.main()
