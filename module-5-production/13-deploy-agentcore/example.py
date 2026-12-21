"""Lesson 13: deploy to Amazon Bedrock AgentCore Runtime.

The agent code stays the same. You add three things:
  1. BedrockAgentCoreApp()          -> the HTTP wrapper AgentCore Runtime expects
  2. @app.entrypoint invoke(...)    -> payload dict in, response dict out
  3. a cloud session manager        -> AgentCoreMemorySessionManager instead of a local one

Run locally: `python run.py 13` (serves http://localhost:8080/invocations);
deploy with the AgentCore CLI (see lesson.md). This file never deploys anything itself.
"""
import os
import threading

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent
from strands.session import SnapshotSessionManager
from strands.storage import LocalFileStorage

app = BedrockAgentCoreApp()

# One microVM serves one runtime session. Keep one agent per (actor, session) and
# run one request at a time, so two quick messages never run as two turns at once.
_lock = threading.Lock()
_cache = {"key": None, "agent": None}
MODEL = None  # None -> default provider; tests put a fake model here


def build_session_manager(actor_id, session_id):
    memory_id = os.environ.get("BEDROCK_AGENTCORE_MEMORY_ID")
    if memory_id is None:
        # Local run: keep the history on disk.
        return SnapshotSessionManager(session_id=session_id, storage=LocalFileStorage("./sessions/" + actor_id))
    # Cloud run: AgentCore Memory keeps short-term history and long-term facts per actor.
    from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig, RetrievalConfig
    from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager
    config = AgentCoreMemoryConfig(
        memory_id=memory_id,
        session_id=session_id,
        actor_id=actor_id,
        retrieval_config={
            "/users/{actorId}/facts": RetrievalConfig(top_k=5),
            "/users/{actorId}/preferences": RetrievalConfig(top_k=5),
        },
    )
    return AgentCoreMemorySessionManager(config, region_name=os.environ.get("AWS_REGION"))


def get_agent(actor_id, session_id):
    key = (actor_id, session_id)
    if _cache["key"] is None:
        _cache["agent"] = Agent(
            model=MODEL,
            system_prompt="You are a helpful support agent. Be brief.",
            session_manager=build_session_manager(actor_id, session_id),
            callback_handler=None,
        )
        _cache["key"] = key
    if _cache["key"] != key:
        raise ValueError("This runtime session belongs to another actor/conversation. Use a new session id.")
    return _cache["agent"]


@app.entrypoint
def invoke(payload, context):
    # 1. validate input: prompt + actor_id from the payload, session id from the runtime
    prompt = payload.get("prompt")
    actor_id = payload.get("actor_id")
    session_id = context.session_id
    if not isinstance(prompt, str) or prompt.strip() == "":
        raise ValueError("Missing field: prompt")
    if not isinstance(actor_id, str) or actor_id.strip() == "":
        raise ValueError("Missing field: actor_id")
    if not session_id:
        raise ValueError("Missing runtime session id")
    # 2. one request at a time for this session
    with _lock:
        agent = get_agent(actor_id, session_id)
        response = agent(prompt)
    # 3. dict out (do not log the prompt: it can hold personal data)
    return {"response": str(response).strip()}


def main(model=None):
    global MODEL
    MODEL = model
    app.run()  # http://localhost:8080/invocations


if __name__ == "__main__":
    main()
