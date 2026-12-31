import asyncio
import sys
from pathlib import Path

import ollama
from mcp import Client, StdioServerParameters

MODEL = "qwen3:4b"
MAX_TOOL_ROUNDS = 5

SERVER = StdioServerParameters(
    command=sys.executable,
    args=[str(Path(__file__).parent / "mcp_server.py")],
)

SYSTEM_PROMPT = (
    "You are a helpful assistant. Use calculator for arithmetic, search_files "
    "to find files and read_file to read them. Answer general questions "
    "directly. Never invent file contents or tool results."
)


def to_ollama_tools(mcp_tools) -> list[dict]:
    """Convert MCP tool definitions into the format Ollama expects."""
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.input_schema,
            },
        }
        for tool in mcp_tools
    ]


async def call_mcp_tool(client: Client, name: str, arguments: dict) -> str:
    """Invoke a tool on the server and turn the response into text."""
    try:
        result = await client.call_tool(name, arguments)
    except Exception as error:
        return f"Tool call failed: {error}"

    text = "\n".join(b.text for b in result.content if b.type == "text")
    if result.is_error:
        return f"Tool error: {text}"
    return text or "The tool returned no results."


async def run_agent(client: Client, tools: list, messages: list) -> str:
    llm = ollama.AsyncClient()
    for _ in range(MAX_TOOL_ROUNDS):
        response = await llm.chat(
            model=MODEL,
            messages=messages,
            tools=tools,
            think=False,
            options={"num_ctx": 8192},
        )
        messages.append(response.message)

        if not response.message.tool_calls:
            return (response.message.content or "").strip()

        for call in response.message.tool_calls:
            name = call.function.name
            arguments = dict(call.function.arguments)
            print(f"  [call]   {name} {arguments}")
            output = await call_mcp_tool(client, name, arguments)
            print(f"  [result] {output[:200]}")
            messages.append({"role": "tool", "tool_name": name, "content": output})

    return "Stopped: too many tool calls in a row."


async def main() -> None:
    async with Client(SERVER) as client:
        tools = to_ollama_tools((await client.list_tools()).tools)
        names = ", ".join(t["function"]["name"] for t in tools)
        print(f"Connected. Tools: {names}")
        print("Type 'exit' or 'quit' to leave.")

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        while True:
            user_input = input("\nYou: ").strip()
            if user_input.lower() in {"exit", "quit"}:
                break
            if not user_input:
                continue

            checkpoint = len(messages)
            messages.append({"role": "user", "content": user_input})
            try:
                print(f"Agent: {await run_agent(client, tools, messages)}")
            except (ollama.ResponseError, ConnectionError) as error:
                print(f"Ollama error: {error}")
                del messages[checkpoint:]


if __name__ == "__main__":
    asyncio.run(main())