
import asyncio

from backend.brain.llm_planner import create_llm_task_plan


async def main():

    request = "Open Chrome and then open Notepad"

    plan = await create_llm_task_plan(request)

    print("\nTRUPE LLM Task Plan")
    print("-------------------")

    print("Original request:", plan["original_request"])
    print("Total steps:", plan["total_steps"])

    for task in plan["tasks"]:
        print(f"\nStep {task['step']}")
        print("Action:", task["action"])
        print("Target:", task["target"])
        print("Description:", task["description"])

    assert plan["total_steps"] == 2
    assert plan["tasks"][0]["target"] == "chrome"
    assert plan["tasks"][1]["target"] == "notepad"

    print("\nLLM Task Planner Test: PASS")


if __name__ == "__main__":
    asyncio.run(main())
