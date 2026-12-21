# Lesson 8: Persisting conversations with session managers

> **Video:** [Persistent memory with session managers (5:30)](https://www.youtube.com/watch?v=HqGIYRXo6WE) · **Course code:** [samples/09-persistent-memory](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/09-persistent-memory) · **Run it:** [`example.py`](example.py)

## The question
My process restarts, or the user comes back tomorrow. How does the agent remember the conversation?

## Short answer
Give the agent a **session manager** with a `session_id`. It loads the saved history when the agent starts and saves automatically as the conversation goes. Another Agent created later with the **same session_id** continues where the first one stopped. Session managers are **hook providers** under the hood, so you never call `save()` (video 2:32).

```mermaid
sequenceDiagram
    participant A1 as Agent (run 1)
    participant SM as Session manager
    participant S as Storage (disk / S3 / AgentCore Memory)
    A1->>SM: start (session_id = s-1)
    SM->>S: load s-1 (nothing yet)
    A1->>SM: after invocation
    SM->>S: save messages + state
    Note over A1: process restarts
    participant A2 as Agent (run 2)
    A2->>SM: start (session_id = s-1)
    SM->>S: load s-1
    S-->>A2: 2 earlier messages restored
```

## Code
```python
from strands import Agent
from strands.session import SnapshotSessionManager
from strands.storage import LocalFileStorage

def build_agent(session_id):
    return Agent(
        session_manager=SnapshotSessionManager(session_id=session_id, storage=LocalFileStorage("./sessions")),
        system_prompt="Use earlier messages; don't ask again for facts you already have.",
    )

first = build_agent("demo-session")
first("My customer id is C-100.")
# ... restart ...
second = build_agent("demo-session")
print(len(second.messages))            # 2: restored before the new call
second("What is my customer id?")
```

Swap the storage and nothing else changes (video 3:03):

```python
from strands.session.s3_session_manager import S3SessionManager
S3SessionManager(session_id=session_id, bucket="my-bucket", prefix="sessions/", region_name="us-east-1")
```

The video's `FileSessionManager(session_id=..., storage_dir="./sessions")` also still works (it is in `example.py` as `build_agent_classic`).

## What happens when it runs
From the offline tests:

| Step | Value |
|---|---|
| Run 1: "My customer id is C-100." | 2 messages saved |
| Run 2: a new Agent, same session id | `len(messages) == 2` before it is called |
| Files on disk (Snapshot) | `session/s-1/scopes/agent/default/snapshots/snapshot_latest.json` |
| Files on disk (classic FileSessionManager) | `session_s-1/session.json`, `session_s-1/agents/agent_default/agent.json`, and one `.../messages/message_N.json` per message |
| A different session id | starts with 0 messages |

## Changed since the video (strands 1.70)
- `FileSessionManager` is **deprecated** (removed in v2.0). Use `SnapshotSessionManager` with a storage backend such as `LocalFileStorage`.
- The Snapshot manager saves after each invocation by default (`save_latest_on="invocation"`). Set `save_latest_on="message"` to save every message.
- The video's S3 and file examples still work in 1.x (the course's update notes say so too).

## Key takeaways
- `session_id` = one conversation. In a real app, make it per user conversation, never a fixed string.
- Session managers persist the **conversation and agent state** only. Other context (database rows, documents, preferences) still comes from tools at run time (video 4:37).
- Long-term memory across conversations (facts, preferences) is a separate layer: AgentCore Memory or memory stores (video 4:05, lesson 13).

## Common mistakes
- One hard-coded session id for every user: everyone shares one history.
- Keeping two copies of history (a session manager **and** your own database) that drift apart. Pick one source of truth.
- Storing personal data in session files without thinking about retention.

## Quiz
<details><summary>1. How are session managers implemented?</summary>

As hook providers: they load when the agent starts and save as messages are added and after each invocation. No save() call. (video 2:32-3:03)
</details>

<details><summary>2. What do you change to move from local files to S3?</summary>

Only the session manager (or its storage backend). The agent code stays the same. (video 3:03)
</details>

<details><summary>3. Does a session manager also give the agent your database data?</summary>

No. It persists the conversation only. Other data comes from tools at run time. (video 4:37)
</details>

## Go deeper
- Strands docs: [Session management](https://strandsagents.com/docs/user-guide/sdk/agents/session-management/) · [Migrating sessions to snapshots](https://strandsagents.com/docs/user-guide/sdk/agents/migrate-repository-sessions/) · [Memory overview](https://strandsagents.com/docs/user-guide/sdk/memory/overview/)
