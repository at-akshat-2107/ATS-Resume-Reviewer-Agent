"""
Structured logging — JSON in production, human-readable in development.

Every log record carries:
  - timestamp    ISO-8601
  - level        INFO / WARNING / ERROR …
  - logger       module name
  - message      log message
  - request_id   propagated from middleware via contextvars (when available)
  - env          ENVIRONMENT setting

Usage:
    from app.core.logging import get_logger
    logger = get_logger(__name__)
    logger.info("Processing resume", extra={"resume_id": 42})
"""
import json
import logging
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Optional

# Correlation ID stored per-async-task / per-thread
_request_id_var: ContextVar[Optional[str]] = ContextVar("request_id", default=None)


def set_request_id(request_id: str) -> None:
    _request_id_var.set(request_id)


def get_request_id() -> Optional[str]:
    return _request_id_var.get()


class _JSONFormatter(logging.Formatter):
    """Emit one JSON object per log record — machine-parseable."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts":         datetime.now(timezone.utc).isoformat(),
            "level":      record.levelname,
            "logger":     record.name,
            "message":    record.getMessage(),
            "request_id": get_request_id(),
        }
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        # Any extra fields the caller passed via `extra=`
        for key, val in record.__dict__.items():
            if key not in {
                "msg", "args", "created", "filename", "funcName", "levelname",
                "levelno", "lineno", "module", "msecs", "name", "pathname",
                "process", "processName", "relativeCreated", "stack_info",
                "thread", "threadName", "exc_info", "exc_text", "message",
            }:
                payload[key] = val
        return json.dumps(payload, default=str)


class _HumanFormatter(logging.Formatter):
    """Coloured human-readable formatter for development."""

    _COLOURS = {
        "DEBUG":    "\033[36m",   # cyan
        "INFO":     "\033[32m",   # green
        "WARNING":  "\033[33m",   # yellow
        "ERROR":    "\033[31m",   # red
        "CRITICAL": "\033[35m",   # magenta
    }
    _RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        colour = self._COLOURS.get(record.levelname, "")
        rid = get_request_id()
        rid_part = f" [{rid}]" if rid else ""
        ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
        msg = record.getMessage()
        if record.exc_info:
            msg += "\n" + self.formatException(record.exc_info)
        return f"{colour}{ts}{rid_part} {record.levelname:<8} {record.name} — {msg}{self._RESET}"


def configure_logging(environment: str = "development", level: str = "INFO") -> None:
    """
    Call once at app startup to configure root logger.
    Uses JSON formatter in production, human-readable in development.
    """
    root = logging.getLogger()
    if root.handlers:
        return  # Already configured (e.g. in tests)

    handler = logging.StreamHandler(sys.stdout)
    if environment.lower() == "production":
        handler.setFormatter(_JSONFormatter())
    else:
        handler.setFormatter(_HumanFormatter())

    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Suppress noisy third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Get a named logger — equivalent to logging.getLogger() but explicit."""
    return logging.getLogger(name)
