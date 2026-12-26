
import asyncio

from backend.brain.dependency_planner import create_dependency_plan


async def main():
    request = "Open Chrome and then open Notepad."

    print("\nTRUPE V3 Dependency Planning Test")
    print("---------------------------------")
    print("Request:", request)

    plan = await create_dependency_plan(request)

    print("\nTotal tasks:", plan["total_tasks"])

    for task in plan["tasks"]:
        print(f"\nTask ID: {task['task_id']}")
        print("Action:", task["action"])
        print("Description:", task["description"])
        print("Depends on:", task["depends_on"])
        print("Status:", task["status"])

    print("\nExecution Order:")

    for index, task_id in enumerate(
        plan["execution_order"], start=1
    ):
        print(f"{index}. {task_id}")

    # Validation checks
    assert plan["total_tasks"] == 2

    assert all(
        task["action"] == "open_application"
        for task in plan["tasks"]
    ), "Application-opening action was not recognized."

    assert plan["tasks"][0]["depends_on"] == []

    assert plan["tasks"][1]["task_id"] in plan["execution_order"]

    assert plan["execution_order"][0] == plan["tasks"][0]["task_id"]

    assert (
        plan["tasks"][0]["task_id"]
        in plan["tasks"][1]["depends_on"]
    ), "Notepad must depend on Chrome."

    print("\nTRUPE V3 Application Recognition: PASS")


if __name__ == "__main__":
    asyncio.run(main())
