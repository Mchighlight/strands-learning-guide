# Lesson 10: Graph workflows

> **Video:** [Graph workflows (5:19)](https://www.youtube.com/watch?v=jDeV2V5fJUQ) · **Course code:** [samples/11-graphs](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/11-graphs) · **Run it:** [`example.py`](example.py)

## The question
Some work must happen in a fixed order: research first, then analysis, then a report. How do I make that order guaranteed?

## Short answer
Build a **graph**. Each node is an agent (or another multi-agent system). Each edge is a dependency. A node runs only after **all** its upstream nodes finish. Independent nodes run **in parallel** (video 0:00, 1:01).

```mermaid
flowchart LR
    R[research] --> A[analysis]
    R --> S[summary]
    A --> W[report]
    S --> W
```

`analysis` and `summary` both depend only on `research`, so they run at the same time. `report` waits for both.

## Code
```python
from strands.multiagent import GraphBuilder

builder = GraphBuilder()
builder.add_node(researcher, "research")         # 1. nodes: agent + id
builder.add_node(analyst, "analysis")
builder.add_node(summarizer, "summary")
builder.add_node(writer, "report")
builder.add_edge("research", "analysis")          # 2. edges: dependencies
builder.add_edge("research", "summary")
builder.add_edge("analysis", "report")
builder.add_edge("summary", "report")
builder.set_execution_timeout(600)                # 3. a safety limit for the whole graph (seconds)
graph = builder.build()                           # 4. validates the graph

result = graph("Remote work in small companies")  # 5. run with a task string
```

## What happens when it runs
From the offline test (each node is a scripted agent):

| Step | Value |
|---|---|
| execution order | `research` → `analysis` + `summary` (either order, parallel) → `report` |
| what `research` receives | the task only |
| what `report` receives | the original task **plus** each dependency's output, **labeled by node id** ("analysis" → PATTERN, "summary" → SUMMARY) |
| result | `result.results["report"].result` = "REPORT"; `result.execution_order` lists the nodes |

`invocation_state` is a shared dict passed to every node that the model **does not see**: user ids, flags, config (video 2:32).

## Four common shapes (video 3:02)
| Shape | Edges |
|---|---|
| Sequential pipeline | A → B → C |
| Parallel fan-out + aggregation | A → (B, C) → D, as above |
| Conditional branching | an edge with a condition function decides whether a node runs |
| Feedback loop | B → A again (a cyclic graph) |

For cycles, set `builder.set_max_node_executions(n)` so a loop can't run forever. Use `builder.reset_on_revisit(True)` to clear a node's history each time it runs again (video 4:02).

## Key takeaways
- You fix the order; the model does the work inside each node.
- Fan-in nodes get every upstream output, labeled. Write their prompts to expect that.
- Trade-off: the structure is fixed up front. If the path depends on what you discover, use a swarm (lesson 11).

## Common mistakes
- A cycle with no `set_max_node_executions`: infinite loop risk.
- Putting things that must stay private (user ids, secrets) in the task text instead of `invocation_state`.
- Reusing one Agent object as two nodes. Each node needs its own agent.

## Quiz
<details><summary>1. How do you make agent C run only after A and B both finish?</summary>

Add edges A → C and B → C. A node waits for all its upstream nodes, and A and B can run in parallel. (video 1:01)
</details>

<details><summary>2. What input does a downstream node get?</summary>

The original task plus each dependency's output, labeled by node id. (video 2:01)
</details>

<details><summary>3. How do you stop a cyclic graph from looping forever?</summary>

`set_max_node_executions(n)`, plus an overall `set_execution_timeout`. (video 4:02)
</details>

## Go deeper
- Strands docs: [Graph](https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph/) · [Graph components](https://strandsagents.com/docs/user-guide/sdk/multi-agent/graph-components/)
