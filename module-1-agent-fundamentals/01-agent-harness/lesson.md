# Lesson 1: The agent loop and the harness

> **Video:** [How AI agents really work (11:05)](https://www.youtube.com/watch?v=ZpXWGjISMs8) · **Course code:** [samples/01-agent-loop](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/01-agent-loop) · **Run it:** [`example.py`](example.py) → `python run.py 01`

## The question
A model only answers one request and then forgets. How does it become an agent that looks things up, acts, and checks its own work?

## Short answer
**Agent = model + harness.** The harness is the runtime around the model. It builds the context, gives the model a list of tools, runs the tool the model asks for, and puts the result back into the context. Then it calls the model again. This repeats until the model answers without asking for a tool. That repeat is the **agent loop**.

## How it works

```mermaid
flowchart LR
    U[User prompt] --> C[Context:<br/>system prompt + messages + tool list]
    C --> M[Model]
    M -->|asks for a tool| T[Harness runs the tool]
    T -->|tool result added to messages| C
    M -->|plain answer| A[Final answer]
```

What the harness owns (video 0:35, 3:07):
- **Context**: the system prompt, the conversation, the tool list. It rebuilds this on every model call. The model only knows what is sent in that call.
- **Tools**: it runs them and returns the results, including errors.
- **Rules**: deterministic code, validation, approvals, limits (lessons 5 and 6).
- **Compute, memory, identity, observability** when you deploy (lesson 13).

## Code
A tool is a plain Python function with `@tool`. Strands reads the **docstring as the description** and the **type hints as the input schema** (video 6:14).

```python
from strands import Agent, tool

PRICES = {"keyboard": 49.0, "mouse": 19.0, "monitor": 189.0}

@tool
def get_price(product: str) -> str:
    """Look up the price of one product in the store catalog.

    Args:
        product: Product name, for example "keyboard".
    """
    key = product.lower()
    if key not in PRICES:
        return "No product named " + product   # errors go back to the model as text
    return product + " costs $" + str(PRICES[key])

agent = Agent(tools=[get_price], system_prompt="You answer price questions. Always use the get_price tool.")
result = agent("How much do a keyboard and a mouse cost together?")
```

After the call, `agent.messages` holds every step the model saw.

## What happens when it runs
Real numbers from the offline test (`tests/test_module1.py`):

| Model call | Messages sent in | Model output | Harness then adds |
|---|---|---|---|
| 1 | 1 (user prompt) | toolUse `get_price("keyboard")` | assistant toolUse + user toolResult "keyboard costs $49.0" |
| 2 | 3 | toolUse `get_price("mouse")` | assistant toolUse + user toolResult "mouse costs $19.0" |
| 3 | 5 | text "Together they cost $68." | final assistant message, loop ends |

The history ends with 6 messages. Each call sends **2 more messages** than the call before: the context grows with every tool step. That is why lesson 7 exists.

## Key takeaways
- The loop is: model → tool request → harness runs it → result into context → model again.
- Tool results, **including errors**, go back to the model. It can take another path (video 7:21).
- The docstring and type hints are the tool's contract with the model. Write them for the model.
- The default provider is Amazon Bedrock. Lesson 2 shows how to swap it.
- Your job is the harness. The model's job is the task (video 4:34).

## Common mistakes
- A vague tool docstring. The model picks tools by their descriptions.
- Raising exceptions for normal "not found" cases. Return a clear string so the model can recover.
- Thinking the model remembers earlier calls by itself. It only sees what the harness sends.
- Giving a customer-facing agent `shell` or file tools "because the demo did" (see lesson 3).

## Quiz
<details><summary>1. What is an agent harness?</summary>

The runtime system around the model: it manages the context, connects and runs tools, enforces rules, and provides compute, memory, identity and observability. (video 3:07)
</details>

<details><summary>2. After a tool runs, what happens to its result?</summary>

It is added to the conversation as a toolResult, and the model is called again with it in context. (video 0:53, 9:00)
</details>

<details><summary>3. In the trace above, why does call 3 send 5 messages?</summary>

The user prompt, plus two pairs of (toolUse, toolResult) from calls 1 and 2: 1 + 2 + 2 = 5.
</details>

<details><summary>4. Where does Strands get a tool's input schema?</summary>

From the function's type hints. The description comes from the docstring.
</details>

## Go deeper
- Strands docs: [Agent loop](https://strandsagents.com/docs/user-guide/sdk/agents/agent-loop/) · [Custom tools](https://strandsagents.com/docs/user-guide/sdk/tools/custom-tools/)
