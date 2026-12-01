"""Requests with bad or hostile input are refused, and sessions cannot be forged."""

import time

import pytest
from fastapi.testclient import TestClient

from app import admin, push
from app.main import app
from app.storage import read_json, write_json
from tests.helpers import PASSWORD, signed_in, subscription


def test_overlong_password_is_refused_before_hashing() -> None:
    admin.set_password(PASSWORD)
    assert TestClient(app).post("/api/admin/login", json={"password": "x" * 201}).status_code == 422


def test_overlong_notice_is_refused() -> None:
    client = signed_in()
    assert client.put("/api/admin/notice", json={"text": "x" * (admin.MAX_NOTICE + 1)}).status_code == 422
    assert client.put("/api/admin/notice", json={"text": "x" * admin.MAX_NOTICE}).status_code == 200


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"endpoint": "https://fcm.googleapis.com/fcm/send/x"},
        {"endpoint": "https://fcm.googleapis.com/fcm/send/x", "keys": {"p256dh": "a"}},
        {"endpoint": "https://fcm.googleapis.com/fcm/send/x", "keys": {"p256dh": "", "auth": ""}},
        {"endpoint": "https://fcm.googleapis.com/" + "x" * 1000, "keys": {"p256dh": "a", "auth": "b"}},
        {"endpoint": "https://fcm.googleapis.com/fcm/send/x", "keys": {"p256dh": "a" * 201, "auth": "b"}},
    ],
)
def test_malformed_subscriptions_are_refused(body) -> None:
    assert TestClient(app).post("/api/push/subscribe", json=body).status_code == 422
    assert push.subscriptions() == []


def test_subscription_limit() -> None:
    write_json(push.SUBSCRIPTIONS_FILE, [{**subscription(n), "created_at": "x"} for n in range(push.MAX_SUBSCRIPTIONS)])
    with pytest.raises(push.InvalidSubscription):
        push.subscribe(subscription(push.MAX_SUBSCRIPTIONS))
    # Renewing an existing subscription still works at the limit.
    push.subscribe(subscription(0))


def test_forged_or_expired_sessions_are_refused() -> None:
    admin.set_password(PASSWORD)
    token = admin.new_session()
    expires, _, signature = token.partition(".")
    assert admin.session_is_valid(token)
    assert not admin.session_is_valid(f"{int(expires) + 999}.{signature}")
    assert not admin.session_is_valid(f"{expires}.{'0' * len(signature)}")
    assert not admin.session_is_valid("not-a-token")
    assert not admin.session_is_valid("")
    assert not admin.session_is_valid(admin.new_session(now=time.time() - admin.SESSION_SECONDS - 1))


def test_session_cookie_is_locked_down() -> None:
    admin.set_password(PASSWORD)
    response = TestClient(app).post("/api/admin/login", json={"password": PASSWORD})
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "path=/api/admin" in cookie


def test_admin_api_needs_a_session() -> None:
    client = TestClient(app)
    assert client.get("/api/admin").status_code == 401
    assert client.put("/api/admin/notice", json={"text": "Hi"}).status_code == 401
    assert client.delete("/api/admin/notice").status_code == 401


def test_storage_treats_missing_or_empty_files_as_empty(tmp_path) -> None:
    assert read_json("nothing-here.json", []) == []
    (tmp_path / "empty.json").write_text("  \n")
    assert read_json("empty.json", {"a": 1}) == {"a": 1}
    write_json("saved.json", {"b": 2})
    assert read_json("saved.json", None) == {"b": 2}
    assert not list(tmp_path.glob("*.tmp"))
