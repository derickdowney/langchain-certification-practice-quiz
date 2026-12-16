from typing import Annotated

from fastapi import APIRouter, Header, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from features.get_question_bank.db import load_bank, load_version
from features.get_question_bank.handler import (
    BANK_FORMAT,
    GetQuestionBank,
    NotModified,
    bank_tag,
)
from shared.deps import AppDeps
from shared.result import Err
from shared.telemetry import set_attributes


class ChoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    correct: bool


class QuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    revision_id: int
    type: str
    section: str
    topic: list[str]
    prompt: str
    choices: list[ChoiceResponse]
    tags: list[str]


class QuestionBankResponse(BaseModel):
    """Raise BANK_FORMAT in handler.py whenever the shape of this response changes."""

    format: int
    version: str
    topics: list[list[str]]
    questions: list[QuestionResponse]


class ErrorResponse(BaseModel):
    detail: str


def parse_tags(if_none_match: str | None) -> set[str]:
    """Read the ETags in an If-None-Match header, without quotes or the W/ some proxies add."""
    entries = (if_none_match or "").split(",")
    return {entry.strip().removeprefix("W/").strip('"') for entry in entries}


def cache_headers(version: str) -> dict[str, str]:
    # no-cache: keep a copy, but check it each time.
    return {"ETag": f'"{bank_tag(version)}"', "Cache-Control": "no-cache"}


def make_router(deps: AppDeps) -> APIRouter:
    router = APIRouter()

    @router.get(
        "/question-bank",
        response_model=QuestionBankResponse,
        responses={
            status.HTTP_304_NOT_MODIFIED: {"description": "The caller's copy is current"},
            status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ErrorResponse},
        },
    )
    def get_question_bank(
        response: Response, if_none_match: Annotated[str | None, Header()] = None
    ) -> QuestionBankResponse | Response:
        with deps.session_factory() as session:
            result = GetQuestionBank(
                load_version=lambda: load_version(session),
                load_bank=lambda version: load_bank(session, version),
            )(parse_tags(if_none_match))
        if isinstance(result, Err):
            return JSONResponse(
                {"detail": "No question bank has been published yet"},
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        bank = result.value
        headers = cache_headers(bank.version)
        if isinstance(bank, NotModified):
            set_attributes({"bank.version": bank.version, "bank.not_modified": True})
            return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers=headers)
        set_attributes(
            {
                "bank.version": bank.version,
                "bank.not_modified": False,
                "bank.question_count": len(bank.questions),
            }
        )
        response.headers.update(headers)
        return QuestionBankResponse(
            format=BANK_FORMAT,
            version=bank.version,
            topics=[list(path) for path in bank.topics],
            questions=[QuestionResponse.model_validate(q) for q in bank.questions],
        )

    return router
