"""Response shapes shared by more than one route."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app import official


class NoticeResponse(BaseModel):
    text: str
    closed: bool
    until: str | None
    posted_at: str


class OfficialResponse(BaseModel):
    # As 511 Nova Scotia words it, for example "In Service".
    status: str
    running: bool
    # When 511 last changed the entry, if it could be read.
    source_updated_at: str | None
    # Any extra rows 511 shows, such as a reason for a suspension.
    details: dict[str, str]
    # When this app last read it successfully.
    checked_at: str
    # True when the app has not been able to confirm it for a while.
    stale: bool
    source_url: str


def official_response(now: datetime) -> OfficialResponse | None:
    """The last status read from 511, or None if it has never been read."""
    found = official.current(now)
    return OfficialResponse(**found, source_url=official.SOURCE_PAGE) if found else None


def notice_response(notice: dict | None) -> NoticeResponse | None:
    return NoticeResponse(**notice) if notice else None
