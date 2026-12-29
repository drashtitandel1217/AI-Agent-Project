from pathlib import Path

import ollama

MODEL = "qwen3:4b"
OUTPUT_DIR = Path(__file__).parent / "output"
MAX_TOOL_ROUNDS = 5

SYSTEM_PROMPT = """You are a web page design agent.

When the user asks you to create, build, save or change a web page, call
save_webpage with a complete HTML document. Put all CSS in a <style> tag,
make the layout responsive, and do not use external files or images.

For design questions and general chat, answer from your own knowledge and
do not call any tool. Never say a file was saved unless the tool confirms it.
"""


def save_webpage(filename: str, html: str) -> str:
    """Save a complete HTML web page to the local output folder.

    Args:
        filename: Short file name for the page, such as bakery.html
        html: The full HTML document, including any CSS in a style tag

    Returns:
        A message giving the saved file path, or an error message
    """
    name = Path(filename).name  # drop any folders, so writes stay in output/
    stem = Path(name).stem
    if not stem:
        return "Error: please provide a file name."
    if "<html" not in html.lower():
        return "Error: html must be a complete HTML document."

    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / f"{stem}.html"
    path.write_text(html, encoding="utf-8")
    return f"Saved page to {path}"


# Only functions listed here can be executed.
AVAILABLE_TOOLS = {"save_webpage": save_webpage}


def execute_tool(name: str, arguments: dict) -> str:
    function = AVAILABLE_TOOLS.get(name)
    if function is None:
        return f"Error: unknown tool '{name}'."
    try:
        return function(**arguments)
    except Exception as error:  # report the failure back to the model
        return f"Error while running {name}: {error}"


def run_agent(messages: list) -> str:
    for _ in range(MAX_TOOL_ROUNDS):
        response = ollama.chat(
            model=MODEL,
            messages=messages,
            tools=[save_webpage],
            think=False,
            options={"num_ctx": 8192},
        )
        messages.append(response.message)

        if not response.message.tool_calls:
            return response.message.content.strip()

        for call in response.message.tool_calls:
            name = call.function.name
            print(f"[tool] running {name}...")
            result = execute_tool(name, call.function.arguments)
            print(f"[tool] {result}")
            messages.append({"role": "tool", "tool_name": name, "content": result})

    return "Stopped: too many tool calls in a row."


def main() -> None:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    print("Web Design Agent (type 'exit' or 'quit' to leave)")

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if user_input.lower() in {"exit", "quit"}:
            break
        if not user_input:
            continue

        checkpoint = len(messages)
        messages.append({"role": "user", "content": user_input})

        try:
            print(f"\nAgent: {run_agent(messages)}")
        except (ollama.ResponseError, ConnectionError) as error:
            print(f"Error: {error}")
            del messages[checkpoint:]

    print("Goodbye!")


if __name__ == "__main__":
    main()