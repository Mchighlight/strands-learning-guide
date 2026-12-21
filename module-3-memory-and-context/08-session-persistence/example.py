"""Lesson 8: persist a conversation across restarts with a session manager.

Same session_id -> the next Agent loads the earlier messages and state.
Session managers are hook providers: they load when the agent starts and save
automatically (here: after every invocation). You never call save().

strands 1.70: SnapshotSessionManager + a storage backend is the current API.
The video's FileSessionManager still works but is deprecated (removed in v2.0).
"""
import os

from strands import Agent
from strands.session import SnapshotSessionManager
from strands.storage import LocalFileStorage


def build_agent(session_id, storage_dir="./sessions", model=None):
    session_manager = SnapshotSessionManager(session_id=session_id, storage=LocalFileStorage(storage_dir))
    return Agent(
        model=model,
        session_manager=session_manager,
        system_prompt="You are a support agent. Use earlier messages; don't ask again for facts you already have.",
        callback_handler=None,
    )


def build_agent_classic(session_id, storage_dir="./sessions", model=None):
    # The video's version: one JSON file per message. Deprecated in 1.70.
    from strands.session.file_session_manager import FileSessionManager
    return Agent(model=model, session_manager=FileSessionManager(session_id=session_id, storage_dir=storage_dir),
                 callback_handler=None)


def build_cloud_agent(session_id, bucket, model=None):
    # Same agent, different storage: swap the session manager, nothing else changes.
    from strands.session.s3_session_manager import S3SessionManager
    session_manager = S3SessionManager(session_id=session_id, bucket=bucket, prefix="sessions/", region_name=os.environ.get("AWS_REGION"))
    return Agent(model=model, session_manager=session_manager, callback_handler=None)


def list_saved_files(storage_dir):
    found = []
    for root, dirs, files in os.walk(storage_dir):
        for name in files:
            found.append(os.path.relpath(os.path.join(root, name), storage_dir))
    found.sort()
    return found


def main(model=None):
    first = build_agent("demo-session", model=model)
    first("My customer id is C-100.")
    # ... the process restarts here ...
    second = build_agent("demo-session", model=model)
    print("Messages restored:", len(second.messages))
    print(second("What is my customer id?"))
