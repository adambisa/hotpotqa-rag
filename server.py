from mcp.server.mcpserver import MCPServer

from guides import search

server = MCPServer("guides")


@server.tool()
def search_guides(question: str) -> list[dict]:
    """Find guide passages on heart MRI procedures, what to do next with a case, and how to use the app."""
    return search(question)


if __name__ == "__main__":
    server.run(transport="streamable-http", port=8200)
