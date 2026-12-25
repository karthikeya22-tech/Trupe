
from backend.tools.command_handler import (
    extract_application,
    handle_system_command
)


def test_application_extraction():

    test_cases = [
        ("Open Notepad", "notepad"),
        ("Launch Calculator", "calculator"),
        ("Open Chrome", "chrome"),
        ("Start File Explorer", "file explorer"),
        ("Open CMD", "command prompt")
    ]

    for message, expected in test_cases:
        actual = extract_application(message)

        print(f"Input: {message}")
        print(f"Expected: {expected}")
        print(f"Actual: {actual}")

        assert actual == expected

        print("Result: PASS\n")


if __name__ == "__main__":
    test_application_extraction()
