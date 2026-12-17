"""The web host: creates the FastAPI app and registers each slice, one line each."""

from pathlib import Path

from fastapi import FastAPI
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from features.get_health import web as get_health_web
from features.get_question_bank import web as get_question_bank_web
from shared.deps import AppDeps


class FrontendCacheControl:
    """Adds `Cache-Control` to the frontend's files, because `app.frontend` sends none.

    Browsers would otherwise guess how long to keep index.html. After a deploy, an old copy
    could ask for JavaScript files that no longer exist.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # API responses set their own header, or none.
        if scope["type"] != "http" or scope["path"].startswith("/api/"):
            await self.app(scope, receive, send)
            return

        async def send_with_header(message: Message) -> None:
            if message["type"] == "http.response.start":
                # Vite puts a hash of the content in the names under /assets/, so a file
                # never changes. A 404 must not be kept: the file may exist after a deploy.
                unchanging = scope["path"].startswith("/assets/") and message["status"] in (
                    200,
                    304,
                )
                MutableHeaders(scope=message)["Cache-Control"] = (
                    "public, max-age=31536000, immutable" if unchanging else "no-cache"
                )
            await send(message)

        await self.app(scope, receive, send_with_header)


def create_app(deps: AppDeps, frontend_dir: Path | None = None) -> FastAPI:
    """`frontend_dir` is the built frontend. Without it, the app serves only the API."""
    app = FastAPI(
        title="Unofficial LangChain Certification Practice Quiz", version=deps.app_version
    )
    app.include_router(get_health_web.make_router(deps), prefix="/api")
    app.include_router(get_question_bank_web.make_router(deps), prefix="/api")
    if frontend_dir is not None:
        app.frontend("/", directory=frontend_dir, fallback="index.html")
        app.add_middleware(FrontendCacheControl)
    return app
