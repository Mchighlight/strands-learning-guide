# Lesson 2: Model providers

> **Video:** [Switching model providers (3:26)](https://www.youtube.com/watch?v=NAEX4ORLkbQ) · **Course code:** [samples/02-model-providers](https://github.com/aws-samples/sample-building-with-strands-course/tree/main/samples/02-model-providers) · **Run it:** [`example.py`](example.py)

## The question
How do I run the same agent on Bedrock, Anthropic, OpenAI or a free local model without rewriting it?

## Short answer
Make a **model object** and pass it as `Agent(model=...)`. The agent code does not change. Only the model object does.

```mermaid
flowchart LR
    A[Same Agent code] --> M{model=}
    M --> B[BedrockModel]
    M --> C[AnthropicModel]
    M --> D[OpenAIModel]
    M --> E[OllamaModel<br/>local, free]
```

## Code
This guide's [`example.py`](example.py) is the provider switch that **every other lesson uses**. So `MODEL_PROVIDER=ollama python run.py 05` runs lesson 5 on a free local model.

```python
def build_model(provider, model_id=None):
    if provider == "bedrock":                      # default; needs AWS credentials + model access
        from strands.models.bedrock import BedrockModel
        if model_id is None:
            return BedrockModel()                  # the SDK's default model id
        return BedrockModel(model_id=model_id)
    if provider == "anthropic":                    # needs ANTHROPIC_API_KEY
        from strands.models.anthropic import AnthropicModel
        return AnthropicModel(client_args={"api_key": os.environ["ANTHROPIC_API_KEY"]},
                              model_id=model_id, max_tokens=2048)
    if provider == "openai":                       # needs OPENAI_API_KEY
        from strands.models.openai import OpenAIModel
        return OpenAIModel(client_args={"api_key": os.environ["OPENAI_API_KEY"]}, model_id=model_id)
    if provider == "ollama":                       # free, offline: `ollama pull llama3.2` first
        from strands.models.ollama import OllamaModel
        return OllamaModel(host="http://localhost:11434", model_id=model_id or "llama3.2")
    raise ValueError("Unknown provider: " + provider)

agent = Agent(model=build_model("ollama"))
```

## Why use more than one model
| Use | Why (video) |
|---|---|
| A different model per agent role | Models are good at different things (0:00) |
| A **different provider for evaluation** | Generation and verification should not share the same training patterns (0:27) |
| A local model | Cheap experiments, offline work, private data. The trade-off is capability (2:39) |
| A cheaper model for simple steps | Summaries, judges, classification (lessons 6, 7, 12) |

## Key takeaways
- `model=` is the only thing that changes between providers.
- Keys come from env vars or a secrets store, never from code.
- Argument shapes differ a little. Anthropic wants `max_tokens=` at the top level; OpenAI puts it inside `params={...}`.
- In 1.70 the default Bedrock model id is a Claude Sonnet profile (`BedrockModel()` with no `model_id`).

## Common mistakes
- Copying a model id from a tutorial. Ids change. Check your provider's current list.
- Forgetting Bedrock model access. The first call fails until access is granted for that account and region.
- Running the course's `model_providers.py` and expecting Bedrock. As shipped it calls **Ollama** (only the Ollama block is live), so it needs `ollama pull` first.

## Quiz
<details><summary>1. Why might an eval use a different provider than the agent?</summary>

So you don't rely on the same model and training patterns for both generation and verification. (video 0:27-0:40)
</details>

<details><summary>2. What changes in the Agent code when you switch from Bedrock to Ollama?</summary>

Only the `model=` object. Tools, prompt and hooks stay the same.
</details>

<details><summary>3. Name two reasons to run a local model.</summary>

Low-cost experiments, offline work, privacy-sensitive data. (video 2:39)
</details>

## Go deeper
- Strands docs: [Model providers](https://strandsagents.com/docs/user-guide/sdk/model-providers/) · [Ollama](https://strandsagents.com/docs/user-guide/sdk/model-providers/ollama/)
