# Lesson 5: Hooks, plugins and skills

> **Videos:** [Control your agent with hooks (5:52)](https://www.youtube.com/watch?v=Zamh36RWKz8) · [Agent plugins and skills (5:10)](https://www.youtube.com/watch?v=dnChw1mfc5M)
> **Course code:** [samples/05-hooks](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/05-hooks) · [samples/06-plugins-skills](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/06-plugins-skills) · **Run it:** [`example.py`](example.py) + [`skills/`](skills/)

## The question
The model is capable but not reliable. How do I make sure some rules **always** hold (ask before deleting, stop runaway loops) without hoping the prompt is followed?

## Short answer
- A **hook** is your code that runs at a fixed point in the agent's lifecycle, every time. The course calls hooks *middleware for the agent lifecycle* (video 0:31). Typical uses: approval gates, rate limits, input checks, audit logs.
- A **plugin** packages hooks, tools, prompt changes and logic into one reusable component.
- **Skills** are a plugin: instruction packages the agent loads only when it needs them (**progressive disclosure**).

## How hooks work

```mermaid
sequenceDiagram
    participant M as Model
    participant H as Harness
    participant K as Hook (BeforeToolCallEvent)
    participant A as Your app / human
    M->>H: toolUse delete_file("report.txt")
    H->>K: BeforeToolCallEvent
    K->>A: event.interrupt("delete-approval")
    Note over H,A: run stops: stop_reason = "interrupt"
    A->>H: resume with interruptResponse "n"
    K-->>H: event.cancel_tool = "User denied ..."
    H->>M: toolResult (error): "User denied deleting report.txt"
    M->>H: "OK, I kept report.txt."
```

1. Write a callback. 2. Register it for an event. 3. It runs every time the event fires. Many hooks can listen to the same event (video 1:03).

## Code
Approval before deletes:

```python
from strands.hooks import BeforeToolCallEvent, HookProvider, HookRegistry

class DeleteApprovalHook(HookProvider):
    def register_hooks(self, registry: HookRegistry) -> None:
        registry.add_callback(BeforeToolCallEvent, self.check_delete)

    def check_delete(self, event: BeforeToolCallEvent) -> None:
        if event.tool_use["name"] != "delete_file":      # 1. other tools run freely
            return
        answer = event.interrupt("delete-approval",       # 2. pause and ask the app
                                 reason={"path": event.tool_use["input"]["path"]})
        if str(answer).lower() != "y":                    # 3. denied -> cancel the call
            event.cancel_tool = "User denied deleting " + event.tool_use["input"]["path"]

agent = Agent(tools=[list_files, delete_file], hooks=[DeleteApprovalHook()])
```

Resuming after an interrupt (the READMEs skip this part):

```python
result = agent("Delete report.txt")
while result.stop_reason == "interrupt":
    responses = []
    for interrupt in result.interrupts:
        answer = input("Delete " + interrupt.reason["path"] + "? (y/N): ")
        responses.append({"interruptResponse": {"interruptId": interrupt.id, "response": answer}})
    result = agent(responses)
```

Stopping runaway tool loops:

```python
class LimitToolCounts(HookProvider):
    def __init__(self, max_calls=3):
        self.max_calls = max_calls
        self.counts = {}

    def register_hooks(self, registry):
        registry.add_callback(BeforeInvocationEvent, self.reset)   # new request -> fresh counts
        registry.add_callback(BeforeToolCallEvent, self.check)

    def reset(self, event):
        self.counts = {}

    def check(self, event):
        name = event.tool_use["name"]
        self.counts[name] = self.counts.get(name, 0) + 1
        if self.counts[name] > self.max_calls:
            event.cancel_tool = name + " hit the " + str(self.max_calls) + "-call limit. Do NOT call it again."
```

Skills as a plugin:

```python
from strands import Agent, AgentSkills
agent = Agent(plugins=[AgentSkills(skills="./skills")])   # each skill is a folder with a SKILL.md
```

A `SKILL.md` has front matter (`name`, `description`) and then the full steps. See [`skills/refund-processing/SKILL.md`](skills/refund-processing/SKILL.md).

## What happens when it runs
From the offline tests:

| Scenario | What happened |
|---|---|
| Delete, human answers "n" | the hook asked once; the file is still there; toolResult `error`: "User denied deleting report.txt" |
| Delete, human answers "y" | the tool ran; the file is gone |
| `list_files` called 4× with `max_calls=3` | calls 1-3 succeed; call 4 → `error`: "list_files hit the 3-call limit. Do NOT call it again." |
| Next request | counts reset; `list_files` works again |
| Skills at start | system prompt lists `<name>refund-processing</name>` + description only; the "30 days" rule is **not** in context |
| After `skills(skill_name="refund-processing")` | the full SKILL.md text arrives as the tool result |

## Key takeaways
- `event.cancel_tool = "message"` (an attribute, not a method) skips the tool, and **the message becomes the tool result** the model reads (video 3:18).
- `event.interrupt(name, reason=...)` pauses the whole run. Your app resumes it with an `interruptResponse`.
- Progressive disclosure keeps the system prompt small: names and descriptions up front, full instructions on demand (video 1:00).
- Plugins package primitives (prompt, tools, hooks, logic) into one component you add in one line (video 2:01, 4:36).

## Common mistakes
- Putting must-follow rules only in the prompt. Prompts drift; hooks don't.
- Writing `event.cancel_tool()`. It is assigned, not called (the course's reading page has this typo).
- Sharing one agent and one `LimitToolCounts` across concurrent users: the counts are shared too.
- Using `event.interrupt` when your app rebuilds the Agent every turn. The resume needs the same agent object, so a DB-backed approval card may fit better.

## Quiz
<details><summary>1. Hooks are most like what?</summary>

Middleware: code that always runs at fixed points of the agent lifecycle. (video 0:31)
</details>

<details><summary>2. What does the agent see when a hook cancels a tool call?</summary>

The cancel message, as the tool's result. The tool doesn't run, and the model reads the message and changes course. (video 3:18)
</details>

<details><summary>3. What is progressive disclosure in Agent Skills?</summary>

At start the agent sees only each skill's name and description. The full instructions enter the context only when it activates the skill. (video 1:00)
</details>

<details><summary>4. How do you stop an agent from calling a failing tool over and over?</summary>

A BeforeToolCallEvent hook that counts calls per tool and sets `cancel_tool` past a limit (LimitToolCounts). (video 4:24)
</details>

<details><summary>5. What is the main benefit of the plugin architecture?</summary>

Behavior (instructions, discovery, tools, hooks) comes as one reusable, composable component, and skills load only when needed. (video 2:01, 4:36)
</details>

## Go deeper
- Strands docs: [Hooks](https://strandsagents.com/docs/user-guide/sdk/agents/hooks/) · [Interrupts](https://strandsagents.com/docs/user-guide/sdk/interrupts/) · [Plugins](https://strandsagents.com/docs/user-guide/sdk/plugins/) · [Skills](https://strandsagents.com/docs/user-guide/sdk/plugins/skills/)
