# Pure ASGI middleware, so responses are never buffered
import re
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.config.logger import logger, trace_id_context, user_id_context
from app.exceptions.http_exception_filter import internal_error_response

TRACE_ID_HEADER = "x-trace-id"
TRACE_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")


def get_trace_id(scope: Scope) -> str:
    """Reuse the caller's trace ID when it is well-formed, else create one."""
    trace_id = Headers(scope=scope).get(TRACE_ID_HEADER, "")
    return trace_id if TRACE_ID_PATTERN.fullmatch(trace_id) else str(uuid.uuid4())


class LoggerMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start_time = time.perf_counter()
        response_started = False
        trace_id = get_trace_id(scope)

        trace_id_token = trace_id_context.set(trace_id)
        user_id_token = user_id_context.set(None)

        def elapsed_ms() -> float:
            return round((time.perf_counter() - start_time) * 1000, 2)

        async def send_wrapper(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
                logger.info(f"Outgoing: {message['status']} | {elapsed_ms()}ms")
                MutableHeaders(scope=message)[TRACE_ID_HEADER] = trace_id
            await send(message)

        # !r escapes newlines, so a crafted path cannot forge log lines
        logger.info(f"Incoming: {scope['method']} {scope['path']!r}")
        try:
            await self.app(scope, receive, send_wrapper)
        except Exception as e:
            logger.exception(f"Request Failed: {e} | {elapsed_ms()}ms")
            if response_started:
                raise
            # Respond here: Starlette's own handler for unhandled errors runs
            # outside every middleware, so its response has no CORS or trace ID
            # headers and browsers hide it from the frontend.
            await internal_error_response()(scope, receive, send_wrapper)
        finally:
            user_id_context.reset(user_id_token)
            trace_id_context.reset(trace_id_token)
