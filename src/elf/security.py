"""Block requests from other web sites.

The server runs code on this machine. A web site in another tab can send requests to
localhost, and browsers do not apply CORS to WebSockets. This ASGI middleware accepts
only requests with a local Host header, and refuses a browser Origin that is not local.
"""

from __future__ import annotations

from collections.abc import Iterable
from urllib.parse import urlsplit

from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Receive, Scope, Send


class LocalOnlyMiddleware:
    def __init__(self, app: ASGIApp, allowed_hosts: Iterable[str]) -> None:
        self.app = app
        self.allowed = set(allowed_hosts)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        headers = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope["headers"]}
        host = headers.get("host", "")
        origin = headers.get("origin")
        origin_host = urlsplit(origin).netloc if origin else None
        if host not in self.allowed or (origin_host is not None and origin_host not in self.allowed):
            if scope["type"] == "websocket":
                await send({"type": "websocket.close", "code": 1008})
                return
            await PlainTextResponse("forbidden: elf accepts local requests only", 403)(scope, receive, send)
            return
        await self.app(scope, receive, send)


def local_hosts(port: int, extra: Iterable[str] = ()) -> set[str]:
    return {f"localhost:{port}", f"127.0.0.1:{port}", *extra}
