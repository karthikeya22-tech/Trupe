
from backend.brain.task_planner import create_task_plan


def test_task_planner():

    request = "Open Notepad and then open Calculator"

    plan = create_task_plan(request)

    print("\nGenerated Task Plan")
    print("-------------------")

    print("Original request:", plan["original_request"])
    print("Total steps:", plan["total_steps"])

    for step in plan["steps"]:
        print(
            f"Step {step['step']}: "
            f"{step['instruction']} "
            f"-> {step['intent']}"
        )

    assert plan["total_steps"] == 2

    assert plan["steps"][0]["intent"] == "system_command"
    assert plan["steps"][1]["intent"] == "system_command"

    print("\nTask planner test: PASS")


if __name__ == "__main__":
    test_task_planner()
