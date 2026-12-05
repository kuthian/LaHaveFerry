"""The public status the landing page shows."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app import admin, visits
from app.ferry import ON_CALL_PHONE, TERMINALS, is_on_call, next_departures
from app.ratelimit import visitor_key
from app.schemas import NoticeResponse, OfficialResponse, notice_response, official_response

router = APIRouter()
log = logging.getLogger(__name__)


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


def _count_visit(request: Request, now: datetime) -> None:
    host = request.client.host if request.client else None
    # The server's own health checks after a deploy come from here.
    if host in (None, "127.0.0.1", "::1"):
        return
    try:
        visits.record(visitor_key(host), request.headers.get("user-agent", ""), now)
    except Exception:
        # Counting must never stop the page from getting the status.
        log.exception("Could not count a visit")


@router.get("/api/status", response_model=StatusResponse)
def read_status(request: Request) -> StatusResponse:
    now = datetime.now(UTC)
    _count_visit(request, now)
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
