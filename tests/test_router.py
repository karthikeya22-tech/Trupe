
from backend.brain.router import route_intent


def test_router():

    test_cases = [
        ("question", "llm"),
        ("personal_information", "memory"),
        ("memory_view", "memory"),
        ("memory_delete", "memory"),
        ("system_command", "tools"),
        ("task_request", "task"),

        # Additional validation tests
        ("QUESTION", "llm"),
        ("  task_request  ", "task"),
        ("unknown_intent", "llm"),
        ("", "llm"),
        (None, "llm"),
        (123, "llm")
    ]

    passed = 0

    for intent, expected in test_cases:
        actual = route_intent(intent)

        if actual == expected:
            passed += 1
            print(f"PASS: {intent} -> {actual}")
        else:
            print(
                f"FAIL: {intent} | "
                f"Expected: {expected}, Got: {actual}"
            )

    print(f"\nResults: {passed}/{len(test_cases)} tests passed")

    assert passed == len(test_cases), "Some router tests failed!"


if __name__ == "__main__":
    test_router()
