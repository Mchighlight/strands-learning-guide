# Lesson 13: Deploying with Amazon Bedrock AgentCore

> **Video:** [Deploying agents to the cloud (10:29)](https://www.youtube.com/watch?v=S_ZRZFDJ6wE) · **Course code:** [samples/14-deploy](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/14-deploy) · **Run it locally:** [`example.py`](example.py) → `python run.py 13`

## The question
The agent works on my laptop. How do I run it in the cloud with per-user memory and traces, without rewriting it?

## Short answer
**Amazon Bedrock AgentCore** is a set of services you can use together or alone: **Runtime** (runs each session in an isolated microVM), **Memory** (conversation history plus long-term facts), **Gateway** (turns APIs into MCP tools), **Identity**, **Observability** and **Evaluations** (video 0:00). Most of the agent code stays the same (video 1:01). You add:

1. `app = BedrockAgentCoreApp()`: the HTTP wrapper Runtime expects.
2. `@app.entrypoint def invoke(payload, context)`: a payload dict in, a response dict out.
3. A cloud session manager: `AgentCoreMemorySessionManager` instead of a local one. This is the same swap as lesson 8.

```mermaid
flowchart LR
    C[Client / your API] -->|"invoke: payload + runtime session id"| R[AgentCore Runtime<br/>one microVM per session]
    R --> E["@app.entrypoint invoke()"]
    E --> A[Same Strands Agent]
    A --> M[(AgentCore Memory<br/>actor_id = user<br/>session_id = conversation)]
    A --> O[Observability:<br/>traces, spans, messages]
```

## Code
```python
from bedrock_agentcore.runtime import BedrockAgentCoreApp

app = BedrockAgentCoreApp()
_lock = threading.Lock()

@app.entrypoint
def invoke(payload, context):
    prompt = payload.get("prompt")                      # 1. validate the input
    actor_id = payload.get("actor_id")
    session_id = context.session_id                     #    the session id comes from the runtime
    if not isinstance(prompt, str) or prompt.strip() == "":
        raise ValueError("Missing field: prompt")
    if not isinstance(actor_id, str) or actor_id.strip() == "":
        raise ValueError("Missing field: actor_id")
    with _lock:                                         # 2. one request at a time per session
        agent = get_agent(actor_id, session_id)         #    one agent per (actor, session)
        response = agent(prompt)
    return {"response": str(response).strip()}          # 3. dict out; don't log the prompt (PII)

if __name__ == "__main__":
    app.run()                                           # http://localhost:8080/invocations
```

The memory-backed session manager:

```python
config = AgentCoreMemoryConfig(
    memory_id=os.environ["BEDROCK_AGENTCORE_MEMORY_ID"],
    session_id=session_id,
    actor_id=actor_id,
    retrieval_config={                                   # long-term memories injected into context
        "/users/{actorId}/facts": RetrievalConfig(top_k=5),
        "/users/{actorId}/preferences": RetrievalConfig(top_k=5),
    },
)
session_manager = AgentCoreMemorySessionManager(config, region_name=os.environ["AWS_REGION"])
```

Deploying with the AgentCore CLI (video 3:36-5:38; check the current CLI docs for exact flags): `agentcore create` → `agentcore add memory` → `agentcore deploy` → `agentcore invoke` with the same session id to continue a conversation. **This creates billable AWS resources.** This guide's tests never deploy.

## What happens when it runs
The offline test calls `invoke()` directly, with no AWS involved:

| Call | Result |
|---|---|
| `{"prompt": "I'm Alex.", "actor_id": "user-1"}` | `{"response": "Hi Alex."}` |
| `{"prompt": "What's my name?", "actor_id": "user-1"}`, same session | the model saw 3 messages (turn 1 + the new prompt) → "You said your name is Alex." |
| same session, `actor_id: "user-2"` | `ValueError`: the session belongs to another actor |
| no prompt | `ValueError: Missing field: prompt` |

## Key takeaways
- `actor_id` = the user; `session_id` = one conversation. Long-term memory is keyed by actor (video 2:03).
- Bind one runtime session to one actor and conversation, and serialize requests, so two quick messages don't run as two turns at once. (The course added this lock in a later update.)
- Observability needs the OpenTelemetry distro (`aws-opentelemetry-distro`) in your dependencies, so traces leave the container (video 3:05, 7:11).
- The runtime is only part of a product. You still need auth (IAM or OAuth), rate limits, retries, monitoring and error handling (video 9:15).

## Common mistakes
- Logging raw prompts (the course sample logs the first 50 characters, which can hold personal data).
- Exposing a public endpoint without an authorizer: anyone can run up your model bill.
- Hard-coding the region and memory id. Read them from the environment.
- Forgetting to delete cloud resources after experiments.

## Quiz
<details><summary>1. What stays the same when you deploy to AgentCore?</summary>

The agent itself: the same Agent, tools, plugins and prompt. You add a thin wrapper (BedrockAgentCoreApp + @app.entrypoint + app.run()) and swap the session manager. (video 1:01, 2:34)
</details>

<details><summary>2. What do actor_id and session_id mean in AgentCore Memory?</summary>

actor_id = the user (long-term facts and preferences are stored per actor); session_id = one conversation.
</details>

<details><summary>3. Name three things a deployed agent still needs around it.</summary>

Any three of: auth, rate limits, retries, monitoring, error handling, an API gateway. (video 9:15)
</details>

## Go deeper
- Strands docs: [Deploy to Bedrock AgentCore (Python)](https://strandsagents.com/docs/user-guide/sdk/deploy/deploy_to_bedrock_agentcore/python/) · [Observability](https://strandsagents.com/docs/user-guide/sdk/observability-evaluation/observability/)
