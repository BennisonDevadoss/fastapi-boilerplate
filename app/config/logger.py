import sys
from contextvars import ContextVar

from loguru import logger as logging

from .settings import SETTINGS

# ============================================================================
# CONTEXT MANAGEMENT
# ============================================================================

trace_id_context: ContextVar[str | None] = ContextVar("trace_id", default=None)
user_id_context: ContextVar[int | None] = ContextVar("user_id", default=None)


def patch_record(record) -> None:
    """Inject context vars into every log record."""
    record["extra"].setdefault("trace_id", trace_id_context.get())
    record["extra"].setdefault("user_id", user_id_context.get())


def formatter(record) -> str:
    """Dynamic formatter that hides context fields when they are None.

    Values are referenced as ``{extra[...]}`` and never interpolated here: the
    returned string is itself a format string.
    """
    meta = ""
    if record["extra"].get("trace_id"):
        meta += "<magenta>{extra[trace_id]}</magenta> "
    if record["extra"].get("user_id") is not None:
        meta += "<yellow>user:{extra[user_id]}</yellow> "

    # Add separator only if we have metadata
    meta_part = f"{meta}| " if meta else ""

    return (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <7}</level> | "
        f"{meta_part}"
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>\n{exception}"
    )


def configure_logging():
    # Clear default handlers
    logging.remove()

    # Add handler with our dynamic formatter
    logging.add(
        sink=sys.stdout,
        level=SETTINGS.LOG_LEVEL,
        format=formatter,
        # Prints local variables in tracebacks, which may contain secrets
        diagnose=SETTINGS.DEBUG,
    )

    return logging.patch(patch_record)


logger = configure_logging()
