# Workplace Agent

Small AI agent that drives five mocked workplace APIs (Slack, Google
Calendar, Jira, Figma, Gmail) through plain-English prompts. The ReAct
(Reason + Act) loop is hand-rolled on top of the official OpenAI SDK - no
LangChain, no LangGraph, no other high-level agent framework.

Example prompts:

- *"Send a message to #engineering: deploy of v2.4.1 done."*
- *"Create a Jira ticket for the login bug, assign it to me, notify
  #backend-team on Slack."*
- *"Show me all my calendar events this week and find a free 2-hour slot."*
- *"Send an update."* - the agent asks **what**, **where**, **when**
  instead of guessing.


## Contents

- [Stack](#stack)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [Docker](#docker)
- [Environment variables](#environment-variables)
- [Tools](#tools)
- [Mocks](#mocks)
- [Testing](#testing)
- [Developer workflow](#developer-workflow)
- [Project layout](#project-layout)


## Stack

- OpenAI Python SDK (`AsyncOpenAI`) as the only LLM dependency
- Custom ReAct loop: ~150 lines in `src/workplace_agent/core/agent.py`
- LangSmith tracing (optional, one env var) via `wrap_openai` + `@traceable`
- Five mocked vendor APIs with JSON persistence
- Error injection (rate_limit, timeout, not_found, flaky) behind one env var
- Retry with exponential backoff + jitter (tenacity) on transient tool errors
- Pydantic schemas at every tool boundary, serialised to JSON Schema for
  OpenAI's `tools` parameter
- `pytest` suite, ~95% coverage, deterministic via `FrozenClock` and a
  scripted fake OpenAI client
- `uv`-managed deps with a `requirements*.txt` pip fallback
- Docker + docker-compose for a zero-setup path


## Architecture

```
┌───────────────────────────────────────────────────────────────────────┐
│                     CLI (Typer + Rich)  -  agent.py                   │
└─────────────┬─────────────────────────────────────────────────────────┘
              │
              ▼
┌───────────────────────────────────────────────────────────────────────┐
│         Core agent (core/agent.py)  -  AgentOrchestrator              │
│                 hand-rolled ReAct loop on AsyncOpenAI                 │
│                   uses: prompts, tools registry, LLM                  │
└────────┬─────────────────────┬────────────────────────────────────────┘
         │                     │
         ▼                     ▼
┌──────────────────┐   ┌────────────────────┐   ┌────────────────────┐
│ Prompts          │   │ Tools              │   │ LLM                │
│ (prompts/)       │   │ (tools/)           │   │ (llm/)             │
│ system prompt    │──▶│ Tool dataclass     │──▶│ OpenAIClientFactory│
└──────────────────┘   │ + retry + JSON     │   │ -> AsyncOpenAI     │
                       │ schema export      │   └────────────────────┘
                       └─────────┬──────────┘
                                 │ depends on protocols, not classes
                                 ▼
                ┌───────────────────────────────────────┐
                │  Mocks (mocks/) -  SlackMock,         │
                │  CalendarMock, JiraMock, FigmaMock,   │
                │  EmailMock  +  ErrorInjector          │
                └─────────────┬─────────────────────────┘
                              │
                              ▼
                ┌───────────────────────────────────────┐
                │  Storage (storage/) -  JsonStorage /  │
                │            InMemoryStorage            │
                └───────────────────────────────────────┘

   schemas/  =  public API DTOs (wire format)
   models/   =  internal domain entities
```

Why this matters and the deliberate trade-offs are in
[`DECISIONS.md`](./DECISIONS.md).


## Quick start

### Prereqs

- Python 3.13
- [`uv`](https://github.com/astral-sh/uv) (preferred) or `pip`

### uv (preferred)

```bash
git clone <this-repo>
cd mock_agents

uv sync                          # creates .venv, installs runtime + dev deps

cp .env.example .env
$EDITOR .env                     # fill in OPENAI_API_KEY at minimum
```

### pip fallback

`requirements*.txt` are regenerated from `uv.lock`, so the versions match.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt   # runtime + dev tooling
pip install --no-deps -e .            # install the package
cp .env.example .env && $EDITOR .env
```

Runtime-only (no tests/linters):

```bash
pip install -r requirements.txt
pip install --no-deps .
```

Regenerating the fallback files after editing deps:

```bash
uv lock
uv export --no-dev  --no-hashes --no-emit-project -o requirements.txt
uv export            --no-hashes --no-emit-project -o requirements-dev.txt
```

### Run

```bash
python agent.py                               # REPL
python agent.py ask "Send 'deploy done' to #engineering"
python agent.py reset-state                   # wipe ./data between demos
```

Sample:

```text
╭─ workplace-agent ─────────────────────────────────────────╮
│ Workplace Agent                                           │
│ Model: gpt-4o-mini   User: Alice <alice@example.com>      │
│ Type your request, /help for commands, /quit to exit.     │
╰───────────────────────────────────────────────────────────╯
you >  Create a Jira ticket for the login bug, assign it to me,
       then notify #backend-team on Slack.
```

### Tests

```bash
pytest                        # full suite, coverage gate at 80%
pytest tests/integration      # the four demo scenarios end-to-end
uv run pytest                 # same, without activating the venv
```


## Docker

```bash
docker build -t workplace-agent:latest .
docker run --rm -it --env-file .env -v "$(pwd)/data:/app/data" workplace-agent:latest
```

Or via compose:

```bash
docker compose up agent            # interactive REPL
docker compose run --rm tests      # full test suite
```

Compose mounts `./data` so JSON state persists across runs.


## Environment variables

All read from `.env` (copy from `.env.example`). Relevant ones:

| Variable                 | Default              | Notes                                            |
|--------------------------|----------------------|--------------------------------------------------|
| `OPENAI_API_KEY`         | (unset)              | Required to run against a live model.            |
| `OPENAI_MODEL`           | `gpt-4o-mini`        | Any chat-completions model id.                   |
| `OPENAI_TEMPERATURE`     | `0.0`                | 0.0 = deterministic.                             |
| `OPENAI_TIMEOUT`         | `30`                 | Request timeout in seconds.                      |
| `OPENAI_MAX_RETRIES`     | `2`                  | SDK-internal retries on network-layer errors.    |
| `LANGSMITH_TRACING`      | `false`              | `true` enables LangSmith traces (no-op when off).|
| `LANGSMITH_API_KEY`      | (unset)              | Required when tracing is on.                     |
| `LANGSMITH_PROJECT`      | `workplace-agent`    | LangSmith project name.                          |
| `LANGSMITH_ENDPOINT`     | (unset)              | Override for self-hosted / EU LangSmith.         |
| `AGENT_CURRENT_USER`     | `alice@example.com`  | "me" / "my" resolve to this.                     |
| `AGENT_RECURSION_LIMIT`  | `25`                 | Hard cap on ReAct iterations.                    |
| `DATA_DIR`               | `./data`             | JSON state for mocks.                            |
| `MOCK_ERROR_MODE`        | `none`               | `rate_limit` / `timeout` / `not_found` / `flaky` |
| `MOCK_ERROR_RATE`        | `0.0`                | Probability for `flaky` mode.                    |
| `LOG_LEVEL`              | `INFO`               | `DEBUG` / `INFO` / `WARNING` / `ERROR`.          |
| `LOG_FORMAT`             | `console`            | `console` (pretty) or `json` (structured).       |
| `LOG_FILE`               | (unset)              | Optional file sink in addition to stderr.        |


## Tools

| Provider  | Tool                      | Action                                             |
|-----------|---------------------------|----------------------------------------------------|
| Slack     | `slack_send_message`      | Post a message to a channel                        |
|           | `slack_list_channels`     | List available channels                            |
|           | `slack_search_messages`   | Full-text search over posted messages              |
| Calendar  | `calendar_create_event`   | Create a calendar event                            |
|           | `calendar_list_events`    | List events in a time range                        |
|           | `calendar_find_free_slot` | Find a free slot of a given duration               |
| Jira      | `jira_create_issue`       | Create an issue (`ENG`, `DES`, `OPS`, `QA`, `BACK`)|
|           | `jira_get_issue`          | Fetch by key                                       |
|           | `jira_transition_issue`   | Change status and/or assignee                      |
| Figma     | `figma_get_file_info`     | Fetch file metadata                                |
|           | `figma_add_comment`       | Post a comment on a file                           |
|           | `figma_list_comments`     | List open (or all) comments on a file              |
| Email     | `email_send`              | Send an email as the current user                  |
|           | `email_search`            | Full-text search sent emails                       |

Every tool validates inputs with Pydantic (the JSON Schema is what the
model sees), retries on rate_limit / timeout with exponential backoff +
jitter, and serialises remaining errors to a JSON string the model can
reason about.


## Mocks

They're not dumb stubs:

- **Stateful.** Messages, events, issues, comments and emails persist in
  `DATA_DIR/*.json`. A message sent now is findable by
  `slack_search_messages` next turn.
- **Schema-correct.** Responses mirror what the real vendor would return
  (simplified but internally coherent). Inputs are Pydantic-validated.
- **Error injection.** Set `MOCK_ERROR_MODE` to simulate failures:

  ```bash
  MOCK_ERROR_MODE=rate_limit  python agent.py ask "..."
  MOCK_ERROR_MODE=timeout     python agent.py ask "..."
  MOCK_ERROR_MODE=not_found   python agent.py ask "..."
  MOCK_ERROR_MODE=flaky MOCK_ERROR_RATE=0.3 python agent.py ask "..."
  ```

- **Deterministic.** Clock and ID factory are injected, so tests are
  reproducible.


## Testing

- `pytest` runs 100+ unit + integration tests and fails under 80% coverage.
- Tests **never call the real OpenAI API**. They use
  `tests.fakes.FakeAsyncOpenAI`, which exposes the same
  `client.chat.completions.create(...)` surface and returns scripted
  `ChatCompletionMessage` objects through the real ReAct loop.
- `tests/integration/test_scenario_{a,b,c,d}*.py` cover the four scenarios
  from the brief; `test_agent_error_recovery.py` covers error recovery.

```bash
pytest                       # everything
pytest tests/unit            # unit only
pytest tests/integration     # scenarios A-D only
pytest --cov-report=html     # HTML coverage in ./htmlcov
```


## Observability (LangSmith)

Tracing is plumbed end-to-end but off by default. Set two env vars to turn
it on:

```bash
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=ls-xxxxxxxx
# optional:
LANGSMITH_PROJECT=workplace-agent
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
```

Under the hood:

- `llm/factory.py` wraps the `AsyncOpenAI` with
  `langsmith.wrappers.wrap_openai(...)`, so every `chat.completions.create`
  call is auto-traced with inputs, outputs, and token usage.
- `AgentOrchestrator.arun` is decorated with `@langsmith.traceable` so the
  whole ReAct loop shows as a single parent trace, with each LLM call as a
  child span. Tool executions are visible through the structured logs.
- Nothing is traced when `LANGSMITH_TRACING` is unset: `wrap_openai` is
  skipped in the factory and `@traceable` is a pass-through. No extra
  round-trips, no startup cost.

Example run (with tracing on):

```
workplace-agent.arun                                 1.8s
 └─ ChatOpenAI                                       450ms   (tool_calls: slack_send_message)
 └─ ChatOpenAI                                       420ms   (final answer)
```


## Developer workflow

### Pre-commit

```bash
uv run pre-commit install             # enable the git hook
uv run pre-commit run --all-files     # run against the whole repo
```

Runs `ruff check --fix`, `ruff format`, `mypy` (via `uv run` so it uses
the locked env), and the usual whitespace/YAML/merge hooks. `pre-commit`
itself is in the `dev` group, so `uv sync` is all you need.

### CI

`.github/workflows/tests.yaml` runs on push / PR to `main`:

1. `astral-sh/setup-uv@v7` with lockfile caching,
2. `uv python install 3.13`,
3. `uv sync --frozen`,
4. `uv run pytest` - coverage settings live in `pyproject.toml`, so the
   local and CI gates are identical.

Tests-only on purpose. Lint and type-check run in pre-commit; paying for
them again in CI would just slow it down.

### Renovate

`renovate.json` is checked in. **The Renovate bot is not installed** on
this repo - the file is a drop-in baseline. If someone wants to activate
it, install the [Renovate GitHub App](https://github.com/apps/renovate)
and the existing config takes over: weekly grouped PRs for Python
patch/minor updates, GitHub Actions, Dockerfile base images, and
`uv.lock` maintenance.


## Project layout

```
mock_agents/
├── agent.py                       # python agent.py entry point
├── pyproject.toml                 # PEP 621 + PEP 735 groups + [tool.uv]
├── uv.lock                        # canonical pinned versions
├── requirements.txt               # pip fallback, runtime only (exported)
├── requirements-dev.txt           # pip fallback, runtime + dev (exported)
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .pre-commit-config.yaml
├── .github/workflows/tests.yaml
├── renovate.json
├── README.md
├── DECISIONS.md
├── data/                          # persisted mock state
├── src/workplace_agent/
│   ├── cli/                       # Typer + Rich CLI
│   ├── config/                    # Settings + logging bootstrap
│   ├── core/                      # AgentOrchestrator + ReAct loop
│   ├── errors/                    # Typed exception hierarchy
│   ├── llm/                       # OpenAIClientFactory -> AsyncOpenAI
│   ├── mocks/                     # Mock API backends + error injector
│   ├── models/                    # Internal domain entities
│   ├── prompts/                   # System prompt templates
│   ├── schemas/                   # API DTOs (Pydantic)
│   ├── storage/                   # JSON / in-memory repository
│   ├── tools/                     # Tool dataclass + retry + registry
│   └── utils/                     # Clocks, ISO date helpers
└── tests/
    ├── unit/                      # per-module tests
    ├── integration/               # full ReAct flow with fake client
    ├── fakes.py                   # FakeAsyncOpenAI
    └── conftest.py
```

Full design rationale: [`DECISIONS.md`](./DECISIONS.md).
