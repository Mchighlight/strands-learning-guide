# Lesson 3: Tools from MCP servers

> **Video:** [Give your agent tools using MCP (6:43)](https://www.youtube.com/watch?v=Pucmy0GZkeI) · **Course code:** [samples/03-mcp-tools](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/03-mcp-tools) · **Run it:** [`example.py`](example.py) + [`notes_server.py`](notes_server.py)

## The question
How does an agent use tools that live in another program (GitHub, a cloud API, an internal system), and how do I keep that safe?

## Short answer
**MCP (Model Context Protocol)** is one standard way for a program to offer tools. In Strands you wrap a server in an `MCPClient` and put it in the agent's `tools` list. Strands connects, lists the server's tools, and adds them next to your own `@tool` functions. Use `tool_filters` to show the model only the tools it needs.

## How it works

```mermaid
flowchart LR
    subgraph Agent tools list
      A["@tool functions"]
      B[built-in / vended tools]
      C[MCPClient]
    end
    C -- stdio or HTTP --> S[MCP server<br/>add_note, list_notes, delete_all_notes]
    S -- tool list --> F{tool_filters<br/>allowed: add_note, list_notes}
    F --> M[Model sees 2 tools]
```

Three tool sources, one list (video 0:00, 5:58): your `@tool` functions, built-in tools, and MCP servers.

## Code
A tiny server ([`notes_server.py`](notes_server.py), mcp 2.x):

```python
from mcp.server import MCPServer

server = MCPServer("notes")
NOTES = []

@server.tool()
def add_note(text: str) -> str:
    """Save one short note."""
    NOTES.append(text)
    return "Saved note #" + str(len(NOTES))

# ... list_notes(), delete_all_notes() ...
server.run()   # stdio transport
```

The agent side:

```python
from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client
from strands import Agent
from strands.tools.mcp import MCPClient

params = StdioServerParameters(command=sys.executable, args=["notes_server.py"])
notes = MCPClient(
    lambda: stdio_client(params),
    tool_filters={"allowed": ["add_note", "list_notes"]},   # delete_all_notes is never shown
)
agent = Agent(tools=[notes])   # Strands starts the server and lists its tools
print(agent.tool_names)        # ['add_note', 'list_notes']
```

For a remote server use the URL form: `MCPClient(url="https://...")`, or pass a transport such as `streamable_http_client(url)`.

## What happens when it runs
From the offline test, which starts the real stdio server:

| Step | Value |
|---|---|
| Tools on the server | 3 (`add_note`, `list_notes`, `delete_all_notes`) |
| Tools the model sees after `tool_filters` | 2 |
| Tool results | "Saved note #1", then "1. buy milk" |

The course does the same with the AWS MCP server: 11 tools filtered to 2 (video 3:18).

## Why filter tools
Too many tools cause worse tool choice, made-up tool names, a bigger context and higher cost (video 2:44). Filtering is also **least privilege**: a tool the model never sees, it cannot call.

## Security (video 4:21-5:28)
- Tools run with **the permissions of your process**. An open `shell` tool can read your cloud credentials, reach your internal network and change files. Use a sandboxed shell, or don't give one.
- An MCP server may be **run by someone else**. They can change a tool's logic or add tools. Tool access is part of your security boundary: pin versions, filter, and review.

## Key takeaways
- `MCPClient(...)` goes in `tools=[...]` like any tool. Strands handles the lifecycle.
- `tool_filters={"allowed": [...]}` or `{"rejected": [...]}` accepts names, regex patterns or callables.
- `prefix="name"` avoids name clashes when two servers have the same tool names.
- Tool names from some servers are long and use separators, for example `aws___search_documentation` (three underscores).

## Common mistakes
- Exposing every tool a server offers.
- Treating third-party MCP servers as trusted code.
- With mcp 2.x: the HTTP helper is `streamable_http_client` (mcp 1.x called it `streamablehttp_client`).

## Quiz
<details><summary>1. What does tool filtering help prevent?</summary>

Worse tool selection, made-up tool names, context bloat and extra cost. It also limits what the agent is able to do. (video 2:44-3:48)
</details>

<details><summary>2. Why is an unrestricted shell tool risky?</summary>

Tools run with the host process's permissions, so the agent effectively controls your machine: credentials, network, files. (video 4:35-4:53)
</details>

<details><summary>3. In the example, how many tools does the model see, and why?</summary>

2, because `tool_filters` allows only `add_note` and `list_notes`. `delete_all_notes` exists on the server but is hidden.
</details>

## Go deeper
- Strands docs: [MCP tools](https://strandsagents.com/docs/user-guide/sdk/tools/mcp-tools/) · [MCP transports](https://strandsagents.com/docs/user-guide/sdk/tools/mcp-transports/) · [Vended tools](https://strandsagents.com/docs/user-guide/sdk/tools/vended-tools/)
