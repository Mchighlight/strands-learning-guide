# Glossary

Short definitions, with the lesson where each term is explained.

| Term | Meaning | Lesson |
|---|---|---|
| Agent | A model plus a harness that runs tools in a loop until the task is done | [1](module-1-agent-fundamentals/01-agent-harness/lesson.md) |
| Agent loop | Model → tool request → harness runs the tool → result into context → model again, until a plain answer | [1](module-1-agent-fundamentals/01-agent-harness/lesson.md) |
| Harness | The runtime around the model: context, tools, rules, memory, compute, identity, observability | [1](module-1-agent-fundamentals/01-agent-harness/lesson.md) |
| Context window | Everything the model sees on one call: system prompt, messages, tool list | [1](module-1-agent-fundamentals/01-agent-harness/lesson.md), [7](module-3-memory-and-context/07-context-engineering/lesson.md) |
| `@tool` | Decorator that turns a Python function into a tool; the docstring is the description, the type hints are the schema | [1](module-1-agent-fundamentals/01-agent-harness/lesson.md) |
| toolUse / toolResult | The message blocks for "model asks for a tool" and "harness returns the result" | [1](module-1-agent-fundamentals/01-agent-harness/lesson.md) |
| Model provider | The backend that serves the model (Bedrock, Anthropic, OpenAI, Ollama, …), chosen with `Agent(model=...)` | [2](module-1-agent-fundamentals/02-model-providers/lesson.md) |
| MCP | Model Context Protocol: a standard way for a program to offer tools to agents | [3](module-1-agent-fundamentals/03-mcp-tools/lesson.md) |
| `MCPClient` | The Strands client for one MCP server; goes in `tools=[...]` | [3](module-1-agent-fundamentals/03-mcp-tools/lesson.md) |
| Tool filtering | `tool_filters={"allowed"/"rejected": [...]}`: show the model only the tools it needs | [3](module-1-agent-fundamentals/03-mcp-tools/lesson.md) |
| Least privilege | Give the agent only the tools and permissions the task needs | [3](module-1-agent-fundamentals/03-mcp-tools/lesson.md) |
| Callback handler | A function called for every agent event (text chunks, tool calls, result) | [4](module-1-agent-fundamentals/04-callbacks-streaming/lesson.md) |
| `stream_async` | Async iterator over the same events, for web servers | [4](module-1-agent-fundamentals/04-callbacks-streaming/lesson.md) |
| Hook | Your code that runs at a fixed lifecycle point (e.g. `BeforeToolCallEvent`) every time | [5](module-2-agent-control/05-hooks-and-plugins/lesson.md) |
| `cancel_tool` | Set on a before-tool event to skip the tool; the message becomes the tool result | [5](module-2-agent-control/05-hooks-and-plugins/lesson.md) |
| Interrupt | Pause the run (`stop_reason == "interrupt"`) and resume later with an `interruptResponse` | [5](module-2-agent-control/05-hooks-and-plugins/lesson.md), [6](module-2-agent-control/06-steering/lesson.md) |
| Plugin | A reusable package of hooks, tools, prompt changes and logic, added with `plugins=[...]` | [5](module-2-agent-control/05-hooks-and-plugins/lesson.md) |
| Skill / Agent Skills | Instruction packages (`SKILL.md`) loaded on demand by the `AgentSkills` plugin | [5](module-2-agent-control/05-hooks-and-plugins/lesson.md) |
| Progressive disclosure | Show only skill names and descriptions at start; load full instructions when needed | [5](module-2-agent-control/05-hooks-and-plugins/lesson.md) |
| Steering | Checks that run inside the loop and return Proceed, Guide or Interrupt | [6](module-2-agent-control/06-steering/lesson.md) |
| Guide | Steering action: cancel the step and send feedback so the agent corrects itself | [6](module-2-agent-control/06-steering/lesson.md) |
| Ledger | `LedgerProvider`: a record of every tool call (name, input, status, result) for steering | [6](module-2-agent-control/06-steering/lesson.md) |
| LLM-as-a-judge | A second model that scores or checks output against a rubric | [6](module-2-agent-control/06-steering/lesson.md), [12](module-5-production/12-evaluation/lesson.md) |
| Context engineering | Choosing what enters the context and when: externalize, select, compress, isolate | [7](module-3-memory-and-context/07-context-engineering/lesson.md) |
| Sliding window | Keep only the newest N messages | [7](module-3-memory-and-context/07-context-engineering/lesson.md) |
| Summarizing | Replace older messages with a model-written summary (lossy) | [7](module-3-memory-and-context/07-context-engineering/lesson.md) |
| Offloading | Store a large tool result outside the context; keep a preview and a retrieve tool | [7](module-3-memory-and-context/07-context-engineering/lesson.md) |
| Proactive compression | Compress before the window is full (e.g. at 85%) | [7](module-3-memory-and-context/07-context-engineering/lesson.md) |
| Session manager | Saves and restores a conversation by `session_id` (a hook provider) | [8](module-3-memory-and-context/08-session-persistence/lesson.md) |
| Orchestrator | The agent that calls specialist agents as tools | [9](module-4-multi-agent/09-agents-as-tools/lesson.md) |
| Graph | Agents as nodes, dependencies as edges; you fix the order | [10](module-4-multi-agent/10-graph-workflows/lesson.md) |
| `invocation_state` | Shared data for all nodes or tools that the model does not see | [10](module-4-multi-agent/10-graph-workflows/lesson.md) |
| Swarm | Agents that hand off control to each other with `handoff_to_agent` | [11](module-4-multi-agent/11-swarms/lesson.md) |
| Handoff | A full transfer of control to another swarm agent (not a call that returns) | [11](module-4-multi-agent/11-swarms/lesson.md) |
| Case / Experiment / Evaluator | An eval input; the run of cases × evaluators; the scorer for one case | [12](module-5-production/12-evaluation/lesson.md) |
| Trajectory | The sequence of tool calls the agent made | [12](module-5-production/12-evaluation/lesson.md) |
| Chaos testing | Injecting tool failures or bad tool data to see how the agent copes | [12](module-5-production/12-evaluation/lesson.md) |
| AgentCore Runtime | AWS service that runs agent sessions in isolated microVMs | [13](module-5-production/13-deploy-agentcore/lesson.md) |
| AgentCore Memory | AWS service for conversation history and long-term memory per actor | [13](module-5-production/13-deploy-agentcore/lesson.md) |
| actor_id | The user, in AgentCore Memory | [13](module-5-production/13-deploy-agentcore/lesson.md) |
