from __future__ import annotations

import logging
import sys
from typing import Literal

import structlog


LogFormat = Literal["text", "json"]


def configure_logging(log_format: LogFormat) -> None:
    shared_processors: list[object] = [
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
    ]

    if log_format == "json":
        renderer: object = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=False)

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.processors.format_exc_info,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
        cache_logger_on_first_use=True,
    )

    logging.basicConfig(level=logging.INFO, stream=sys.stderr)


def get_logger(name: str | None = None) -> structlog.BoundLogger:
    return structlog.get_logger(name)

