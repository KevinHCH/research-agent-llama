"""Logging configuration for Research Agent."""

from pathlib import Path
from typing import Optional

import structlog
from rich.console import Console

from research_agent.config import settings


def setup_logging(
    level: Optional[str] = None,
    log_file: Optional[Path] = None,
    format_type: str = "console",
) -> None:
    """Set up structured logging.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file
        format_type: Log format type (console, json)
    """
    log_level = level or settings.logging.level
    log_format = settings.logging.format

    # Configure structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S"),
            structlog.processors.JSONRenderer()
            if format_type == "json"
            else ConsoleRenderer(console=Console()),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            _get_log_level_value(log_level)
        ),
        context_class=dict,
        logger_factory=structlog.WriteLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Set up file logging if specified
    if log_file:
        import logging

        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(_get_log_level_value(log_level))
        file_formatter = logging.Formatter(log_format)
        file_handler.setFormatter(file_formatter)

        # Get the root logger and add the file handler
        root_logger = logging.getLogger()
        root_logger.addHandler(file_handler)
        root_logger.setLevel(_get_log_level_value(log_level))


class ConsoleRenderer:
    """Rich console renderer for structlog."""

    def __init__(self, console: Optional[Console] = None):
        """Initialize the console renderer.

        Args:
            console: Rich console instance
        """
        self.console = console or Console()

    def __call__(self, logger, name, event_dict):
        """Render log entry to console.

        Args:
            logger: Logger instance
            name: Logger name
            event_dict: Log event dictionary

        Returns:
            Formatted log string
        """
        level = event_dict.get("level", "info").upper()
        timestamp = event_dict.get("timestamp", "")
        message = event_dict.get("event", "")

        # Color mapping for log levels
        colors = {
            "DEBUG": "dim blue",
            "INFO": "green",
            "WARNING": "yellow",
            "ERROR": "red",
            "CRITICAL": "bold red",
        }

        color = colors.get(level, "white")

        # Format the log message
        if timestamp:
            formatted = f"[{color}]{timestamp} {level}[/{color}] {message}"
        else:
            formatted = f"[{color}]{level}[/{color}] {message}"

        # Add additional fields if present
        extra_fields = {
            k: v
            for k, v in event_dict.items()
            if k not in ["level", "timestamp", "event"]
        }
        if extra_fields:
            formatted += f" {extra_fields}"

        self.console.print(formatted)
        return ""


def _get_log_level_value(level: str) -> int:
    """Convert log level string to numeric value.

    Args:
        level: Log level string

    Returns:
        Numeric log level value
    """
    import logging

    level_map = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "WARN": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
        "FATAL": logging.CRITICAL,
    }

    return level_map.get(level.upper(), logging.INFO)


def get_logger(name: str) -> structlog.BoundLoggerBase:
    """Get a structured logger instance.

    Args:
        name: Logger name

    Returns:
        Structured logger instance
    """
    return structlog.get_logger(name)
