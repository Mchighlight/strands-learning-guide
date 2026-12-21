"""Lesson 2: one agent, many model providers.

The agent code never changes. Only the model object does.
Every other lesson example gets its model from build_model() below,
so you can run the whole guide on a free local model with MODEL_PROVIDER=ollama.
"""
import os

from strands import Agent


def build_model(provider, model_id=None):
    # 1. Amazon Bedrock (the Strands default). Needs AWS credentials + model access.
    if provider == "bedrock":
        from strands.models.bedrock import BedrockModel
        if model_id is None:
            return BedrockModel()  # SDK default model id
        return BedrockModel(model_id=model_id)

    # 2. Anthropic API. Needs ANTHROPIC_API_KEY.
    if provider == "anthropic":
        from strands.models.anthropic import AnthropicModel
        return AnthropicModel(
            client_args={"api_key": os.environ["ANTHROPIC_API_KEY"]},
            model_id=model_id,
            max_tokens=2048,
        )

    # 3. OpenAI API. Needs OPENAI_API_KEY.
    if provider == "openai":
        from strands.models.openai import OpenAIModel
        return OpenAIModel(
            client_args={"api_key": os.environ["OPENAI_API_KEY"]},
            model_id=model_id,
        )

    # 4. Ollama on your own machine. Free, offline, smaller models.
    if provider == "ollama":
        from strands.models.ollama import OllamaModel
        if model_id is None:
            model_id = "llama3.2"
        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        return OllamaModel(host=host, model_id=model_id)

    raise ValueError("Unknown provider: " + provider)


def model_from_env():
    provider = os.environ.get("MODEL_PROVIDER", "bedrock")
    model_id = os.environ.get("MODEL_ID")
    return build_model(provider, model_id)


def main(model=None):
    if model is None:
        model = model_from_env()
    agent = Agent(model=model, callback_handler=None)
    print(agent("In one sentence, what is an AI agent?"))
