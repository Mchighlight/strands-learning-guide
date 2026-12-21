"""Lesson 4: callback handlers and async streaming.

Three ways to get output out of an agent:
  1. a callback handler (sync, called for every event)
  2. callback_handler=None + the returned result (silent)
  3. stream_async() (async iterator, for web servers)
"""
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from strands import Agent, tool


@tool
def get_price(product: str) -> str:
    """Look up the price of one product.

    Args:
        product: Product name.
    """
    return product + " costs $49"


class BufferedHandler:
    """Collects text chunks and prints whole lines only. Also counts events."""

    def __init__(self):
        self.buffer = ""
        self.lines = []
        self.tool_calls = []

    def __call__(self, **kwargs):
        if "data" in kwargs:
            self.buffer = self.buffer + kwargs["data"]
        if "current_tool_use" in kwargs:
            name = kwargs["current_tool_use"].get("name")
            if name and name not in self.tool_calls:
                self.tool_calls.append(name)
        if kwargs.get("complete") or "result" in kwargs:
            if self.buffer != "":
                self.lines.append(self.buffer)
                print("[assistant] " + self.buffer)
                self.buffer = ""


def build_agent(model=None, callback_handler=None):
    return Agent(model=model, tools=[get_price], callback_handler=callback_handler)


# ---- web server: stream text to the client as it is generated ----
class Ask(BaseModel):
    prompt: str


def create_app(model_factory):
    app = FastAPI()

    @app.post("/stream")
    async def stream(ask: Ask):
        # 1. callback_handler=None: the default handler would print to the server's stdout
        agent = build_agent(model_factory(), callback_handler=None)

        async def generate():
            # 2. stream_async yields the same events a callback handler receives
            async for event in agent.stream_async(ask.prompt):
                if "data" in event:
                    yield event["data"]

        return StreamingResponse(generate(), media_type="text/plain")

    return app


def main(model=None):
    handler = BufferedHandler()
    agent = build_agent(model, callback_handler=handler)
    agent("What does a keyboard cost?")
    print("Tools called:", handler.tool_calls)
    # Serve it: uvicorn needs an app object, for example
    #   app = create_app(lambda: None)   # None -> default provider
    #   uvicorn.run(app, port=8000)
