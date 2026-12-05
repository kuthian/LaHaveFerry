"""The admin page: signing in, the notice, and how the 511 check is going."""

from __future__ import annotations

import math
from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app import admin, official, push, visits
from app.ratelimit import Cooldown, visitor_key
from app.schemas import NoticeResponse, OfficialResponse, notice_response, official_response

router = APIRouter()

SESSION_COOKIE = "lahaveferry_admin"
# Slows down password guessing: one login attempt per visitor this often.
LOGIN_COOLDOWN_SECONDS = 3
login_cooldown = Cooldown(LOGIN_COOLDOWN_SECONDS)


class LoginRequest(BaseModel):
    password: str = Field(max_length=200)


class SessionResponse(BaseModel):
    signed_in: bool
    password_set: bool


class CheckResponse(BaseModel):
    """How reading 511 is going, so a broken check is noticed."""

    last_attempt_at: str | None
    last_success_at: str | None
    error: str | None
    source_url: str


class DayVisitors(BaseModel):
    date: str
    visitors: int


class VisitorsResponse(BaseModel):
    """Distinct visitors per day. Week and month totals are sums of the days."""

    today: int
    last_7_days: int
    last_30_days: int
    daily: list[DayVisitors]


class AdminResponse(BaseModel):
    notice: NoticeResponse | None
    official: OfficialResponse | None
    check: CheckResponse
    subscribers: int
    visitors: VisitorsResponse


class NoticeRequest(BaseModel):
    text: str = Field(max_length=admin.MAX_NOTICE)
    closed: bool = False
    until: datetime | None = None


def require_admin(request: Request) -> None:
    if not admin.session_is_valid(request.cookies.get(SESSION_COOKIE)):
        raise HTTPException(status_code=401, detail="Sign in to the admin page first.")


def _admin_view() -> AdminResponse:
    saved = official.load()
    return AdminResponse(
        notice=notice_response(admin.get_notice()),
        official=official_response(datetime.now(UTC)),
        check=CheckResponse(
            last_attempt_at=saved.get("last_attempt_at"),
            last_success_at=saved.get("last_success_at"),
            error=saved.get("error"),
            source_url=official.SOURCE_PAGE,
        ),
        subscribers=len(push.subscriptions()),
        visitors=VisitorsResponse(**visits.summary(datetime.now(UTC))),
    )


@router.get("/api/admin/session", response_model=SessionResponse)
def read_session(request: Request) -> SessionResponse:
    return SessionResponse(
        signed_in=admin.session_is_valid(request.cookies.get(SESSION_COOKIE)),
        password_set=admin.password_is_set(),
    )


@router.post("/api/admin/login", response_model=SessionResponse)
def login(body: LoginRequest, request: Request, response: Response) -> SessionResponse:
    if not admin.password_is_set():
        raise HTTPException(
            status_code=503,
            detail="No admin password is set. On the server, run: .venv/bin/python -m app.admin set-password",
        )
    wait = login_cooldown.wait_time(visitor_key(request.client.host if request.client else None))
    if wait:
        seconds = math.ceil(wait)
        raise HTTPException(
            status_code=429,
            detail=f"Too many attempts. Try again in {seconds} seconds.",
            headers={"Retry-After": str(seconds)},
        )
    if not admin.check_password(body.password):
        raise HTTPException(status_code=401, detail="That password is not right.")
    response.set_cookie(
        SESSION_COOKIE,
        admin.new_session(),
        max_age=admin.SESSION_SECONDS,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="strict",
        path="/api/admin",
    )
    return SessionResponse(signed_in=True, password_set=True)


@router.post("/api/admin/logout", response_model=SessionResponse)
def logout(response: Response) -> SessionResponse:
    response.delete_cookie(SESSION_COOKIE, path="/api/admin")
    return SessionResponse(signed_in=False, password_set=admin.password_is_set())


@router.get("/api/admin", response_model=AdminResponse, dependencies=[Depends(require_admin)])
def read_admin() -> AdminResponse:
    return _admin_view()


@router.put("/api/admin/notice", response_model=AdminResponse, dependencies=[Depends(require_admin)])
def update_notice(body: NoticeRequest, background: BackgroundTasks) -> AdminResponse:
    if body.until is not None and body.until.tzinfo is None:
        raise HTTPException(status_code=422, detail="The end time needs a time zone.")
    before = admin.get_notice()
    try:
        notice = admin.set_notice(body.text, body.closed, body.until)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    # A new or reworded out-of-service notice is news. Fixing a typo in an open
    # notice that is not a closure is not.
    if notice["closed"] and not (before and before["closed"] and before["text"] == notice["text"]):
        background.add_task(push.send_to_all, "LaHave Ferry: out of service", notice["text"])
    return _admin_view()


@router.delete("/api/admin/notice", response_model=AdminResponse, dependencies=[Depends(require_admin)])
def delete_notice() -> AdminResponse:
    admin.clear_notice()
    return _admin_view()
