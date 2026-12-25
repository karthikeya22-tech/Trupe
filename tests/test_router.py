
from backend.brain.router import route_intent


def test_brain_router():

    test_cases = [
        ("question", "llm"),
        ("personal_information", "memory"),
        ("memory_view", "memory"),
        ("memory_delete", "memory"),
        ("system_command", "tools"),
        ("task_request", "task")
    ]

    for intent, expected in test_cases:
        actual = route_intent(intent)

        print(f"Intent: {intent}")
        print(f"Expected route: {expected}")
        print(f"Actual route: {actual}")

        assert actual == expected

        print("Result: PASS\n")


if __name__ == "__main__":
    test_brain_router()
