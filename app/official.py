"""The LaHave ferry's official status from 511 Nova Scotia.

511 Nova Scotia (Department of Public Works) publishes the status of each provincial
ferry. The app reads the LaHave entry's map popup every five minutes and keeps the
result in data/official.json.

The popup is used because it is small and robots.txt allows it; the site asks
automated clients not to use its /list/getdata/ endpoints. 511's terms allow
reproducing its information for non-commercial use, and the page credits it.
If 511 Nova Scotia issues an API key, its /api/v2/get/ferryterminals endpoint
would be the better source.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from html.parser import HTMLParser
from typing import Any

import httpx

from app import push
from app.ferry import HALIFAX
from app.storage import LOCK, read_json, write_json

SOURCE_URL = "https://511.novascotia.ca/tooltip/FerryTerminals/1?lang=en&noCss=true"
SOURCE_PAGE = "https://511.novascotia.ca/list/pois/ferryterminals"
FERRY_NAME = "LaHave"
USER_AGENT = "lahaveferry.ca (+https://lahaveferry.ca)"
POLL_INTERVAL = timedelta(minutes=5)
# While 511 refuses the app (403 Forbidden or 429 Too Many Requests), ask much
# less often, so a blocked app does not keep sending requests 511 has turned down.
REFUSED_INTERVAL = timedelta(hours=1)
REFUSED_CODES = {403, 429}
# A status not confirmed for this long is not shown as current.
STALE_AFTER = timedelta(minutes=30)
OFFICIAL_FILE = "official.json"
# Rows the page shows on their own. Any others 511 adds go in details.
KNOWN_ROWS = {"Region", "Status", "Last Updated"}

log = logging.getLogger(__name__)


class SourceChanged(Exception):
    """511's popup no longer looks the way the parser expects."""


class _TooltipParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.name = ""
        self.rows: dict[str, str] = {}
        self._cell: str | None = None
        self._text = ""
        self._header = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("th", "td", "b"):
            self._cell, self._text = tag, ""

    def handle_endtag(self, tag: str) -> None:
        if tag != self._cell:
            return
        text = " ".join(self._text.split())
        if tag == "b" and not self.name:
            self.name = text
        elif tag == "th":
            self._header = text
        elif tag == "td" and self._header:
            self.rows[self._header] = text
            self._header = ""
        self._cell = None

    def handle_data(self, data: str) -> None:
        if self._cell:
            self._text += data


def parse_tooltip(html: str) -> dict[str, Any]:
    """The status, 511's last-updated time, and any extra rows from the popup."""
    parser = _TooltipParser()
    parser.feed(html)
    if parser.name != FERRY_NAME:
        raise SourceChanged(f"Expected the {FERRY_NAME} ferry, found {parser.name or 'nothing'}.")
    status = parser.rows.get("Status", "")
    if not status:
        raise SourceChanged("The popup has no Status row.")
    updated_text = parser.rows.get("Last Updated", "")
    try:
        # 511 shows Atlantic time, for example "Nov 19 2026, 12:01 AM".
        updated = datetime.strptime(updated_text, "%b %d %Y, %I:%M %p").replace(tzinfo=HALIFAX)
        updated_at: str | None = updated.astimezone(UTC).isoformat()
    except ValueError:
        updated_at = None
    details = {k: v for k, v in parser.rows.items() if k not in KNOWN_ROWS and v}
    return {"status": status, "source_updated_at": updated_at, "details": details}


def load() -> dict[str, Any]:
    return read_json(OFFICIAL_FILE, {})


def is_running(status: str) -> bool:
    return status.strip().lower() == "in service"


def current(now: datetime) -> dict[str, Any] | None:
    """The last status read from 511, or None if there has never been one."""
    saved = load()
    if not saved.get("status"):
        return None
    checked_at = datetime.fromisoformat(saved["last_success_at"])
    return {
        "status": saved["status"],
        "running": is_running(saved["status"]),
        "source_updated_at": saved.get("source_updated_at"),
        "details": saved.get("details", {}),
        "checked_at": saved["last_success_at"],
        "stale": now - checked_at > STALE_AFTER,
    }


def record_success(result: dict[str, Any], now: datetime) -> None:
    with LOCK:
        write_json(
            OFFICIAL_FILE,
            {
                **load(),
                **result,
                "last_attempt_at": now.isoformat(),
                "last_success_at": now.isoformat(),
                "error": None,
                "refused": False,
            },
        )


def record_failure(error: str, now: datetime, refused: bool = False) -> None:
    with LOCK:
        write_json(OFFICIAL_FILE, {**load(), "last_attempt_at": now.isoformat(), "error": error, "refused": refused})


async def check_once(client: httpx.AsyncClient, now: datetime | None = None) -> None:
    """Reads 511 once and saves what it says, or why it could not be read."""
    moment = now or datetime.now(UTC)
    try:
        response = await client.get(SOURCE_URL, headers={"User-Agent": USER_AGENT}, timeout=15)
        response.raise_for_status()
        result = parse_tooltip(response.text)
    except (httpx.HTTPError, SourceChanged) as error:
        log.warning("Could not read the ferry status from 511: %s", error)
        refused = isinstance(error, httpx.HTTPStatusError) and error.response.status_code in REFUSED_CODES
        record_failure(f"{type(error).__name__}: {error}", moment, refused)
        return
    before = load().get("status")
    record_success(result, moment)
    # Only a change between two good reads is news. The first read ever, or 511
    # coming back after an outage with the same status, sends nothing.
    if before and before != result["status"]:
        title, body = push.status_message(result["status"], is_running(result["status"]), result["details"])
        sent = await asyncio.to_thread(push.send_to_all, title, body)
        log.info("Status changed from %s to %s; notified %d subscribers", before, result["status"], sent)


def _seconds_until_due(now: datetime) -> float:
    saved = load()
    last = saved.get("last_attempt_at")
    if not last:
        return 0
    interval = REFUSED_INTERVAL if saved.get("refused") else POLL_INTERVAL
    due = datetime.fromisoformat(last) + interval
    return max((due - now).total_seconds(), 0)


async def poll_forever() -> None:
    """Checks 511 every POLL_INTERVAL, or every REFUSED_INTERVAL while 511 refuses
    the app. A restart waits for the next due check
    instead of asking again straight away, so deploys and reloads do not add requests."""
    async with httpx.AsyncClient(follow_redirects=True) as client:
        while True:
            await asyncio.sleep(_seconds_until_due(datetime.now(UTC)))
            try:
                await check_once(client)
            except Exception:
                # Never let one bad check stop the loop for good.
                log.exception("Unexpected error while checking 511")
                record_failure("Unexpected error; see the server log.", datetime.now(UTC))
