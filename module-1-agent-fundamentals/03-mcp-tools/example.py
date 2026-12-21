"""Lesson 3: tools from an MCP server, with tool filtering.

The agent starts notes_server.py as a child process (stdio transport),
discovers its tools, and keeps only the two safe ones.
"""
import pathlib
import sys

from mcp import StdioServerParameters
from mcp.client.stdio import stdio_client
from strands import Agent
from strands.tools.mcp import MCPClient

SERVER = pathlib.Path(__file__).with_name("notes_server.py")


def build_mcp_client():
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
    return MCPClient(
        lambda: stdio_client(params),
        # delete_all_notes is never shown to the model
        tool_filters={"allowed": ["add_note", "list_notes"]},
    )


def build_agent(model=None):
    # Passing the MCPClient itself in tools: Strands starts the server,
    # lists its tools, and stops it when the agent is cleaned up.
    return Agent(model=model, tools=[build_mcp_client()], callback_handler=None)


def main(model=None):
    agent = build_agent(model)
    print("Tools the model can see:", agent.tool_names)
    print(agent("Save a note that says 'buy milk', then list my notes."))
