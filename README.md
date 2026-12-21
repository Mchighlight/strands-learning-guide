# Strands Agents: a hands-on learning guide

Learn to build AI agents with the [Strands Agents SDK](https://strandsagents.com), from the agent loop to deploying in the cloud. There are 5 modules and 13 lessons. Every lesson has a plain explanation, a diagram, short code, a trace of a real run, common mistakes, a quiz, and a **runnable example that is tested offline** (no account, no cost).

The guide follows the free 14-video AWS course *Building AI agent harnesses with Strands Agents*. All code was checked against **strands-agents 1.70.0**. Where the SDK has changed since the videos, the lesson says so under "Changed since the video".

## What is Strands?
Strands is an open-source Python SDK for building agents. An agent is a **model plus a harness**: the harness builds the context, runs the tools the model asks for, feeds the results back, and repeats until the task is done. Strands lets the model drive and gives you building blocks to control everything around it: tools, MCP, hooks, steering, context management, sessions, multi-agent patterns, evals and deployment.

## Learning path

```mermaid
flowchart LR
    M1["1 · Agent fundamentals<br/>loop · providers · MCP · streaming"] --> M2["2 · Agent control<br/>hooks · skills · steering"]
    M2 --> M3["3 · Memory & context<br/>context engineering · sessions"]
    M3 --> M4["4 · Multi-agent<br/>agents as tools · graphs · swarms"]
    M4 --> M5["5 · Production<br/>evals · AgentCore deploy"]
```

## Modules and lessons

| Module | # | Lesson | You will learn | Video |
|---|---|---|---|---|
| **1. Agent fundamentals** | 01 | [The agent loop and the harness](module-1-agent-fundamentals/01-agent-harness/lesson.md) | how a model + tools becomes an agent; `@tool`; `agent.messages` | [11:05](https://www.youtube.com/watch?v=ZpXWGjISMs8) |
| | 02 | [Model providers](module-1-agent-fundamentals/02-model-providers/lesson.md) | Bedrock, Anthropic, OpenAI, Ollama with the same agent code | [3:26](https://www.youtube.com/watch?v=NAEX4ORLkbQ) |
| | 03 | [Tools from MCP servers](module-1-agent-fundamentals/03-mcp-tools/lesson.md) | `MCPClient`, tool filtering, tool security | [6:43](https://www.youtube.com/watch?v=Pucmy0GZkeI) |
| | 04 | [Callbacks and streaming](module-1-agent-fundamentals/04-callbacks-streaming/lesson.md) | callback handlers, `stream_async`, FastAPI streaming | [3:22](https://www.youtube.com/watch?v=PtdHZBbm1Ys) |
| **2. Agent control** | 05 | [Hooks, plugins and skills](module-2-agent-control/05-hooks-and-plugins/lesson.md) | approval gates with interrupts, tool-call limits, progressive disclosure | [5:52](https://www.youtube.com/watch?v=Zamh36RWKz8) + [5:10](https://www.youtube.com/watch?v=dnChw1mfc5M) |
| | 06 | [Steering](module-2-agent-control/06-steering/lesson.md) | Proceed / Guide / Interrupt; deterministic vs LLM judges | [8:28](https://www.youtube.com/watch?v=5rwTCUFV4Ak) |
| **3. Memory & context** | 07 | [Context engineering](module-3-memory-and-context/07-context-engineering/lesson.md) | offloading, truncation, summaries, `context_manager="auto"` | [8:46](https://www.youtube.com/watch?v=6zbbYm902MQ) |
| | 08 | [Session persistence](module-3-memory-and-context/08-session-persistence/lesson.md) | session managers, local vs S3 storage | [5:30](https://www.youtube.com/watch?v=HqGIYRXo6WE) |
| **4. Multi-agent** | 09 | [Agents as tools](module-4-multi-agent/09-agents-as-tools/lesson.md) | orchestrator + isolated specialists | [5:03](https://www.youtube.com/watch?v=_QcD5KBe3ZQ) |
| | 10 | [Graph workflows](module-4-multi-agent/10-graph-workflows/lesson.md) | `GraphBuilder`, parallel nodes, fan-in, cycles | [5:19](https://www.youtube.com/watch?v=jDeV2V5fJUQ) |
| | 11 | [Swarms](module-4-multi-agent/11-swarms/lesson.md) | handoffs, safety limits, choosing a pattern | [5:55](https://www.youtube.com/watch?v=yG-5rIJoh_8) |
| **5. Production** | 12 | [Evaluating agents](module-5-production/12-evaluation/lesson.md) | cases, trajectory and policy evaluators, LLM judges, chaos | [7:12](https://www.youtube.com/watch?v=rDtcfG4aZV4) |
| | 13 | [Deploying with AgentCore](module-5-production/13-deploy-agentcore/lesson.md) | `BedrockAgentCoreApp`, AgentCore Memory, sessions, observability | [10:29](https://www.youtube.com/watch?v=S_ZRZFDJ6wE) |

Also: [Glossary](GLOSSARY.md) · [Image sources](IMAGE-SOURCES.md)

## How each lesson is laid out
1. **The question**: what problem the lesson solves.
2. **Short answer**: the idea in a few lines, with a diagram.
3. **Code**: the important part, with numbered steps. The full file is `example.py` in the lesson folder.
4. **What happens when it runs**: a table of real values from the offline test.
5. **Changed since the video**: SDK changes that break the course's code (where needed).
6. **Key takeaways · Common mistakes · Quiz** (answers fold open).

## Run the examples

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

make test                 # every lesson, offline, with a scripted fake model (no keys, no cost)
```

Run a lesson against a real model:

```bash
python run.py 01                                   # Amazon Bedrock (default; needs AWS credentials + model access)
MODEL_PROVIDER=ollama python run.py 05             # free local model (install Ollama, then: ollama pull llama3.2)
MODEL_PROVIDER=anthropic MODEL_ID=<model id> python run.py 06   # needs ANTHROPIC_API_KEY
```

How the offline tests work: [`guide_kit/fake_model.py`](guide_kit/fake_model.py) is a `ScriptedModel` that plays back fixed model turns ("call this tool", then "answer this text") as the same stream events a real provider sends. The real Strands harness runs everything else: tools, hooks, steering, sessions, graphs, swarms and evals. That is how the trace tables in each lesson get real numbers.

## Repository layout

```
README.md  GLOSSARY.md  IMAGE-SOURCES.md
run.py                      run one lesson with a real model
guide_kit/                  ScriptedModel (offline fake model) + provider picker
module-1-agent-fundamentals/
  01-agent-harness/         lesson.md  example.py
  02-model-providers/       lesson.md  example.py   (the provider switch every lesson uses)
  03-mcp-tools/             lesson.md  example.py  notes_server.py
  04-callbacks-streaming/   lesson.md  example.py
module-2-agent-control/
  05-hooks-and-plugins/     lesson.md  example.py  skills/
  06-steering/              lesson.md  example.py  shop_tools.py
module-3-memory-and-context/
  07-context-engineering/   lesson.md  example.py
  08-session-persistence/   lesson.md  example.py
module-4-multi-agent/
  09-agents-as-tools/  10-graph-workflows/  11-swarms/
module-5-production/
  12-evaluation/  13-deploy-agentcore/
tests/                      one test file per module (26 tests)
```

## Credits and sources
- Course: [Building AI agent harnesses with Strands Agents: a free 14-video course](https://builder.aws.com/content/3GYPrAplMhl2IAl7jJW0yeKzXrR/building-ai-agent-harnesses-with-strands-agents-a-free-14-video-course) (AWS).
- Course labs: [aws-samples/sample-building-with-strands-course](https://github.com/aws-samples/sample-building-with-strands-course) (MIT-0). The examples here were written for this guide and follow the course's sample patterns (for example the delete-approval hook, the tool-call limiter and the refund steering handler). Thank you to the course authors.
- Official docs: [strandsagents.com](https://strandsagents.com).
- All diagrams are Mermaid diagrams written for this guide. No course video frames or slides are included. See [IMAGE-SOURCES.md](IMAGE-SOURCES.md).

---

Personal study notes for the free AWS 'Building with Strands' course. Not affiliated with or endorsed by AWS.
