"""The LaHave ferry timetable.

The ferry crosses the LaHave River between LaHave and East LaHave, the Riverport side.
It leaves LaHave on the hour and half hour and leaves Riverport on the quarter and
three-quarter hour. From 11:00 PM to 5:30 AM it runs on call instead.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

HALIFAX = ZoneInfo("America/Halifax")
ON_CALL_PHONE = "902-527-7632"
# Scheduled service runs from 5:30 AM until on-call service starts at 11:00 PM.
SERVICE_START = time(5, 30)
ON_CALL_START = time(23, 0)
# Minutes past each hour that the ferry leaves each side, and where each landing is.
# The landings are the ends of the "LaHave River Ferry" route in OpenStreetMap.
TERMINALS = {
    "lahave": {
        "name": "LaHave",
        "minutes": (0, 30),
        "location": (44.29602, -64.361601),
    },
    "riverport": {
        "name": "Riverport",
        "minutes": (15, 45),
        "location": (44.302962, -64.359285),
    },
}


def departures_on(day: datetime, minutes: tuple[int, ...]) -> list[datetime]:
    """Scheduled departures for one side on the local date of ``day``."""
    start = datetime.combine(day.date(), SERVICE_START, HALIFAX)
    end = datetime.combine(day.date(), ON_CALL_START, HALIFAX)
    found: list[datetime] = []
    hour = start.replace(minute=0)
    while hour < end:
        for minute in minutes:
            departure = hour.replace(minute=minute)
            if start <= departure < end:
                found.append(departure)
        hour += timedelta(hours=1)
    return found


def next_departures(now: datetime, minutes: tuple[int, ...], count: int = 3) -> list[datetime]:
    local = now.astimezone(HALIFAX)
    upcoming: list[datetime] = []
    day = local
    while len(upcoming) < count:
        upcoming.extend(d for d in departures_on(day, minutes) if d >= local.replace(second=0, microsecond=0))
        day = (day + timedelta(days=1)).replace(hour=12)
    return upcoming[:count]


def is_on_call(now: datetime) -> bool:
    clock = now.astimezone(HALIFAX).time()
    return clock >= ON_CALL_START or clock < SERVICE_START
