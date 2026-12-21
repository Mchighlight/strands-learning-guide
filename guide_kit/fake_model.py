"""ScriptedModel: a fake Strands model that plays back a fixed script.

It never calls a network. Each call to stream() takes the next turn from the
script and yields the same StreamEvent dicts a real provider yields:

    messageStart -> contentBlockStart -> contentBlockDelta -> contentBlockStop -> messageStop

A tool turn ends with stopReason "tool_use", so the agent loop runs the tool
and calls the model again. A text turn ends with "end_turn", so the loop stops.

It also records what the harness sent on every call (message count, tool
names, system prompt, last message text), so tests can check real numbers.
"""

import json
from typing import Any

from strands.models.model import Model


def tool_turn(name, tool_input, tool_use_id=None):
    """One model turn that asks the harness to run a tool."""
    return {"kind": "tool", "name": name, "input": tool_input, "id": tool_use_id}


def text_turn(text):
    """One model turn that answers with plain text (ends the loop)."""
    return {"kind": "text", "text": text}


class ScriptedModel(Model):
    def __init__(self, turns):
        self.turns = list(turns)
        self.next_index = 0
        self.calls = []
        self.config = {"model_id": "scripted-fake"}

    # ----- required Model methods -----
    def update_config(self, **model_config: Any) -> None:
        for key in model_config:
            self.config[key] = model_config[key]

    def get_config(self) -> Any:
        return self.config

    async def structured_output(self, output_model, prompt, system_prompt=None, **kwargs):
        raise NotImplementedError("ScriptedModel has no structured output yet")
        yield {}  # pragma: no cover  (makes this an async generator)

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
        # 1. record what the harness sent on this call
        tool_names = []
        if tool_specs is not None:
            for i in range(0, len(tool_specs)):
                tool_names.append(tool_specs[i]["name"])
        last_text = ""
        if len(messages) > 0:
            for block in messages[-1]["content"]:
                if "text" in block:
                    last_text = last_text + block["text"]
        self.calls.append({
            "call": len(self.calls) + 1,
            "messages_in": len(messages),
            "tools": tool_names,
            "system_prompt": system_prompt,
            "last_text": last_text,
        })

        # 2. pick the next scripted turn
        if self.next_index >= len(self.turns):
            raise RuntimeError("ScriptedModel ran out of turns at call " + str(len(self.calls)))
        turn = self.turns[self.next_index]
        self.next_index = self.next_index + 1

        # 3. yield the stream events for that turn
        yield {"messageStart": {"role": "assistant"}}
        if turn["kind"] == "tool":
            tool_use_id = turn["id"]
            if tool_use_id is None:
                tool_use_id = "tooluse_" + str(self.next_index)
            yield {"contentBlockStart": {"start": {"toolUse": {"toolUseId": tool_use_id, "name": turn["name"]}}}}
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(turn["input"])}}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "tool_use"}}
        else:
            # stream the text word by word, like a real model sends small chunks
            yield {"contentBlockStart": {"start": {}}}
            words = turn["text"].split(" ")
            for i in range(0, len(words)):
                chunk = words[i]
                if i < len(words) - 1:
                    chunk = chunk + " "
                yield {"contentBlockDelta": {"delta": {"text": chunk}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "end_turn"}}
