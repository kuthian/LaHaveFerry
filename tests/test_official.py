"""Reading the ferry status from 511 Nova Scotia."""

from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from app import official
from app.main import app
from tests.helpers import NOW, TOOLTIP, check_with, serves


def test_reads_the_511_popup() -> None:
    result = official.parse_tooltip(TOOLTIP)
    assert result["status"] == "In Service"
    # 12:01 AM Atlantic standard time is 04:01 UTC.
    assert result["source_updated_at"] == "2026-11-19T04:01:00+00:00"
    assert result["details"] == {}


def test_keeps_extra_rows_511_adds() -> None:
    html = TOOLTIP.replace("In Service", "Out of Service").replace(
        "</tbody>", '<tr><th scope="row">Service Suspension</th><td>Mechanical repairs</td></tr></tbody>'
    )
    result = official.parse_tooltip(html)
    assert result["status"] == "Out of Service"
    assert result["details"] == {"Service Suspension": "Mechanical repairs"}
    assert not official.is_running(result["status"])


def test_refuses_a_popup_for_another_ferry_or_a_changed_page() -> None:
    with pytest.raises(official.SourceChanged):
        official.parse_tooltip(TOOLTIP.replace("LaHave", "Tancook"))
    with pytest.raises(official.SourceChanged):
        official.parse_tooltip("<html><body>Maintenance</body></html>")


def test_status_shows_nothing_official_until_511_has_been_read() -> None:
    body = TestClient(app).get("/api/status").json()
    assert body["official"] is None
    assert [t["name"] for t in body["terminals"]] == ["LaHave", "Riverport"]
    assert all(len(t["departures"]) == 3 for t in body["terminals"])


def test_a_successful_check_shows_on_the_page() -> None:
    check_with(serves(TOOLTIP), now=datetime.now(UTC))
    found = TestClient(app).get("/api/status").json()["official"]
    assert found["status"] == "In Service"
    assert found["running"] is True
    assert found["stale"] is False
    assert found["source_url"] == official.SOURCE_PAGE


def test_a_failed_check_keeps_the_last_known_status() -> None:
    check_with(serves(TOOLTIP), now=NOW)
    check_with(serves("down for maintenance", status=503), now=NOW + timedelta(minutes=5))
    saved = official.load()
    assert saved["status"] == "In Service"
    assert saved["last_success_at"] == NOW.isoformat()
    assert "503" in saved["error"]


def test_a_status_not_confirmed_lately_is_stale() -> None:
    check_with(serves(TOOLTIP), now=NOW)
    assert official.current(NOW + timedelta(minutes=29))["stale"] is False
    assert official.current(NOW + timedelta(minutes=31))["stale"] is True


def test_restarts_wait_for_the_next_due_check() -> None:
    assert official._seconds_until_due(NOW) == 0
    check_with(serves(TOOLTIP), now=NOW)
    assert official._seconds_until_due(NOW + timedelta(minutes=2)) == 180
    assert official._seconds_until_due(NOW + timedelta(minutes=6)) == 0


@pytest.mark.parametrize("code", [403, 429])
def test_checks_less_often_while_511_refuses_the_app(code: int) -> None:
    check_with(serves(TOOLTIP), now=NOW)
    check_with(serves("Forbidden", status=code), now=NOW + timedelta(minutes=5))
    assert official.load()["refused"] is True
    assert official._seconds_until_due(NOW + timedelta(minutes=10)) == 55 * 60
    assert official._seconds_until_due(NOW + timedelta(minutes=65)) == 0
    # The first good read goes back to the normal interval.
    check_with(serves(TOOLTIP), now=NOW + timedelta(minutes=65))
    assert official.load()["refused"] is False
    assert official._seconds_until_due(NOW + timedelta(minutes=67)) == 180


def test_other_failures_keep_the_normal_interval() -> None:
    check_with(serves("down for maintenance", status=503), now=NOW)
    assert official.load()["refused"] is False
    assert official._seconds_until_due(NOW + timedelta(minutes=2)) == 180


def test_check_identifies_itself() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["agent"] = request.headers["user-agent"]
        seen["url"] = str(request.url)
        return httpx.Response(200, text=TOOLTIP)

    check_with(handler)
    assert seen["agent"] == official.USER_AGENT
    assert seen["url"] == official.SOURCE_URL


def test_reporting_is_gone() -> None:
    assert TestClient(app).post("/api/reports", json={"status": "running"}).status_code in (404, 405)
