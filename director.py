import json
import re
from pathlib import Path
from typing import Literal

import ollama
from pydantic import BaseModel, Field

MODEL = "qwen3:4b"
OUTPUT_DIR = Path(__file__).parent / "output"


# ---------- Task definitions ----------
class Task(BaseModel):
    title: str
    tool: Literal["write_content", "build_page", "check_page"]
    instruction: str
    steps: list[str] = Field(description="Short execution steps")


class Plan(BaseModel):
    filename: str = Field(description="HTML file name, such as coffee.html")
    tasks: list[Task]


def ask_model(system: str, user: str, schema: dict | None = None) -> str:
    response = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        format=schema,
        think=False,
        options={"num_ctx": 16384},
    )
    return response.message.content.strip()


# ---------- Accept an instruction and split it into tasks ----------
def default_plan(request: str) -> Plan:
    return Plan(
        filename="page.html",
        tasks=[
            Task(title="Write text", tool="write_content", instruction=request,
                 steps=["Draft headings and body text"]),
            Task(title="Build page", tool="build_page", instruction=request,
                 steps=["Create HTML and CSS", "Save the file"]),
            Task(title="Check page", tool="check_page", instruction=request,
                 steps=["Check basic quality"]),
        ],
    )


def create_plan(request: str) -> Plan:
    system = (
        "You are the Director of a web design team. Split the request into "
        "tasks, in this order: write_content, build_page, check_page. "
        "Give each task a clear instruction and 2 to 4 short steps. "
        "If the user names a file, use that filename. Reply in JSON."
    )
    try:
        plan = Plan.model_validate_json(
            ask_model(system, request, Plan.model_json_schema())
        )
        tools = [task.tool for task in plan.tasks]
        if tools != ["write_content", "build_page", "check_page"]:
            raise ValueError("tasks are missing or out of order")
        return plan
    except ValueError as error:
        print(f"Planner output not usable ({error}). Using the default plan.")
        return default_plan(request)


# ---------- Python functions that do the tasks ----------
def write_content(task: Task, state: dict) -> str:
    state["content"] = ask_model(
        "You write short, clear website text. Return plain text only.",
        f"Request: {state['request']}\nTask: {task.instruction}",
    )
    return f"Wrote {len(state['content'].split())} words"


def build_page(task: Task, state: dict) -> str:
    path = state["path"]
    old_html = path.read_text(encoding="utf-8") if path.exists() else "None"

    reply = ask_model(
        "You are a web designer. Return only one complete, responsive HTML "
        "document with CSS in a <style> tag. No external files or images.",
        f"Request: {state['request']}\nTask: {task.instruction}\n"
        f"Text to use:\n{state.get('content', '')}\n"
        f"Existing page to update:\n{old_html}",
    )

    match = re.search(r"(<!doctype html.*?)?<html.*</html>", reply,
                      re.IGNORECASE | re.DOTALL)
    if match is None:
        raise ValueError("the model did not return a complete HTML page")

    path.parent.mkdir(exist_ok=True)
    path.write_text(match.group(0), encoding="utf-8")
    return f"Saved {path}"


def check_page(task: Task, state: dict) -> str:
    html = state["path"].read_text(encoding="utf-8").lower()
    checks = {
        "title": "<title>" in html,
        "mobile viewport": 'name="viewport"' in html,
        "styling": "<style" in html,
        "main heading": "<h1" in html,
    }
    missing = [name for name, passed in checks.items() if not passed]
    return f"Missing: {', '.join(missing)}" if missing else "All 4 checks passed"


TOOLS = {
    "write_content": write_content,
    "build_page": build_page,
    "check_page": check_page,
}


# ---------- Run the tasks and combine the results ----------
def direct(request: str) -> list[dict]:
    plan = create_plan(request)
    stem = Path(plan.filename).stem or "page"
    state = {"request": request, "path": OUTPUT_DIR / f"{stem}.html"}
    results = []

    print("\nPLAN")
    for number, task in enumerate(plan.tasks, 1):
        print(f"{number}. {task.title} [{task.tool}]")
        for step in task.steps:
            print(f"   - {step}")

    for number, task in enumerate(plan.tasks, 1):
        print(f"\nRunning task {number}: {task.title}...")
        try:
            result, status = TOOLS[task.tool](task, state), "done"
        except Exception as error:
            result, status = str(error), "failed"
        results.append({"task": task.title, "status": status, "result": result})
        if status == "failed":
            break  # later tasks depend on this one

    return results


def main() -> None:
    print("Director Agent (type 'exit' or 'quit' to leave)")
    while True:
        request = input("\nInstruction: ").strip()
        if request.lower() in {"exit", "quit"}:
            break
        if not request:
            continue

        try:
            results = direct(request)
        except (ollama.ResponseError, ConnectionError) as error:
            print(f"Ollama error: {error}")
            continue

        print("\nRESULTS")
        print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()