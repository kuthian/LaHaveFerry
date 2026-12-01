"""Shared test data and helpers."""

import asyncio
from datetime import UTC, datetime

import httpx
from fastapi.testclient import TestClient

from app import admin, official
from app.ferry import HALIFAX
from app.main import app

PASSWORD = "correct horse battery"
NOW = datetime(2026, 10, 27, 15, 0, tzinfo=UTC)

# The LaHave popup as 511 Nova Scotia served it on Nov 19 2026.
TOOLTIP = """
<div class="map-tooltip">
    <h4><img src="/Content/Images/ic_ferryGreen.svg" alt="Ferry" /> Ferry</h4>
    <table class="table-condensed table-striped">
        <tbody>
            <tr><td colspan="2"><b>LaHave</b></td></tr>
            <tr><th scope="row">Region</th><td>Western</td></tr>
            <tr><th scope="row">Status</th><td>In Service</td></tr>
            <tr><th scope="row">Last Updated</th><td>Nov 19 2026, 12:01 AM</td></tr>
        </tbody>
    </table>
</div>
"""


def subscription(n: int = 1, host: str = "fcm.googleapis.com") -> dict:
    return {"endpoint": f"https://{host}/fcm/send/device{n}", "keys": {"p256dh": "BPk3y", "auth": "c2VjcmV0"}}


def signed_in() -> TestClient:
    admin.set_password(PASSWORD)
    client = visitor("198.51.100.9")
    assert client.post("/api/admin/login", json={"password": PASSWORD}).status_code == 200
    return client


def visitor(ip: str) -> TestClient:
    return TestClient(app, client=(ip, 50000))


def local(hour: int, minute: int, day: int = 27) -> datetime:
    return datetime(2026, 10, day, hour, minute, tzinfo=HALIFAX)


def check_with(handler, now: datetime = NOW) -> None:
    """Runs one 511 check against a fake 511."""

    async def run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            await official.check_once(client, now=now)

    asyncio.run(run())


def serves(html: str, status: int = 200):
    return lambda request: httpx.Response(status, text=html)
