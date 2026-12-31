import asyncio

from mcp_agent import (
    SERVER,
    SYSTEM_PROMPT,
    Client,
    run_agent,
    to_ollama_tools,
)

# (instruction, tools we expect the model to use)
TESTS = [
    ("What is 245 multiplied by 18?", {"calculator"}),
    ("Show me what is written in notes.txt", {"read_file"}),
    ("Which file has 'notes' in its name?", {"search_files"}),
    ("Find the file that mentions coffee and summarise it",
     {"search_files", "read_file"}),
    ("In one sentence, what is HTML?", set()),
]


async def main() -> None:
    async with Client(SERVER) as client:
        tools = to_ollama_tools((await client.list_tools()).tools)
        passed = 0

        for instruction, expected in TESTS:
            print(f"\nInstruction: {instruction}")
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": instruction},
            ]
            answer = await run_agent(client, tools, messages)
            print(f"Answer: {answer}")

            used = {
                m["tool_name"]
                for m in messages
                if isinstance(m, dict) and m.get("role") == "tool"
            }
            ok = used == expected
            passed += ok
            print(f"{'PASS' if ok else 'CHECK'}: used {used or 'no tool'}")

        print(f"\n{passed} of {len(TESTS)} matched the expected tools")


if __name__ == "__main__":
    asyncio.run(main())