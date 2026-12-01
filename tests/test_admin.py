"""The admin page: password, sessions, and the notice."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import admin
from app.main import app
from tests.helpers import NOW, PASSWORD, check_with, serves, signed_in, visitor


def test_admin_is_closed_until_a_password_is_set() -> None:
    response = TestClient(app).post("/api/admin/login", json={"password": "anything at all"})
    assert response.status_code == 503
    assert TestClient(app).get("/api/admin").status_code == 401


def test_wrong_password_is_refused_and_guessing_is_slowed() -> None:
    admin.set_password(PASSWORD)
    client = visitor("198.51.100.9")
    assert client.post("/api/admin/login", json={"password": "wrong password!"}).status_code == 401
    assert client.post("/api/admin/login", json={"password": PASSWORD}).status_code == 429
    assert client.get("/api/admin").status_code == 401


def test_short_passwords_are_refused() -> None:
    with pytest.raises(ValueError):
        admin.set_password("short")


def test_admin_sees_how_the_511_check_is_going() -> None:
    check_with(serves("nope", status=500), now=NOW)
    client = signed_in()
    assert client.get("/api/admin/session").json() == {"signed_in": True, "password_set": True}
    check = client.get("/api/admin").json()["check"]
    assert check["last_attempt_at"] == NOW.isoformat()
    assert check["last_success_at"] is None
    assert "500" in check["error"]


def test_new_password_signs_everyone_out() -> None:
    client = signed_in()
    admin.set_password("a different long password")
    assert client.get("/api/admin").status_code == 401


def test_logout() -> None:
    client = signed_in()
    client.post("/api/admin/logout")
    assert client.get("/api/admin").status_code == 401


def test_notice_shows_on_the_public_page() -> None:
    client = signed_in()
    client.put("/api/admin/notice", json={"text": "Out of service for refit.", "closed": True})
    notice = TestClient(app).get("/api/status").json()["notice"]
    assert notice["text"] == "Out of service for refit."
    assert notice["closed"] is True
    client.delete("/api/admin/notice")
    assert TestClient(app).get("/api/status").json()["notice"] is None


def test_notice_ends_on_its_own() -> None:
    admin.set_notice("Back Friday", closed=True, until=NOW + timedelta(days=1), now=NOW)
    assert admin.get_notice(NOW + timedelta(hours=23))
    assert admin.get_notice(NOW + timedelta(days=1)) is None


def test_notice_needs_text_and_a_time_zone() -> None:
    client = signed_in()
    assert client.put("/api/admin/notice", json={"text": "   "}).status_code == 422
    assert client.put("/api/admin/notice", json={"text": "Hi", "until": "2026-11-01T12:00"}).status_code == 422
