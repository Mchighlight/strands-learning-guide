# Lesson 6: Steering

> **Video:** [Improve agent reliability with steering (8:28)](https://www.youtube.com/watch?v=5rwTCUFV4Ak) · **Course code:** [samples/07-steering](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/07-steering) · **Run it:** [`example.py`](example.py) + [`shop_tools.py`](shop_tools.py)

## The question
The agent skips steps: it refunds before looking up the customer, uses the wrong amount, or promises things. How do I check its work **while it runs** and make it correct itself?

## Short answer
**Steering** is a plugin (built on hooks) that inspects the agent at key points and returns one of three actions (video 1:40):

| Action | Effect |
|---|---|
| `Proceed` | continue as normal |
| `Guide(reason=...)` | cancel this step; the reason goes back to the model, which corrects itself |
| `Interrupt(reason=...)` | pause and hand control to your app or a human |

There are two kinds of handler:
- **Deterministic**: plain code rules. Exact and cheap.
- **LLM-based**: a second model judges each reply against a prompt. Good for fuzzy rules like tone. It costs an extra call.

```mermaid
flowchart TD
    M[Model asks: process_refund ORD-1, $70] --> S{RefundWorkflowHandler<br/>reads the ledger}
    S -->|no lookup_customer yet| G1[Guide: look up the customer first]
    S -->|amount != order amount| G2[Guide: amount must be $79.99]
    S -->|amount > $500| I[Interrupt: manager approval]
    S -->|all checks pass| P[Proceed: the tool runs]
    G1 --> R[reason returned as tool result -> model retries]
    G2 --> R
```

## Code
```python
from strands.vended_plugins.steering import Guide, Interrupt, LedgerProvider, Proceed, SteeringHandler

class RefundWorkflowHandler(SteeringHandler):
    name = "refund-workflow"

    def __init__(self):
        super().__init__(context_providers=[LedgerProvider()])   # records every tool call

    async def steer_before_tool(self, *, agent, tool_use, **kwargs):
        if tool_use["name"] != "process_refund":                   # 1. only refunds are checked
            return Proceed(reason="Not a refund")
        ledger = self.steering_context.data.get("ledger") or {}    # NOTE: no default arg in 1.70
        tool_calls = ledger.get("tool_calls", [])
        if not succeeded(tool_calls, "lookup_customer"):           # 2. workflow order
            return Guide(reason="Look up the customer with lookup_customer before any refund.")
        if not succeeded(tool_calls, "get_order_history"):
            return Guide(reason="Check the order with get_order_history before any refund.")
        amount = float(tool_use["input"]["amount"])                # 3. amount matches the order
        actual = order_amount(tool_calls, tool_use["input"]["order_id"])
        if amount != actual:
            return Guide(reason="Refund amount must be $" + format(actual, ".2f") + ".")
        if amount > 500:                                           # 4. big refunds need a human
            return Interrupt(reason="Refund of $" + format(amount, ".2f") + " needs manager approval.")
        return Proceed(reason="Refund workflow validated")

class ToneGuardrailHandler(LLMSteeringHandler):
    def __init__(self, judge_model=None):
        super().__init__(system_prompt="Guide the reply if it overpromises, ignores frustration, "
                                       "or offers compensation outside policy.",
                         model=judge_model)            # can be a cheaper / different provider

agent = Agent(tools=[lookup_customer, get_order_history, process_refund],
              plugins=[RefundWorkflowHandler(), ToneGuardrailHandler()])
```

Each ledger entry has `tool_name`, `status` (`"success"` / `"error"`), the input and `result`.

## What happens when it runs
Real output from the offline test. The model tries 6 tool calls:

| # | Model asks for | Steering | Tool result the model reads |
|---|---|---|---|
| 1 | `process_refund(ORD-1, 79.99)` | Guide | error: "Tool call cancelled. Look up the customer with lookup_customer before any refund. You MUST follow this guidance immediately." |
| 2 | `lookup_customer(C-100)` | (not checked) | "C-100: Alex Doe, account active" |
| 3 | `get_order_history(C-100)` | (not checked) | "ORD-1 \| Wireless headphones \| $79.99 ..." |
| 4 | `process_refund(ORD-1, 70.00)` | Guide | error: "Tool call cancelled. Refund amount must be $79.99 for ORD-1. ..." |
| 5 | `process_refund(ORD-1, 79.99)` | Proceed | "Refunded $79.99 for ORD-1" |
| 6 | `process_refund(ORD-2, 650.00)` | Interrupt → manager says no | error: "Manual approval denied: Refund of $650.00 needs manager approval." |

For a steering `Interrupt`, your app resumes with a **bool** (`True` = approve).

## Changed since the video (strands 1.70)
- `self.steering_context.data.get("ledger", {})` **raises TypeError** in 1.70: `get()` takes no default. Use `data.get("ledger") or {}`.
- **Steering fails open.** If your handler raises an exception, the SDK logs it at debug level and **lets the tool run**. With the line above, every copy of the course's refund handler silently does nothing on 1.70. Test that your rules actually block (this guide's test does).
- `Interrupt` is supported before tools only. After the model has already replied (`steer_after_model`), only Proceed or Guide.

## Key takeaways
- Steering = checks in the loop, not more prompt text. Guide makes the agent **self-correct** instead of failing.
- Deterministic first. Use an LLM judge for rules you can't write as if/else, and set retry limits (video 4:54).
- An LLM judge can use a different model or provider (video 5:29). Cost: extra tokens and latency per reply.

## Common mistakes
- Not testing the "blocked" path, so a broken handler passes as "everything proceeds".
- Using an LLM judge on text you have **already streamed** to a user. Guide can't take it back.
- Reading tool results by regex from free text when the tool could return structured data.

## Quiz
<details><summary>1. What are the three steering outcomes?</summary>

Proceed (continue), Guide (cancel the step and inject feedback; the agent self-corrects), Interrupt (pause for the app or a human). (video 1:40)
</details>

<details><summary>2. LLM-based vs deterministic steering: when to use each?</summary>

Deterministic: rules you can code (workflow order, amounts); exact and cheap. LLM-based: fuzzy rules (tone, overpromising); costs a model call per check, so set retry limits; can use a different model. (video 2:14-6:00)
</details>

<details><summary>3. In the trace, why was call 4 blocked even though lookup and history had succeeded?</summary>

The amount ($70.00) did not match the order amount in the ledger ($79.99).
</details>

<details><summary>4. What happens in 1.70 if your steer_before_tool raises an exception?</summary>

The SDK swallows it and the tool runs anyway (fail open). Test your handlers.
</details>

## Go deeper
- Strands docs: [Steering](https://strandsagents.com/docs/user-guide/sdk/agents/interventions/steering/) · [Human in the loop](https://strandsagents.com/docs/user-guide/sdk/agents/interventions/human-in-the-loop/)
