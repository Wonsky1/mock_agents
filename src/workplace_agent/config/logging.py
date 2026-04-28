"""Structured logging configuration.

Uses ``structlog`` on top of the stdlib ``logging`` module. The stdlib layer
keeps compatibility with third-party loggers (openai, httpx, urllib3);
structlog gives nicely formatted key/value output (or JSON) at DEBUG/INFO
levels.
"""

from __future__ import annotations

import logging
import logging.config
import sys
from pathlib import Path
from typing import Any

import structlog

from workplace_agent.config.settings import LogFormat, Settings


def configure_logging(settings: Settings) -> None:
    """Configure the stdlib + structlog pipeline.

    Idempotent: calling it twice with the same settings is safe.
    """
    level = logging.getLevelName(settings.log_level.value)

    handlers: dict[str, dict[str, Any]] = {
        "default": {
            "class": "logging.StreamHandler",
            "stream": sys.stderr,
            "formatter": "structured",
        }
    }

    if settings.log_file is not None:
        log_path: Path = settings.log_file
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers["file"] = {
            "class": "logging.FileHandler",
            "filename": str(log_path),
            "formatter": "structured",
            "encoding": "utf-8",
        }

    shared_processors: list[structlog.typing.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
    ]

    renderer: structlog.typing.Processor
    if settings.log_format == LogFormat.JSON:
        shared_processors.append(structlog.processors.format_exc_info)
        renderer = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=sys.stderr.isatty())

    formatter = {
        "()": structlog.stdlib.ProcessorFormatter,
        "processor": renderer,
        "foreign_pre_chain": shared_processors,
    }

    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {"structured": formatter},
            "handlers": handlers,
            "loggers": {
                # Quiet down noisy libs unless DEBUG is explicitly requested.
                "httpx": {"level": "WARNING"},
                "httpcore": {"level": "WARNING"},
                "openai": {"level": "WARNING"},
                "urllib3": {"level": "WARNING"},
            },
            "root": {
                "level": level,
                "handlers": list(handlers.keys()),
            },
        }
    )

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound structured logger."""
    logger: structlog.stdlib.BoundLogger = structlog.get_logger(name)
    return logger
