"""A tiny MCP server with three tools. Runs over stdio (no network, no port)."""
from mcp.server import MCPServer

server = MCPServer("notes")
NOTES = []


@server.tool()
def add_note(text: str) -> str:
    """Save one short note."""
    NOTES.append(text)
    return "Saved note #" + str(len(NOTES))


@server.tool()
def list_notes() -> str:
    """List every saved note."""
    if len(NOTES) == 0:
        return "No notes yet"
    lines = []
    for i in range(0, len(NOTES)):
        lines.append(str(i + 1) + ". " + NOTES[i])
    return "\n".join(lines)


@server.tool()
def delete_all_notes() -> str:
    """Delete every note. Destructive."""
    count = len(NOTES)
    NOTES.clear()
    return "Deleted " + str(count) + " notes"


if __name__ == "__main__":
    server.run()  # stdio transport by default
