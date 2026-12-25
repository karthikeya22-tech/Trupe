
from unittest.mock import patch

from backend.brain.task_executor import execute_task


def test_successful_execution():
    """Test when all task steps execute successfully."""

    with patch(
        "backend.brain.task_executor.handle_system_command",
        return_value="Successfully launched application."
    ):
        report = execute_task(
            "Open Notepad and then open Calculator"
        )

    assert report["total_steps"] == 2
    assert report["completed_steps"] == 2
    assert report["failed_steps"] == 0
    assert report["unsupported_steps"] == 0
    assert report["overall_status"] == "completed"

    print("PASS: Successful execution")


def test_partial_failure():
    """Test whether execution continues after a step fails."""

    with patch(
        "backend.brain.task_executor.handle_system_command",
        side_effect=[
            "Application could not be launched.",
            "Successfully launched calculator."
        ]
    ):
        report = execute_task(
            "Open Notepad and then open Calculator"
        )

    assert report["total_steps"] == 2
    assert report["completed_steps"] == 1
    assert report["failed_steps"] == 1
    assert report["overall_status"] == "partially_completed"

    print("PASS: Partial failure handling")


def test_unsupported_task():
    """Test handling of unsupported task intents."""

    report = execute_task("Explain neural networks")

    assert report["total_steps"] == 1
    assert report["completed_steps"] == 0
    assert report["unsupported_steps"] == 1
    assert report["overall_status"] == "unsupported"

    print("PASS: Unsupported task handling")


def run_all_tests():
    test_successful_execution()
    test_partial_failure()
    test_unsupported_task()

    print("\nAll Task Executor V2 tests passed!")


if __name__ == "__main__":
    run_all_tests()
