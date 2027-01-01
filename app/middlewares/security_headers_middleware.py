from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
}

# The API returns data, never pages: a browser must not run or embed anything.
# Relax this if the app also serves a frontend.
CONTENT_SECURITY_POLICY = "default-src 'none'; frame-ancestors 'none'"
# The API reference loads its scripts from a CDN. Disabled in production
DOCS_PATHS = {"/docs", "/redoc"}


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.update(SECURITY_HEADERS)
                if scope["path"] not in DOCS_PATHS:
                    headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
                if scope["path"].startswith("/v1/"):
                    # Tokens and personal data must not stay in any cache
                    headers["Cache-Control"] = "no-store"
            await send(message)

        await self.app(scope, receive, send_wrapper)
