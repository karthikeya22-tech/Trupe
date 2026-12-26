
import asyncio

from backend.brain.context_planner import create_context_aware_plan


async def main():
    history = [
        {
            "role": "user",
            "content": (
                "Research Python courses and prepare "
                "a learning plan based on them."
            )
        },
        {
            "role": "assistant",
            "content": (
                "I have prepared a plan with course research "
                "followed by learning-plan preparation."
            )
        }
    ]

    follow_up = (
        "Add a weekly study schedule to that plan."
    )

    print("\nTRUPE V3 Context-Aware Planning")
    print("--------------------------------")

    plan = await create_context_aware_plan(
        follow_up,
        history
    )

    print("Current request:", follow_up)
    print("\nTotal tasks:", plan["total_tasks"])

    for task in plan["tasks"]:
        print(f"\nTask ID: {task['task_id']}")
        print("Description:", task["description"])
        print("Depends on:", task["depends_on"])

    print("\nExecution order:")

    for index, task_id in enumerate(
        plan["execution_order"], start=1
    ):
        print(f"{index}. {task_id}")

    assert plan["total_tasks"] > 0
    assert len(plan["execution_order"]) == plan["total_tasks"]

    print("\nTRUPE Context-Aware Live Test: PASS")


if __name__ == "__main__":
    asyncio.run(main())
