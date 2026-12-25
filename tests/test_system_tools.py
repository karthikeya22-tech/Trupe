
from backend.tools.system_tools import open_application


def test_application_launch():

    print("Testing Notepad...")
    result = open_application("notepad")
    print(result)

    print("\nTesting Calculator...")
    result = open_application("calculator")
    print(result)

    print("\nTesting File Explorer...")
    result = open_application("file explorer")
    print(result)


if __name__ == "__main__":
    test_application_launch()
