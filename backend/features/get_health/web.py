from typing import Literal

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from features.get_health.db import ping
from features.get_health.handler import GetHealth
from shared.deps import AppDeps
from shared.telemetry import set_attributes


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["ok", "unreachable"]


def make_router(deps: AppDeps) -> APIRouter:
    router = APIRouter()

    @router.get(
        "/health",
        responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": HealthResponse}},
    )
    def get_health(response: Response) -> HealthResponse:
        with deps.session_factory() as session:
            report = GetHealth(lambda: ping(session))()
        set_attributes({"health.database_ok": report.database_ok})
        if report.database_ok:
            return HealthResponse(status="ok", database="ok")
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(status="degraded", database="unreachable")

    return router
