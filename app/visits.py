"""Counts visitors per day without keeping track of who they were.

A visit is a load of /api/status, which only a browser running the page makes.
Each day gets a new random salt, and a visitor is recognized within that day by a
keyed hash of their network and browser. When the day ends, the salt and the
hashes are thrown away, so visits on different days cannot be linked and IP
addresses are never stored. Only the daily totals are kept.

Totals for a week or a month are sums of daily visitors, so someone who comes back
on another day counts again.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import date, datetime, timedelta

from app.ferry import HALIFAX
from app.storage import LOCK, read_json, write_json

VISITS_FILE = "visits.json"
# Daily totals older than this are dropped.
KEEP_DAYS = 90


def local_day(now: datetime) -> str:
    """Days follow Atlantic time, where the ferry runs."""
    return now.astimezone(HALIFAX).date().isoformat()


def record(visitor: str, user_agent: str, now: datetime) -> None:
    """Counts the visitor once for today. ``visitor`` identifies their network."""
    day = local_day(now)
    with LOCK:
        saved = read_json(VISITS_FILE, {})
        today = saved.get("today") or {}
        if today.get("date") != day:
            # A new day: a new salt, and yesterday's salt and hashes are gone.
            today = {"date": day, "salt": secrets.token_hex(16), "seen": []}
        fingerprint = hmac.new(
            bytes.fromhex(today["salt"]), f"{visitor}|{user_agent}".encode(), hashlib.sha256
        ).hexdigest()[:16]
        if fingerprint in today["seen"]:
            return
        today["seen"].append(fingerprint)
        oldest = (date.fromisoformat(day) - timedelta(days=KEEP_DAYS - 1)).isoformat()
        days = {d: n for d, n in saved.get("days", {}).items() if d >= oldest}
        days[day] = len(today["seen"])
        write_json(VISITS_FILE, {"days": days, "today": today})


def summary(now: datetime, days: int = 30) -> dict:
    """Visitors today, over the last 7 and 30 days, and each day for the last ``days`` days."""
    counts = read_json(VISITS_FILE, {}).get("days", {})
    today = date.fromisoformat(local_day(now))
    daily = [
        {"date": d, "visitors": counts.get(d, 0)}
        for d in ((today - timedelta(days=offset)).isoformat() for offset in range(days - 1, -1, -1))
    ]
    return {
        "today": daily[-1]["visitors"],
        "last_7_days": sum(day["visitors"] for day in daily[-7:]),
        "last_30_days": sum(day["visitors"] for day in daily[-30:]),
        "daily": daily,
    }
