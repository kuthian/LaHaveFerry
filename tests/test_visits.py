"""Counting daily visitors without keeping track of who they were."""

import json
from datetime import UTC, datetime, timedelta

from app import visits
from app.storage import data_dir, read_json
from tests.helpers import signed_in, visitor

# Noon in Halifax on Dec 5 2026.
NOON = datetime(2026, 12, 5, 16, 0, tzinfo=UTC)
PHONE = "Mozilla/5.0 (iPhone)"
LAPTOP = "Mozilla/5.0 (Macintosh)"


def test_a_visitor_counts_once_a_day() -> None:
    for minutes in range(0, 300, 60):
        visits.record("203.0.113.1", PHONE, NOON + timedelta(minutes=minutes))
    assert visits.summary(NOON)["today"] == 1


def test_different_networks_and_devices_count_separately() -> None:
    visits.record("203.0.113.1", PHONE, NOON)
    visits.record("203.0.113.1", LAPTOP, NOON)
    visits.record("203.0.113.2", PHONE, NOON)
    assert visits.summary(NOON)["today"] == 3


def test_each_day_starts_fresh_with_a_new_salt() -> None:
    visits.record("203.0.113.1", PHONE, NOON)
    first_salt = read_json(visits.VISITS_FILE, {})["today"]["salt"]
    tomorrow = NOON + timedelta(days=1)
    visits.record("203.0.113.1", PHONE, tomorrow)
    saved = read_json(visits.VISITS_FILE, {})
    assert saved["today"]["salt"] != first_salt
    assert saved["days"] == {"2026-12-05": 1, "2026-12-06": 1}


def test_days_follow_halifax_time() -> None:
    # 02:00 UTC on Dec 6 is still 10 p.m. on Dec 5 in Halifax.
    visits.record("203.0.113.1", PHONE, datetime(2026, 12, 6, 2, 0, tzinfo=UTC))
    assert read_json(visits.VISITS_FILE, {})["days"] == {"2026-12-05": 1}


def test_no_ip_address_or_browser_is_stored() -> None:
    visits.record("203.0.113.77", PHONE, NOON)
    stored = (data_dir() / visits.VISITS_FILE).read_text()
    assert "203.0.113.77" not in stored and "iPhone" not in stored


def test_summary_sums_days_and_fills_gaps_with_zero() -> None:
    for days_ago, count in [(0, 2), (3, 4), (10, 5), (40, 9)]:
        for n in range(count):
            visits.record(f"198.51.100.{n}", PHONE, NOON - timedelta(days=days_ago))
    result = visits.summary(NOON)
    assert (result["today"], result["last_7_days"], result["last_30_days"]) == (2, 6, 11)
    assert len(result["daily"]) == 30
    assert result["daily"][-1] == {"date": "2026-12-05", "visitors": 2}
    assert result["daily"][-2] == {"date": "2026-12-04", "visitors": 0}


def test_old_days_are_dropped() -> None:
    visits.record("203.0.113.1", PHONE, NOON - timedelta(days=visits.KEEP_DAYS + 5))
    visits.record("203.0.113.1", PHONE, NOON)
    assert list(read_json(visits.VISITS_FILE, {})["days"]) == ["2026-12-05"]


def test_loading_the_status_counts_a_visit_but_not_the_servers_own_checks() -> None:
    visitor("203.0.113.9").get("/api/status", headers={"user-agent": PHONE})
    visitor("127.0.0.1").get("/api/status")
    today = visits.local_day(datetime.now(UTC))
    assert read_json(visits.VISITS_FILE, {})["days"] == {today: 1}


def test_a_broken_counter_never_breaks_the_status() -> None:
    (data_dir() / visits.VISITS_FILE).write_text("{not json")
    assert visitor("203.0.113.9").get("/api/status").status_code == 200


def test_admin_sees_the_visitor_summary() -> None:
    visitor("203.0.113.9").get("/api/status", headers={"user-agent": PHONE})
    body = signed_in().get("/api/admin").json()["visitors"]
    assert body["today"] == 1 and body["last_7_days"] == 1 and len(body["daily"]) == 30
    assert json.dumps(body).count("visitors") == 30
