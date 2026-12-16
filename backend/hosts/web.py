"""The web host: creates the FastAPI app and registers each slice, one line each."""

from fastapi import FastAPI

from features.get_health import web as get_health_web
from features.get_question_bank import web as get_question_bank_web
from shared.deps import AppDeps


def create_app(deps: AppDeps) -> FastAPI:
    app = FastAPI(
        title="Unofficial LangChain Certification Practice Quiz", version=deps.app_version
    )
    app.include_router(get_health_web.make_router(deps), prefix="/api")
    app.include_router(get_question_bank_web.make_router(deps), prefix="/api")
    return app
