# Lesson 7: Context engineering

> **Video:** [Context engineering and conversation management (8:46)](https://www.youtube.com/watch?v=6zbbYm902MQ) · **Course code:** [samples/08-context-management](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/08-context-management) · **Run it:** [`example.py`](example.py)

## The question
Every message, tool call and tool result uses tokens. A long chat or one huge tool result makes the agent slower, more expensive and worse at reasoning. How do I keep the context small on purpose?

## Short answer
Decide **what enters the context and when**. The course names four strategies (video 0:32): **externalize** (store outside), **select** (bring back only what's needed), **compress** (summarize or truncate) and **isolate** (other agents, lesson 9). In Strands 1.70:

| Tool | Problem it solves |
|---|---|
| `context_manager="auto"` | one line: offload big results, summarize old messages, compress early (~85% full) |
| `ContextManager(strategies=[...])` | your own rules: `Offload.truncate`, `Offload.summarize`, `Offload.drop` |
| `ContextOffloader` plugin | one huge tool result → store it, keep a preview, add a retrieve tool |
| `SlidingWindowConversationManager`, `SummarizingConversationManager` | the classic managers from the video (deprecated in v2.0) |

```mermaid
flowchart LR
    T[Tool returns 93,469 chars] --> O{over the block threshold?}
    O -- yes --> S[(full text stored outside)]
    O -- yes --> P[preview in context<br/>+ retrieve tool]
    O -- no --> K[kept as is]
    C[Context 85% full] --> Z[summarize older messages<br/>keep newest 10]
```

## Code
```python
from strands.experimental.context_manager import ContextManager, Offload

agent = Agent(
    tools=[get_sales_report],
    context_manager=ContextManager(strategies=[
        Offload.truncate("tool_results").when(block_threshold=2500),                      # 1. big results -> preview
        Offload.summarize("*").when(context_utilization=0.85, preserve_recent=10),       # 2. near full -> summarize
    ]),
)

# or the one-line default:
agent = Agent(tools=[get_sales_report], context_manager="auto")

# or the offloader plugin with explicit sizes:
agent = Agent(tools=[get_sales_report],
              plugins=[ContextOffloader(max_result_tokens=2500, preview_tokens=500)])
```

The classic managers from the video still work in 1.x:

```python
Agent(conversation_manager=SlidingWindowConversationManager(window_size=20, should_truncate_results=True))
Agent(conversation_manager=SummarizingConversationManager(
    summary_ratio=0.3, preserve_recent_messages=10,
    summarization_agent=cheap_agent,                          # a separate, cheaper summarizer
    proactive_compression={"compression_threshold": 0.85}))   # compress before overflow
```

## What happens when it runs
Real numbers from the offline tests. The tool returns 3,000 rows = **93,469 characters (~23,368 tokens)**:

| Setup | What the model gets for that tool result |
|---|---|
| no context management | all 93,469 chars |
| `ContextOffloader(max_result_tokens=2500, preview_tokens=500)` | 2,519 chars: an "[Offloaded: 1 blocks, ~23,368 tokens]" note + preview + a stored reference; new tool `retrieve_offloaded_content` |
| `Offload.truncate("tool_results").when(block_threshold=2500)` | ~4,088 chars: "[Truncated: 1 block, ~23,368 tokens]" + the **first and last rows**; new tool `retrieve_context` |

Sliding window with `window_size=4`, 5 question/answer turns:

| After turn | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| messages kept | 2 | 4 | 4 | 4 | 4 |
| oldest message kept | question 0 | question 0 | question 1 | question 2 | question 3 |

## Changed since the video (strands 1.70)
- `conversation_manager=` is **deprecated** (removed in v2.0). The new path is `context_manager=` with a preset or a `ContextManager`.
- The strategy conditions were renamed: the course's `.when(threshold=2500)` and `.when(utilization=0.85, ...)` **raise TypeError** in 1.70. Use `block_threshold=` and `context_utilization=`.
- The video quotes a benchmark for `"auto"`; the course later removed that claim as unsourced. Measure on your own workload.
- `ContextManager` lives in `strands.experimental`, so expect changes.

## Key takeaways
- Sliding window: simple, predictable, and it forgets early facts. It never splits a toolUse from its toolResult (video 1:35).
- Summarizing keeps the gist but is **lossy** and costs a model call (video 4:19).
- Offloading fixes the "one giant tool result" problem without losing data: the agent can fetch more when it needs it (video 6:26).
- Start with `"auto"`. Customize only when you see a reason.
- `"agentic"` mode gives the model tools to summarize, truncate and pin by itself (video 8:03).

## Common mistakes
- Truncating a result the current turn **needs** (a price list, for example). Set thresholds above your largest must-read result.
- Summarizing facts you must never lose (ids, amounts). Keep them in structured state, not only in chat text.
- Forgetting that the retrieval tool is a new tool the model can call (it counts toward least privilege).

## Quiz
<details><summary>1. How does the sliding window manager behave?</summary>

It keeps only the newest N messages (window_size) and drops older ones. It never splits a tool call from its result. With should_truncate_results=True it also shortens big tool outputs. (video 1:35-2:37)
</details>

<details><summary>2. Summarizing vs sliding window?</summary>

Sliding drops old messages: simple, but early facts are lost. Summarizing replaces older messages with a summary: keeps the gist, is lossy, costs a model call. (video 2:37-4:19)
</details>

<details><summary>3. What does context offloading do with a large tool result?</summary>

It stores the full result outside the context, keeps a short preview in the context, and gives the agent a tool to fetch more. (video 5:56-6:59)
</details>

<details><summary>4. In the trace, how much smaller is the offloaded result?</summary>

93,469 → 2,519 chars, about 37× smaller.
</details>

## Go deeper
- Strands docs: [Context management](https://strandsagents.com/docs/user-guide/sdk/context-management/) · [Built-in modes](https://strandsagents.com/docs/user-guide/sdk/context-management/built-in-modes/) · [Context offloader](https://strandsagents.com/docs/user-guide/sdk/plugins/context-offloader/) · [Conversation management](https://strandsagents.com/docs/user-guide/sdk/agents/conversation-management/)
