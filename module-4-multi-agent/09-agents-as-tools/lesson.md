# Lesson 9: Agents as tools

> **Video:** [Agents as tools (5:03)](https://www.youtube.com/watch?v=_QcD5KBe3ZQ) · **Course code:** [samples/10-agents-as-tools](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/10-agents-as-tools) · **Run it:** [`example.py`](example.py)

## The question
One agent with one prompt and many tools gets noisy. How do I split the work across focused agents?

## Short answer
Make specialist agents and let one **orchestrator** call them like tools. Each specialist has its own prompt, tools, model and **context window**. It gets one string in and returns one string out. This is the simplest multi-agent pattern, and often the only one you need (video 0:00, 4:24).

```mermaid
flowchart TD
    U[User] --> O[Orchestrator agent]
    O -->|"tool call: inventory_specialist('Is the mouse in stock?')"| S[Inventory specialist<br/>own prompt, own tools, fresh context]
    S -->|check_stock| T[(stock data)]
    S -->|"string: 'Mouse: out of stock.'"| O
    O --> A[Answer to the user]
```

## Code
```python
@tool
def inventory_specialist(question: str) -> str:
    """Answer stock questions. Give it the full question in plain words.

    Args:
        question: The stock question to answer.
    """
    specialist = Agent(                         # 1. a fresh agent per call
        system_prompt="You check inventory with check_stock and answer in one line.",
        tools=[check_stock],
        callback_handler=None,                  # 2. its output goes back as the return value, not to stdout
    )
    return str(specialist(question))            # 3. string in, string out

orchestrator = Agent(system_prompt="You are a shop assistant. Ask the inventory specialist about stock.",
                     tools=[inventory_specialist])
```

Other ways to do it: pass an `Agent` straight into `tools=[researcher]`, or use `agent.as_tool(name=..., description=...)`. Its `preserve_context=False` default is the "fresh context per call" behavior; set it to `True` only if the specialist should remember earlier calls.

## What happens when it runs
The offline test. The user's message includes an extra fact ("I already told you I use Linux"), and the orchestrator calls the specialist twice:

| Check | Value |
|---|---|
| specialist agents created | 2 (one per call) |
| messages the specialist saw on its first model call | 1, only the question string |
| what that message said | "Is the mouse in stock?" (not the user's Linux remark) |
| what the orchestrator got back | "Mouse: out of stock." |

## Key takeaways
- **Isolation:** the specialist never sees the orchestrator's history, and by default its context resets between calls (video 2:44).
- That isolation is the point: noisy tool output stays in the specialist's context, and only the filtered answer comes back (video 1:08).
- Each agent can use a different model (a cheap one for simple specialists).
- Limits (video 4:24): the orchestrator is a bottleneck, specialists can't talk to each other, and **the order of calls is not guaranteed**. The model decides at run time.

## Common mistakes
- Writing a vague tool docstring for the specialist. The orchestrator decides from that description when to call it and what to send.
- Expecting the specialist to remember the last call. Put the needed facts in the request string.
- Using this pattern when steps must happen in a fixed order. Use a graph (lesson 10).

## Quiz
<details><summary>1. What context does a specialist agent have?</summary>

Only what the orchestrator sends: one new user message (a string). It runs its own loop with its own prompt and tools and returns a string. It doesn't see the orchestrator's history, and it resets between calls. (video 1:08, 2:44)
</details>

<details><summary>2. Why can't agents-as-tools guarantee the order of steps?</summary>

The orchestrator is a model, and it decides at run time which specialist to call and when. Nothing in code fixes the order. Use a graph for a fixed order. (video 4:24)
</details>

<details><summary>3. In the test, why did the specialist see only 1 message?</summary>

It is a fresh Agent built inside the tool, and its only input is the question string.
</details>

## Go deeper
- Strands docs: [Agents as tools](https://strandsagents.com/docs/user-guide/sdk/multi-agent/agents-as-tools/) · [Multi-agent patterns](https://strandsagents.com/docs/user-guide/sdk/multi-agent/multi-agent-patterns/)
