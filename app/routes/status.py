"""The public status the landing page shows."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel

from app import admin
from app.ferry import ON_CALL_PHONE, TERMINALS, is_on_call, next_departures
from app.schemas import NoticeResponse, OfficialResponse, notice_response, official_response

router = APIRouter()


class TerminalResponse(BaseModel):
    id: str
    name: str
    minutes: list[int]
    departures: list[str]
    latitude: float
    longitude: float


class StatusResponse(BaseModel):
    now: str
    on_call: bool
    on_call_phone: str
    terminals: list[TerminalResponse]
    notice: NoticeResponse | None
    official: OfficialResponse | None


@router.get("/api/status", response_model=StatusResponse)
def read_status() -> StatusResponse:
    now = datetime.now(UTC)
    return StatusResponse(
        now=now.isoformat(),
        on_call=is_on_call(now),
        on_call_phone=ON_CALL_PHONE,
        terminals=[
            TerminalResponse(
                id=key,
                name=terminal["name"],
                minutes=list(terminal["minutes"]),
                departures=[d.isoformat() for d in next_departures(now, terminal["minutes"])],
                latitude=terminal["location"][0],
                longitude=terminal["location"][1],
            )
            for key, terminal in TERMINALS.items()
        ],
        notice=notice_response(admin.get_notice(now)),
        official=official_response(now),
    )
