
from backend.brain.intent import detect_intent


def test_intent_detection():

    test_cases = [
        # Memory viewing
        ("What do you remember about me?", "memory_view"),
        ("Tell me what you remember about me", "memory_view"),
        ("Show my profile", "memory_view"),

        # Memory deletion
        ("Forget my name", "memory_delete"),
        ("Delete all my memories", "memory_delete"),
        ("Clear my profile", "memory_delete"),

        # Personal information
        ("My name is Karthikeya", "personal_information"),
        ("I am learning Python", "personal_information"),
        ("I want to become an AI Engineer", "personal_information"),
        ("I prefer Python over Java", "personal_information"),

        # System commands
        ("Open Notepad", "system_command"),
        ("Could you please launch Chrome?", "system_command"),
        ("Close Calculator", "system_command"),

        # Task requests
        ("Help me develop an AI chatbot", "task_request"),
        ("Create a website", "task_request"),
        ("Write code for a calculator", "task_request"),
        ("Make a plan", "task_request"),

        # General questions
        ("Explain neural networks", "question"),
        ("What is Python?", "question"),
    ]

    passed = 0

    for message, expected in test_cases:
        actual = detect_intent(message)

        if actual == expected:
            passed += 1
            print(f"PASS: {message}")
        else:
            print(
                f"FAIL: {message} | "
                f"Expected: {expected}, Got: {actual}"
            )

    print(f"\nResults: {passed}/{len(test_cases)} tests passed")

    assert passed == len(test_cases), "Some intent tests failed!"


if __name__ == "__main__":
    test_intent_detection()
