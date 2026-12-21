# Lesson 4: Callback handlers and streaming

> **Video:** [Callbacks and response streaming (3:22)](https://www.youtube.com/watch?v=PtdHZBbm1Ys) · **Course code:** [samples/04-callbacks-streaming](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/04-callbacks-streaming) · **Run it:** [`example.py`](example.py)

## The question
How do I get the agent's output out of the loop: into a terminal, a web page, or another program?

## Short answer
Three ways:
1. **A callback handler**: a function Strands calls for every event (text chunk, tool call, final result). By default it prints to stdout.
2. **`callback_handler=None`**: print nothing, and read the returned result.
3. **`stream_async()`**: an async iterator of the same events, for web servers (FastAPI, aiohttp).

```mermaid
flowchart LR
    L[Agent loop events] --> H{output path}
    H -->|callback_handler=fn| CB["fn(**event) per event"]
    H -->|callback_handler=None| R[only the returned AgentResult]
    H -->|stream_async| IT["async for event in ..."] --> W[HTTP response chunks]
```

## Code
A buffered handler, which prints whole replies only:

```python
class BufferedHandler:
    def __init__(self):
        self.buffer = ""
        self.lines = []
        self.tool_calls = []

    def __call__(self, **kwargs):
        if "data" in kwargs:                       # 1. a text chunk
            self.buffer = self.buffer + kwargs["data"]
        if "current_tool_use" in kwargs:           # 2. a tool call is being built
            name = kwargs["current_tool_use"].get("name")
            if name and name not in self.tool_calls:
                self.tool_calls.append(name)
        if kwargs.get("complete") or "result" in kwargs:   # 3. the reply is finished
            if self.buffer != "":
                self.lines.append(self.buffer)
                print("[assistant] " + self.buffer)
                self.buffer = ""

agent = Agent(tools=[get_price], callback_handler=BufferedHandler())
```

Streaming to a browser with FastAPI:

```python
@app.post("/stream")
async def stream(ask: Ask):
    agent = Agent(callback_handler=None)          # 1. a fresh agent per request; no stdout printing

    async def generate():
        async for event in agent.stream_async(ask.prompt):   # 2. same events as a handler
            if "data" in event:
                yield event["data"]               # 3. send each text chunk

    return StreamingResponse(generate(), media_type="text/plain")
```

## What happens when it runs
From the offline tests:

| Case | Result |
|---|---|
| Buffered handler, the model calls `get_price` then answers | `tool_calls == ["get_price"]`, one whole line "A keyboard costs $49." |
| `stream_async`, reply "one two three" | chunks `"one "`, `"two "`, `"three"`; the **last event holds `result`** |
| FastAPI `POST /stream` | status 200, body "Streaming works fine" |

Common event keys: `data` (text chunk), `current_tool_use`, `message` (a full message was added), `result` (the final AgentResult), plus lifecycle flags such as `init_event_loop`, `start_event_loop` and `complete`.

## Key takeaways
- In a server, set `callback_handler=None`. Otherwise the default handler also prints every reply to the server's stdout (video 2:42).
- `stream_async` is the output channel for async apps. Callbacks fit scripts and sync code.
- Build a fresh agent per request (or per conversation). Don't share one agent across users.

## Common mistakes
- Calling the course's FastAPI example "SSE". It is plain chunked text. For real Server-Sent Events, format `data: ...\n\n` lines and use `media_type="text/event-stream"`.
- Writing `Agent(callback=None)` or calling `agent.generate(...)`. Neither exists. The names are `callback_handler=None` and `agent(...)` / `agent.stream_async(...)`.

## Quiz
<details><summary>1. Why set callback_handler=None in a FastAPI server?</summary>

So the default handler doesn't also print everything to the server's stdout. `stream_async` is your output channel to the client. (video 2:42)
</details>

<details><summary>2. Which stream event carries the final AgentResult?</summary>

The last one, under the key `result`.
</details>

<details><summary>3. What do a callback handler and stream_async have in common?</summary>

They receive the same event dicts. One is pushed to your function; the other you pull with `async for`.
</details>

## Go deeper
- Strands docs: [Callback handlers](https://strandsagents.com/docs/user-guide/sdk/streaming/callback-handlers/) · [Async iterators](https://strandsagents.com/docs/user-guide/sdk/streaming/async-iterators/) · [Streaming to the browser](https://strandsagents.com/docs/user-guide/sdk/streaming/streaming-to-the-browser-guide/)
