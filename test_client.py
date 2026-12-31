import asyncio
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(
    command=sys.executable,
    args=[str(Path(__file__).parent / "mcp_server.py")],
)

TESTS = [
    ("calculator", {"expression": "(12 + 8) * 3"}),
    ("read_file", {"path": "notes.txt"}),
    ("search_files", {"query": "notes"}),
    ("search_files", {"query": "coffee", "search_in": "content"}),
    # These three should fail safely
    ("calculator", {"expression": "10 / 0"}),
    ("read_file", {"path": "../mcp_server.py"}),
    ("search_files", {"query": "a", "max_results": 500}),
]


async def main() -> None:
    async with Client(SERVER) as client:
        print("REGISTERED TOOLS")
        for tool in (await client.list_tools()).tools:
            required = tool.input_schema.get("required", [])
            print(f"\n{tool.name}: {tool.description}")
            for name, info in tool.input_schema["properties"].items():
                need = "required" if name in required else "optional"
                print(f"  - {name} ({info.get('type')}, {need})")

        print("\nTOOL CALLS")
        for name, arguments in TESTS:
            result = await client.call_tool(name, arguments)
            status = "ERROR" if result.is_error else "OK"
            text = " | ".join(
                block.text for block in result.content if block.type == "text"
            )
            print(f"\n[{status}] {name} {arguments}\n  {text}")


if __name__ == "__main__":
    asyncio.run(main())