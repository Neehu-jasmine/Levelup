"""Headers that tell browsers what other websites and stray scripts may not do with LEVELUP."""

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from levelup.settings import get_settings

HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Security-Policy": "frame-ancestors 'self'; object-src 'none'; base-uri 'self'",
    "Permissions-Policy": "camera=(self), microphone=(self), geolocation=(self), payment=()",
}
ONE_YEAR = 60 * 60 * 24 * 365


class Protected:
    """Works on the raw messages, so spoken replies still stream."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.update(HEADERS)
                if get_settings().secure_cookies:
                    headers["Strict-Transport-Security"] = f"max-age={ONE_YEAR}"
            await send(message)

        await self.app(scope, receive, with_headers if scope["type"] == "http" else send)
