# Lesson 11: Swarms

> **Video:** [Agent swarms (5:55)](https://www.youtube.com/watch?v=yG-5rIJoh_8) · **Course code:** [samples/12-swarms](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/12-swarms) · **Run it:** [`example.py`](example.py)

## The question
Sometimes you can't draw the path ahead of time. In incident triage, the next step depends on what the last agent found. How do agents decide among themselves who goes next?

## Short answer
A **swarm** is a team of agents that **hand off** work to each other. Strands gives every agent in a swarm a `handoff_to_agent` tool. A handoff is a **full transfer of control**: the next agent takes over with the shared context (the task, earlier findings, the handoff history). It is not a call that waits for a reply (video 1:10, 3:28).

```mermaid
flowchart LR
    T[triage] -- handoff_to_agent --> L[log_analyst]
    L -- read_error_logs --> L
    L -- handoff_to_agent --> D[deploy_reviewer]
    D -- list_recent_deploys --> D
    D --> F[final answer]
```

## Code
```python
from strands.multiagent import Swarm

swarm = Swarm(
    [triage, log_analyst, deploy_reviewer],
    entry_point=triage,
    max_handoffs=10,                          # total handoffs allowed
    max_iterations=10,                        # total agent turns allowed
    execution_timeout=300.0,                  # seconds for the whole swarm
    node_timeout=120.0,                       # seconds per agent turn
    repetitive_handoff_detection_window=6,    # look at the last 6 handoffs...
    repetitive_handoff_min_unique_agents=2,   # ...stop if fewer than 2 different agents
)
result = swarm("Checkout API error rate jumped at 14:05. Find the cause.")
```

Each agent needs a `name` and a prompt that says when to hand off and to whom.

## What happens when it runs
From the offline test:

| Step | Agent | Action |
|---|---|---|
| 1 | triage | `handoff_to_agent(agent_name="log_analyst", message="Check checkout logs")` |
| 2 | log_analyst | `read_error_logs` → "412 errors since 14:05, all 'connection pool exhausted'" |
| 3 | log_analyst | `handoff_to_agent("deploy_reviewer", "Pool exhausted since 14:05")` |
| 4 | deploy_reviewer | `list_recent_deploys` → "deploy v2.3.1 at 14:02 changed db pool size 50 -> 5" |
| 5 | deploy_reviewer | "Root cause: v2.3.1 cut the db pool from 50 to 5." |

`result.node_history` = triage → log_analyst → deploy_reviewer; `result.status` = completed. `handoff_to_agent` was in triage's tool list without us adding it.

## Safety limits (video 1:42-2:17)
The risk unique to swarms: two agents keep passing the task back and forth ("ping-pong") and burn tokens until a timeout. Set all the limits above. The repetitive-handoff pair stops two agents from bouncing. The SDK has defaults (for example `max_handoffs=20` and `execution_timeout=900`), but choose your own.

## Which pattern? (video 4:04, 5:06)
| Pattern | Who decides the next step | Use when |
|---|---|---|
| Agents as tools | the orchestrator model | there's a clear manager and specialists |
| Graph | you (edges) | you can draw the path ahead of time |
| Swarm | the agents (handoffs) | the team must figure out the path as it goes |

Patterns nest: a graph node can be a swarm, and a swarm agent can call agents-as-tools.

## Common mistakes
- No limits, or only a global timeout. Set handoff, iteration, per-node and repetition limits.
- Prompts that don't say when to hand off: agents either never hand off or always do.
- Using a swarm for a flow you could draw. A graph is cheaper and testable.

## Quiz
<details><summary>1. What happens in a swarm handoff?</summary>

The current agent calls `handoff_to_agent`. Its turn ends and the named agent takes full control with the shared context. It is not a call that returns. (video 1:12, 3:28)
</details>

<details><summary>2. What safety risk is unique to swarms, and how do you limit it?</summary>

Endless handoffs (ping-pong) that burn tokens. Limit it with max_handoffs, max_iterations, execution_timeout, node_timeout and the repetitive-handoff detection settings. (video 1:42-2:17)
</details>

<details><summary>3. Graph or swarm for "always validate, then price, then quote"?</summary>

A graph: the path is known ahead of time.
</details>

## Go deeper
- Strands docs: [Swarm](https://strandsagents.com/docs/user-guide/sdk/multi-agent/swarm/) · [Multi-agent patterns](https://strandsagents.com/docs/user-guide/sdk/multi-agent/multi-agent-patterns/)
