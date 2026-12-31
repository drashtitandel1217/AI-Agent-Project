import ast
import operator
from pathlib import Path
from typing import Annotated,Literal
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

mcp=MCPServer("local-tools")
WORKSPACE=(Path(__file__).parent / "workspace").resolve()
MAX_CHARS=100000

OPERATORS={
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
}

def safe_path(path: str)->Path:
    """Resolve a path and refuse anything outside workspace"""
    full=(WORKSPACE/path).resolve()
    if not full.is_relative_to(WORKSPACE):
        raise ToolError("Access denied: path is outside the workspace.")
    return full

def evaluate(node:ast.AST)->float:
    """work out parsed arithmetic expression. No other code can run"""
    if isinstance(node,ast.Constant) and type(node.value) in (int,float):
        return node.value
    if isinstance(node,ast.BinOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](evaluate(node.left),evaluate(node.right))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -evaluate(node.operand)
    raise ToolError("Only numbers, + - % * / are allowed")

@mcp.tool()
def calculator(
    expression: Annotated[
        str,Field(description="Arithmetic, e.g. (12 + 8) * 3", max_length=200)
    ],
)->float:
    """Calculate the result of an arithmetic expression."""
    try:
        return evaluate(ast.parse(expression, mode="eval").body)
    except(SyntaxError, ZeroDivisionError, OverflowError) as e:
        raise ToolError(f"Cannot calculate: {e}")

@mcp.tool()
def read_file(
    path: Annotated[str, Field(description="File path inside the workspace")],
) -> str:
    """Read a text file from the workspace."""
    file = safe_path(path)
    if not file.is_file():
        raise ToolError(f"File not found: {path}")
    try:
        with file.open(encoding="utf-8") as handle:
            return handle.read(MAX_CHARS)
    except UnicodeDecodeError:
        raise ToolError("This is not a UTF-8 text file.")

@mcp.tool()
def search_files(
    query: Annotated[str, Field(description="Text to look for", min_length=1)],
    search_in: Annotated[Literal["name","content"],Field(description="search name or contents")]="name",
    max_results:Annotated[int,Field(ge=1,le=50)]=10,
)->list[str]:
    """Find files in workspace by name or content"""
    matches=[]
    for file in sorted(WORKSPACE.rglob("*")):
        if not file.is_file() or not file.resolve().is_relative_to(WORKSPACE):
            continue
        text = file.name
        if search_in == "content":
            try:
                text = file.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
        if query.lower() in text.lower():
            matches.append(str(file.relative_to(WORKSPACE)))
        if len(matches) == max_results:
            break
    return matches

if __name__ == "__main__":
    mcp.run()
    