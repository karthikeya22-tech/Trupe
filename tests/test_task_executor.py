
from backend.brain.task_executor import execute_task


def test_task_executor():

    request = "Open Notepad and then open Calculator"

    report = execute_task(request)

    print("\nTRUPE Task Execution Report")
    print("--------------------------")

    print("Original request:", report["original_request"])
    print("Total steps:", report["total_steps"])
    print("Completed steps:", report["completed_steps"])

    for item in report["results"]:
        print(f"\nStep {item['step']}: {item['instruction']}")
        print("Status:", item["status"])
        print("Result:", item["result"])

    assert report["total_steps"] == 2
    assert report["completed_steps"] == 2

    print("\nTask executor test: PASS")


if __name__ == "__main__":
    test_task_executor()
