
import asyncio

from backend.brain.dependency_planner import create_dependency_plan

async def main():
    request = (
        "Research Python courses, prepare a learning plan "
        "based on the courses, and create a study schedule."
    )

    print("\nTRUPE V3 Dependency Planning")
    print("----------------------------")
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

    assert plan["total_tasks"] > 0
    assert len(plan["execution_order"]) == plan["total_tasks"]

    print("\nTRUPE V3 Live Dependency Planning: PASS")

if __name__ == "__main__":
    asyncio.run(main())