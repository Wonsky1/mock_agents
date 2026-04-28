# Architecture & Design Decisions

Notes on the non-obvious choices. Opinions are my own; where I saw a real
trade-off, I wrote it down here instead of hiding it in a code comment.


## Layering

```
cli  →  core  →  (tools ↔ llm ↔ prompts)  →  mocks  →  storage  →  utils/schemas/models
```

Concentric: inner layers don't know about outer ones. Imports go one way.
`core` can call `tools`, but `tools` doesn't import from `core`.

I kept four protocols at the boundaries - `Storage`, `Clock`, `IdFactory`,
`OpenAIClientFactory` - so the whole thing stays mockable. That's most of
what tests swap out.

### schemas/ vs models/

I separated these on purpose because collapsing them is the classic trap:

- `schemas/` are Pydantic DTOs at the API/tool boundary. They mirror what
  a real vendor would return, and they double as the JSON Schema that the
  model sees for each tool.
- `models/` are internal dataclasses used for persistence and domain logic.

If Slack tomorrow adds a field, `schemas/slack.py` changes but
`models/slack.py` stays the same. Works the other way round too.

### prompts/

The brief explicitly asked not to put prompts inside services, so they live
in `prompts/system.py`. Nice side effect: they're testable in isolation
(see `tests/unit/test_prompts.py`) and diffable when I tweak them.


## LLM integration: raw OpenAI SDK, hand-rolled ReAct

The brief forbids high-level agent frameworks (LangChain, LangGraph,
CrewAI, AutoGen, etc.). Fine. The whole agent loop is ~150 lines of
Python in `core/agent.py` on top of `openai.AsyncOpenAI`. Nothing in the
codebase imports LangChain.

### The loop

```python
async def arun(self, prompt, *, thread_id=None):
    history = self._threads.setdefault(thread_id, [system_message()])
    history.append({"role": "user", "content": prompt})

    for _ in range(self._settings.agent_recursion_limit):
        msg = await self._ask_llm(history)
        history.append(_assistant_to_param(msg))

        if not msg.tool_calls:                     # final answer
            return AgentResponse(reply=msg.content, ...)

        for call in msg.tool_calls:                # dispatch tools
            result = await self._dispatch_tool(call.function.name, ...)
            history.append({"role": "tool", "tool_call_id": call.id, "content": result})

    raise LLMError("recursion limit hit")
```

Tool calls come back as OpenAI's `ChatCompletionMessageToolCall`. For
each, I `json.loads` the arguments, look up the matching `Tool` in the
registry, and `await tool.ainvoke(args)`. The result (always a string,
always JSON-shaped) goes back as a `role: tool` message keyed by
`tool_call_id`.

### Why a hand-rolled loop is easy

Three reasons the explicit loop beats a framework for this scope:

1. **Nothing hidden.** I can reason about exactly what goes in each
   message, what happens when args are malformed, and how errors are
   serialised back to the model. No mystery middleware.
2. **Debuggable.** The whole loop is readable in one sitting. When it
   misbehaves, `printf` beats opening a 15-layer stack trace from a
   framework's runnable.
3. **Portable.** Swapping to Anthropic or a local vLLM endpoint is a
   `llm/factory.py` change plus a handful of message-shape tweaks. No
   framework lock-in.

### Why a client factory?

Integration tests need to swap the OpenAI client for a scripted fake.
`OpenAIClientFactory` + `FakeAsyncOpenAI` (in `tests/fakes.py`) keep the
orchestrator ignorant of the provider. Also means "switch to a different
OpenAI-compatible endpoint" (Azure OpenAI, a local proxy) is a one-file
change.

### The Tool abstraction

`tools/base.py` defines a small dataclass:

```python
@dataclass(slots=True)
class Tool:
    name: str
    description: str
    coroutine: Callable[..., Awaitable[str]]
    args_schema: type[BaseModel] = _NoArgs

    def to_openai_tool(self) -> dict[str, Any]: ...
    async def ainvoke(self, raw_args: dict[str, Any]) -> str: ...
```

The Pydantic `args_schema` does double duty:

- `to_openai_tool()` calls `model_json_schema()` to produce the schema the
  model sees on every call. No hand-written JSON.
- `ainvoke()` validates incoming args before dispatching. If the model
  hallucinates a bad field, Pydantic rejects it and the error gets
  serialised back as a tool result rather than crashing the loop.


## Mocks

Three small patterns, nothing exotic.

### Repository (Storage)

Two concrete `Storage` implementations: `InMemoryStorage` for tests,
`JsonStorage` for the CLI (atomic writes via `tmp + os.replace`). The mocks
don't know or care which one they're wired to.

The CLI persists state between runs because demos are more convincing when
"send a message" + "search for it" actually find the thing in the next
turn.

### Strategy (error injection)

`ErrorInjector.maybe_fail()` is called at every mock entrypoint. The mode
(`rate_limit`, `timeout`, `not_found`, `flaky`) decides what it raises.
One env var controls all of them. This is how the "error recovery"
scenario is reproducible instead of depending on flaky network weather.

### Registry

`MockRegistry` and `ToolRegistry` are just composite containers. Saves
`AgentOrchestrator.__init__` from turning into a 14-argument monster.


## Tools

Every tool does three things in order:

1. Pydantic `args_schema` - the JSON Schema OpenAI sees, and the validator
   for whatever the model returns.
2. `with_retry(...)` via tenacity - exponential backoff with jitter on
   `RateLimitError` / `TimeoutError` from our mock layer, max 3 attempts.
3. On an error that gets past retry, serialise to
   `{"error": {"type": ..., "message": ...}}`. The model sees a string it
   can reason about instead of the loop crashing.

That combination is what makes scenario E ("hit a rate limit, recover,
reply to the user") deterministic.


## Observability

Two layers, both opt-in via env vars.

**Structured logs** via `structlog`, console or JSON via `LOG_FORMAT`.
Every agent run logs a boot event, one event per tool dispatch, and a
final completion event with the iteration count - enough to reconstruct
what happened without re-running.

**LangSmith tracing.** The `langsmith` SDK ships a standalone tracer that
works on the plain OpenAI client - it does **not** require LangChain:

- `llm/factory.py` calls `langsmith.wrappers.wrap_openai(client)` when
  `LANGSMITH_TRACING=true`. The wrapper keeps the `AsyncOpenAI` interface
  intact and auto-traces every `chat.completions.create` call with
  inputs, outputs, token counts, and latency.
- `AgentOrchestrator.arun` is decorated with `@langsmith.traceable(
  run_type="chain")` so the whole ReAct loop is a single parent span in
  LangSmith, with the wrapped OpenAI calls as nested children.

Everything is a no-op when `LANGSMITH_TRACING` is unset. The wrapper is
skipped in the factory, `@traceable` is a pass-through. No import cost,
no runtime cost beyond the dependency itself.

Why keep it when I'm explicitly not using LangChain: the brief forbids
*high-level agent frameworks* (LangChain, LangGraph, CrewAI, AutoGen).
LangSmith is an observability SDK, not an agent framework - it's in the
same category as `httpx` or `rich` in the brief's list of allowed helper
libraries. Paying one small dep for first-class tracing seemed worth it.


## CLI

Typer + Rich. Three commands:

- `ask <prompt>` - one-shot.
- `repl` (default) - multi-turn with conversation history per session.
- `reset-state` - `rm data/*.json` with a confirmation prompt.

Typer commands stay sync and bridge to the async agent with
`asyncio.run(agent.arun(...))`. This is the idiomatic pattern for Typer;
using async Click wrappers would be uglier for no real gain.

Conversation history is kept in-process on `AgentOrchestrator._threads`
keyed by `thread_id`. Restarting the process starts fresh; persisted mock
state survives.


## Async everywhere

The runtime call chain is async end-to-end:

- Mocks expose `async def send_message(...)` etc., with an `await`-able
  `ErrorInjector.maybe_fail()` that also awaits `asyncio.sleep(latency_ms)`
  when latency simulation is configured.
- Tools wrap `async def _impl` coroutines. `Tool.ainvoke(args)` validates
  and `await`s them.
- `AgentOrchestrator.arun()` uses `await client.chat.completions.create(...)`
  from the async OpenAI client. The Typer CLI bridges with
  `asyncio.run(agent.arun(...))` per command.
- Tenacity retries the async callables directly.

For this prototype with in-memory mocks there is no measurable performance
benefit from async. It exists so that swapping a mock for a real HTTP
client (httpx, aioboto3, etc.) is a drop-in change instead of a rewrite.
Tests are pytest-asyncio in `asyncio_mode = "auto"` so `async def test_*`
is the default.


## Testing

The rules I set for myself:

- `--cov-fail-under=80` in `pyproject.toml`. Current coverage is ~95%.
- Unit tests use `InMemoryStorage` + `FrozenClock`. No I/O.
- Integration tests run the *real* ReAct loop but with a
  `FakeAsyncOpenAI` that replays scripted `ChatCompletionMessage`s. Zero
  network, but the loop, the tools, the retries, and the mocks are all
  real code paths.
- The four scenarios from the brief (A: simple Slack, B: multi-tool chain,
  C: search + summarise, D: clarifying questions) each have their own
  integration test. There's one more for error recovery.


## Containerisation

The Dockerfile is deliberately boring:

- Single stage, `python:3.13-slim`, no multi-stage build, no non-root
  user, no tini, no `PYTHONPATH` tricks. This isn't a production image.
- `pip install -r requirements-dev.txt` + `pip install --no-deps .` so
  the image matches the lockfile exactly.

`docker-compose.yml` has an `agent` service and a `tests` service sharing
the same image. `docker compose up agent` is the zero-setup path for
anyone reviewing this without a Python toolchain.

I had a more elaborate Dockerfile first (multi-stage, non-root, tini,
volume declarations) and threw it out. YAGNI - none of that helped for
a demo.


## Dependency management: uv-first, pip-fallback

Primary tool is [uv](https://github.com/astral-sh/uv):

- PEP 735 `[dependency-groups]` for dev deps.
- `uv.lock` is committed - single source of truth.
- `[tool.uv]` pins `default-groups = ["dev"]`.

Fallback is plain pip with `requirements.txt` / `requirements-dev.txt`,
both regenerated from `uv.lock` via `uv export`. Versions are identical
to the uv path. The Dockerfile uses the pip path on every build so the
fallback can't silently rot.


## Developer tooling: pre-commit, CI, Renovate

- **Pre-commit**: ruff (check + format), mypy, plus whitespace/YAML/merge
  hooks. `pre-commit` itself is in the `dev` group, so `uv sync` gets it.
  Mypy runs via `uv run mypy` so it sees the locked environment.
- **CI** (`.github/workflows/tests.yaml`): one tests-only workflow on push
  and PR to `main`. `astral-sh/setup-uv` with lockfile caching, then
  `uv sync --frozen`, then `uv run pytest`. Lint/type checks run in
  pre-commit locally - not worth paying for them in CI too.
- **Renovate**: `renovate.json` is checked in but **the bot is not
  installed**. Config is a drop-in baseline for whoever activates it.


## What I deliberately skipped

- **No database.** JSON files are enough for the prototype and they diff
  nicely in git.
- **No multi-user isolation.** `AGENT_CURRENT_USER` is a single env var.
  Tools accept a `sender` / `user` arg so plugging in per-request identity
  later would be localised, but the CLI is single-tenant by design.
- **No vector memory / RAG.** The only memory is the in-process
  conversation history keyed by `thread_id`. Brief didn't ask for more.
- **No structured output for the final answer.** Tool args/results are
  Pydantic; the final reply is plain text, because that's what the CLI
  renders and what the four scenarios require.
- **No streaming.** The loop could consume a streaming completion instead
  of awaiting the full response, but it would complicate the trace
  rendering without changing any scenario outcome.


## Extending it

To add a real Slack (or similar):

1. New schema(s) in `schemas/slack_real.py` (or reuse the existing ones).
2. A new backend that talks HTTP instead of hitting `Storage`.
3. Register it in `tools/registry.py` behind a feature flag.

No other module changes. Same pattern for swapping the LLM provider:
implement an alternative `OpenAIClientFactory` (or a different factory
returning something with the same `.chat.completions.create` shape) and
wire it in the CLI bootstrap.
