import json
import logging
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from app.config.constants import LOGS_DIR

from app.config.settings import settings


request_id: ContextVar[str] = ContextVar("request_id", default="-")


class JSONFormatter(logging.Formatter):
    """Format log records as structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=timezone.utc,
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id.get(),
            "message": record.getMessage(),
            "filename": record.filename,
            "pathname": record.pathname,
            "module": record.module,
            "function": record.funcName,
            "line_number": record.lineno,
        }

        if record.exc_info:
            log_data["exception"] = self.formatException(
                record.exc_info
            )

        return json.dumps(log_data, ensure_ascii=False)


def create_console_handler(
    formatter: logging.Formatter,
    log_level: int,
) -> logging.Handler:
    """Create a handler that writes logs to the terminal."""

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)

    return console_handler


def create_local_file_handler(
    formatter: logging.Formatter,
    log_level: int,
) -> logging.Handler:
    """Create a rotating file handler for local development."""

    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    file_handler = RotatingFileHandler(
        filename=LOGS_DIR / "app.log",
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)

    return file_handler

def configure_logging() -> None:
    """Configure terminal and environment-specific logging."""

    log_level_name = getattr(
        settings,
        "log_level",
        "INFO",
    ).upper()

    log_level = getattr(
        logging,
        log_level_name,
        logging.INFO,
    )

    formatter = JSONFormatter()

    # Terminal logging is enabled in every environment.
    handlers: list[logging.Handler] = [
        create_console_handler(formatter, log_level)
    ]

    # Local file logging can be removed independently later.
    if settings.environment == "local":
        handlers.append(
            create_local_file_handler(formatter, log_level)
        )

    logging.basicConfig(
        level=log_level,
        handlers=handlers,
        force=True,
    )

    # Reduce noisy third-party logs.
    logging.getLogger("httpx").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger."""
    return logging.getLogger(name)


# Configure logging automatically when this module is imported.
configure_logging()