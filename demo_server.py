from mcp.server import MCPServer
mcp=MCPServer("EchoMCP-Demo")

@mcp.tool()
def create_html_snippet(title: str,body: str)->str:
    """Create a simple HTML snippet with a heading and paragraph. """
    return f"<section><h1>{title}</h1><p>{body}</p></section>"

@mcp.tool()
def add(a:int,b:int)->int:
    """Add two integers together."""
    return a+b

if __name__=="__main__":
    mcp.run()
    