"""Turning push alerts on and off."""

from __future__ import annotations

import math

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from pydantic import BaseModel, Field

from app import push
from app.ratelimit import Cooldown, visitor_key

router = APIRouter()

# Turning alerts on: once per visitor this often, so nobody can flood the list.
SUBSCRIBE_COOLDOWN_SECONDS = 5
subscribe_cooldown = Cooldown(SUBSCRIBE_COOLDOWN_SECONDS)


class PushKeys(BaseModel):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=200)


class PushSubscription(BaseModel):
    """What the browser's PushSubscription.toJSON() gives."""

    endpoint: str = Field(max_length=1000)
    keys: PushKeys


class Unsubscribe(BaseModel):
    endpoint: str = Field(max_length=1000)


class PushKeyResponse(BaseModel):
    public_key: str


@router.get("/api/push/key", response_model=PushKeyResponse)
def read_push_key() -> PushKeyResponse:
    return PushKeyResponse(public_key=push.public_key())


@router.post("/api/push/subscribe", status_code=204)
def create_subscription(body: PushSubscription, request: Request, background: BackgroundTasks) -> None:
    wait = subscribe_cooldown.wait_time(visitor_key(request.client.host if request.client else None))
    if wait:
        raise HTTPException(
            status_code=429, detail="Please wait a moment.", headers={"Retry-After": str(math.ceil(wait))}
        )
    try:
        saved = push.subscribe(body.model_dump())
    except push.InvalidSubscription as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    background.add_task(
        push.send,
        saved,
        "Alerts are on",
        "You'll get a notification when the LaHave Ferry goes out of service or comes back.",
    )


# Not rate limited: it only removes data, and someone who turns alerts on and
# straight back off must not keep getting them.
@router.post("/api/push/unsubscribe", status_code=204)
def delete_subscription(body: Unsubscribe) -> None:
    push.unsubscribe(body.endpoint)
