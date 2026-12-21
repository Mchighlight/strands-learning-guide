"""Lesson 5: hooks (deterministic control) and plugins/skills (packaged behavior).

Part A: a hook that asks a human before any delete (interrupt + cancel_tool).
Part B: a hook that stops a tool after N calls in one request.
Part C: the AgentSkills plugin loads SKILL.md instructions only when needed.
"""
import pathlib

from strands import Agent, AgentSkills, tool
from strands.hooks import BeforeInvocationEvent, BeforeToolCallEvent, HookProvider, HookRegistry

# A fake file system so the example never touches real files.
FILES = {"report.txt": "Q3 numbers", "notes.txt": "call the vendor"}


@tool
def list_files() -> str:
    """List the files in the workspace."""
    return ", ".join(sorted(FILES))


@tool
def delete_file(path: str) -> str:
    """Delete one file from the workspace.

    Args:
        path: File name to delete.
    """
    if path not in FILES:
        return "File not found: " + path
    del FILES[path]
    return "Deleted " + path


# ---- Part A: human approval before deletes ----
class DeleteApprovalHook(HookProvider):
    def register_hooks(self, registry: HookRegistry) -> None:
        registry.add_callback(BeforeToolCallEvent, self.check_delete)

    def check_delete(self, event: BeforeToolCallEvent) -> None:
        # 1. every other tool runs freely
        if event.tool_use["name"] != "delete_file":
            return
        # 2. pause the agent and ask the application (the run stops with stop_reason "interrupt")
        answer = event.interrupt("delete-approval", reason={"path": event.tool_use["input"]["path"]})
        # 3. when the app resumes with an answer: anything but "y" cancels the tool call
        if str(answer).lower() != "y":
            event.cancel_tool = "User denied deleting " + event.tool_use["input"]["path"]


# ---- Part B: stop runaway tool loops ----
class LimitToolCounts(HookProvider):
    def __init__(self, max_calls=3):
        self.max_calls = max_calls
        self.counts = {}

    def register_hooks(self, registry: HookRegistry) -> None:
        registry.add_callback(BeforeInvocationEvent, self.reset)
        registry.add_callback(BeforeToolCallEvent, self.check)

    def reset(self, event: BeforeInvocationEvent) -> None:
        self.counts = {}  # new user request -> fresh counts

    def check(self, event: BeforeToolCallEvent) -> None:
        name = event.tool_use["name"]
        self.counts[name] = self.counts.get(name, 0) + 1
        if self.counts[name] > self.max_calls:
            event.cancel_tool = name + " hit the " + str(self.max_calls) + "-call limit. Do NOT call it again."


def build_agent(model=None, max_calls=3):
    return Agent(
        model=model,
        tools=[list_files, delete_file],
        hooks=[DeleteApprovalHook(), LimitToolCounts(max_calls)],
        callback_handler=None,
    )


def run_with_approval(agent, prompt, ask):
    """Run the agent; whenever a hook interrupts, call ask(reason) and resume with the answer."""
    result = agent(prompt)
    while result.stop_reason == "interrupt":
        responses = []
        for interrupt in result.interrupts:
            responses.append({"interruptResponse": {"interruptId": interrupt.id, "response": ask(interrupt.reason)}})
        result = agent(responses)
    return result


# ---- Part C: skills as a plugin ----
SKILLS_DIR = pathlib.Path(__file__).with_name("skills")


def build_skills_agent(model=None):
    return Agent(
        model=model,
        plugins=[AgentSkills(skills=str(SKILLS_DIR))],
        system_prompt="You are a support agent. Activate the matching skill before acting.",
        callback_handler=None,
    )


def main(model=None):
    agent = build_agent(model)

    def ask(reason):
        return input("Delete " + reason["path"] + "? (y/N): ")

    print(run_with_approval(agent, "Delete report.txt", ask))
    print("Files left:", list_files())
