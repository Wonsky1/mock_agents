"""Interactive CLI built with Typer + Rich.

Supports three modes:

* ``workplace-agent`` (no args)         → interactive REPL
* ``workplace-agent ask "prompt"``      → one-shot question
* ``workplace-agent reset``             → wipe the local mock state

Running ``python agent.py`` at the repo root invokes the same Typer app.
"""

from __future__ import annotations

import asyncio
import os
import sys
from typing import Annotated
from uuid import uuid4

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from workplace_agent.config.logging import configure_logging, get_logger
from workplace_agent.config.settings import Settings, get_settings
from workplace_agent.core.agent import AgentOrchestrator, AgentResponse, AgentStep
from workplace_agent.errors import AgentError, ConfigurationError
from workplace_agent.llm.factory import build_openai_client
from workplace_agent.mocks.registry import build_default_mocks
from workplace_agent.storage.json_store import JsonStorage
from workplace_agent.tools.registry import build_default_tools

logger = get_logger(__name__)
app = typer.Typer(
    name="workplace-agent",
    add_completion=False,
    no_args_is_help=False,
    help="AI-powered workplace automation agent (Slack / Calendar / Jira / Figma / Email).",
)

console = Console()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _bootstrap() -> tuple[Settings, AgentOrchestrator]:
    """Build the agent. `.env` is read by pydantic-settings inside `Settings`."""
    settings = get_settings()

    # LangSmith picks up tracing config from os.environ on the first trace.
    # Mirror whatever Settings resolved so the .env is the single source of
    # truth for both the app and the tracer.
    for key, value in settings.langsmith_env().items():
        os.environ.setdefault(key, value)

    configure_logging(settings)
    logger.info(
        "cli.bootstrap",
        model=settings.openai_model,
        langsmith=settings.langsmith_tracing,
        mock_error_mode=settings.mock_error_mode.value,
    )

    mocks = build_default_mocks(settings)
    tools = build_default_tools(settings, mocks)
    client = build_openai_client(settings)
    orchestrator = AgentOrchestrator(settings=settings, client=client, tools=tools)
    return settings, orchestrator


def _render_response(response: AgentResponse, *, show_reasoning: bool) -> None:
    if show_reasoning and response.steps:
        console.print(_steps_table(response.steps))
    console.print(
        Panel.fit(
            response.reply.strip() or "[dim](no reply)[/dim]",
            title="Agent",
            border_style="cyan",
            padding=(1, 2),
        )
    )


def _steps_table(steps: list[AgentStep]) -> Table:
    table = Table(show_header=True, header_style="bold magenta", title="Trace")
    table.add_column("#", justify="right")
    table.add_column("Kind", style="cyan")
    table.add_column("Tool", style="green")
    table.add_column("Payload", overflow="fold")
    for idx, step in enumerate(steps, start=1):
        payload = step.content or (str(step.args) if step.args else "")
        if len(payload) > 400:
            payload = payload[:400] + "…"
        table.add_row(str(idx), step.type, step.name or "-", payload)
    return table


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


@app.callback(invoke_without_command=True)
def _main(ctx: typer.Context) -> None:
    """Fallback: with no subcommand, start the interactive REPL."""
    if ctx.invoked_subcommand is None:
        repl()


@app.command("ask")
def ask(
    prompt: Annotated[str, typer.Argument(help="The user prompt.")],
    show_trace: Annotated[
        bool, typer.Option("--trace/--no-trace", help="Show tool call trace.")
    ] = True,
) -> None:
    """Run a single prompt and print the answer."""
    try:
        _settings, agent = _bootstrap()
    except ConfigurationError as exc:
        console.print(f"[red]{exc.message}[/red]")
        raise typer.Exit(code=2) from None

    try:
        response = asyncio.run(agent.arun(prompt))
    except AgentError as exc:
        console.print(f"[red]Agent error:[/red] {exc.message}")
        raise typer.Exit(code=1) from None

    _render_response(response, show_reasoning=show_trace)


@app.command("repl")
def repl() -> None:
    """Interactive multi-turn chat."""
    try:
        settings, agent = _bootstrap()
    except ConfigurationError as exc:
        console.print(f"[red]{exc.message}[/red]")
        raise typer.Exit(code=2) from None

    thread_id = uuid4().hex
    console.print(
        Panel.fit(
            "[bold]Workplace Agent[/bold]\n"
            f"Model: [cyan]{settings.openai_model}[/cyan]   "
            f"User: [cyan]{settings.agent_current_user_name} "
            f"<{settings.agent_current_user}>[/cyan]\n"
            "Type your request, [yellow]/help[/yellow] for commands, "
            "[yellow]/quit[/yellow] to exit.",
            title="workplace-agent",
            border_style="cyan",
        )
    )

    while True:
        try:
            prompt = console.input("[bold green]you >[/bold green] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print()
            break

        if not prompt:
            continue
        if prompt in {"/quit", "/exit", ":q"}:
            break
        if prompt == "/help":
            _print_help()
            continue
        if prompt == "/reset":
            thread_id = uuid4().hex
            console.print("[yellow]Conversation thread reset.[/yellow]")
            continue

        try:
            response = asyncio.run(agent.arun(prompt, thread_id=thread_id))
        except AgentError as exc:
            console.print(f"[red]Agent error:[/red] {exc.message}")
            continue

        _render_response(response, show_reasoning=settings.cli_show_reasoning)


@app.command("reset-state")
def reset_state(
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation.")] = False,
) -> None:
    """Delete the local JSON-backed mock state under ``DATA_DIR``."""
    settings = get_settings()
    if not yes:
        confirm = typer.confirm(f"Delete all mock data in {settings.data_dir}?", default=False)
        if not confirm:
            raise typer.Abort from None
    storage = JsonStorage(root=settings.data_dir)
    storage.clear()
    console.print(f"[green]Cleared[/green] {settings.data_dir}")


def _print_help() -> None:
    help_text = (
        "[bold]Commands[/bold]\n"
        "  [yellow]/help[/yellow]   show this help\n"
        "  [yellow]/reset[/yellow]  start a new conversation thread\n"
        "  [yellow]/quit[/yellow]   exit the REPL\n"
    )
    console.print(Panel.fit(help_text, border_style="blue"))


def main() -> None:  # pragma: no cover - entrypoint
    try:
        app()
    except SystemExit:
        raise
    except Exception as exc:
        logger.exception("cli.unhandled_error", error=str(exc))
        console.print(f"[red]Fatal error:[/red] {exc}")
        sys.exit(1)


if __name__ == "__main__":  # pragma: no cover
    main()
