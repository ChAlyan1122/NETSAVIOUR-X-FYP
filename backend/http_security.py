"""Local browser policy and bounded API request bodies."""
from typing import Annotated

from fastapi import HTTPException
from pydantic import Field
from starlette.datastructures import Headers, MutableHeaders, URL
from starlette.responses import JSONResponse


MAX_API_BODY = 128 * 1024
MAX_RECORD_ID = 2**63 - 1
RecordId = Annotated[int, Field(gt=0, le=MAX_RECORD_ID)]
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
CONTENT_POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "font-src 'self' data:; img-src 'self' data:; connect-src 'self'; "
    "frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'"
)


class BrowserBoundary:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        api = scope["path"].startswith("/api/")
        headers = Headers(scope=scope)

        async def send_protected(message):
            if message["type"] == "http.response.start":
                output = MutableHeaders(scope=message)
                if api:
                    output["Cache-Control"] = "no-store"
                output["Content-Security-Policy"] = CONTENT_POLICY
                output["X-Content-Type-Options"] = "nosniff"
                output["Referrer-Policy"] = "same-origin"
                output["X-Frame-Options"] = "DENY"
            await send(message)

        if not api or scope["method"] in SAFE_METHODS:
            return await self.app(scope, receive, send_protected)

        origin = headers.get("origin")
        url = URL(scope=scope)
        if ((origin is not None and origin != f"{url.scheme}://{url.netloc}")
                or headers.get("sec-fetch-site") in {"cross-site", "same-site"}):
            return await JSONResponse({"detail": "Cross-origin request refused."}, status_code=403)(
                scope, receive, send_protected)

        too_large = "API request exceeds the 128 KiB limit."
        length = headers.get("content-length")
        if length is not None:
            if not length.isascii() or not length.isdigit():
                return await JSONResponse({"detail": "Invalid request length."}, status_code=400)(
                    scope, receive, send_protected)
            # Compare as decimal text so even an invalidly long header stays bounded.
            digits = length.lstrip("0") or "0"
            maximum = str(MAX_API_BODY)
            if (len(digits), digits) > (len(maximum), maximum):
                return await JSONResponse({"detail": too_large}, status_code=413)(scope, receive, send_protected)

        received = 0

        async def receive_bounded():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > MAX_API_BODY:
                    raise HTTPException(413, too_large)
            return message

        await self.app(scope, receive_bounded, send_protected)
