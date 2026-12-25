
from backend.brain.intent import detect_intent


def test_intent_detection():
    test_cases = [
        ("What is Python?", "question"),
        ("My name is Karthikeya", "personal_information"),
        ("Show my memory", "memory_view"),
        ("Forget my name", "memory_delete"),
        ("Open Chrome", "system_command"),
        ("Help me build a project", "task_request")
    ]

    for message, expected in test_cases:
        actual = detect_intent(message)

        print(f"Message: {message}")
        print(f"Expected: {expected}")
        print(f"Actual: {actual}")

        assert actual == expected, (
            f"Intent mismatch for: {message}"
        )

        print("Result: PASS\n")


if __name__ == "__main__":
    test_intent_detection()
