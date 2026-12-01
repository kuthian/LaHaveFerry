"""Push alerts: subscribing, sending, and when alerts go out."""

import base64
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app import push
from app.main import app
from tests.helpers import NOW, TOOLTIP, check_with, serves, signed_in, subscription, visitor


def test_push_key_is_a_stable_public_key() -> None:
    client = TestClient(app)
    key = client.get("/api/push/key").json()["public_key"]
    assert key == client.get("/api/push/key").json()["public_key"]
    raw = base64.urlsafe_b64decode(key + "=" * (-len(key) % 4))
    assert len(raw) == 65 and raw[0] == 4


def test_subscribing_saves_it_and_sends_a_confirmation(pushes) -> None:
    response = TestClient(app).post("/api/push/subscribe", json=subscription())
    assert response.status_code == 204
    assert [s["endpoint"] for s in push.subscriptions()] == [subscription()["endpoint"]]
    assert len(pushes.sent) == 1
    assert "Alerts are on" in pushes.sent[0]["data"]
    assert pushes.sent[0]["vapid_claims"] == {"sub": "https://lahaveferry.ca"}


def test_subscribing_twice_keeps_one_copy() -> None:
    push.subscribe(subscription())
    push.subscribe(subscription())
    assert len(push.subscriptions()) == 1


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://fcm.googleapis.com/fcm/send/x",
        "https://127.0.0.1/x",
        "https://169.254.169.254/metadata",
        "https://evil.example/x",
        "https://fcm.googleapis.com.evil.example/x",
        "https://fcm.googleapis.com:8443/x",
    ],
)
def test_only_real_push_services_are_accepted(endpoint) -> None:
    body = {**subscription(), "endpoint": endpoint}
    assert TestClient(app).post("/api/push/subscribe", json=body).status_code == 422
    assert push.subscriptions() == []


def test_apple_mozilla_and_microsoft_endpoints_are_accepted() -> None:
    for n, host in enumerate(
        ["web.push.apple.com", "updates.push.services.mozilla.com", "wns2-par02p.notify.windows.com"]
    ):
        push.subscribe(subscription(n, host))
    assert len(push.subscriptions()) == 3


def test_unsubscribing_removes_it() -> None:
    push.subscribe(subscription(1))
    push.subscribe(subscription(2))
    assert (
        TestClient(app).post("/api/push/unsubscribe", json={"endpoint": subscription(1)["endpoint"]}).status_code == 204
    )
    assert [s["endpoint"] for s in push.subscriptions()] == [subscription(2)["endpoint"]]


def test_subscribing_is_rate_limited() -> None:
    client = visitor("203.0.113.5")
    assert client.post("/api/push/subscribe", json=subscription(1)).status_code == 204
    assert client.post("/api/push/subscribe", json=subscription(2)).status_code == 429


def test_status_change_alerts_everyone(pushes) -> None:
    push.subscribe(subscription(1))
    push.subscribe(subscription(2))
    check_with(serves(TOOLTIP), now=NOW)
    assert pushes.sent == []
    out = TOOLTIP.replace("In Service", "Out of Service").replace(
        "</tbody>", '<tr><th scope="row">Service Suspension</th><td>Mechanical repairs</td></tr></tbody>'
    )
    check_with(serves(out), now=NOW + timedelta(minutes=5))
    assert len(pushes.sent) == 2
    assert "Out of Service" in pushes.sent[0]["data"] and "Mechanical repairs" in pushes.sent[0]["data"]
    check_with(serves(TOOLTIP), now=NOW + timedelta(minutes=10))
    assert len(pushes.sent) == 4
    assert "LaHave Ferry is running" in pushes.sent[-1]["data"]


def test_no_alert_without_a_change(pushes) -> None:
    push.subscribe(subscription())
    check_with(serves(TOOLTIP), now=NOW)
    check_with(serves("down", status=503), now=NOW + timedelta(minutes=5))
    check_with(serves(TOOLTIP), now=NOW + timedelta(minutes=10))
    assert pushes.sent == []


def test_subscriptions_the_push_service_says_are_gone_are_dropped(pushes) -> None:
    push.subscribe(subscription(1))
    push.subscribe(subscription(2))
    push.subscribe(subscription(3))
    pushes.fail[subscription(1)["endpoint"]] = 410
    pushes.fail[subscription(2)["endpoint"]] = 500
    assert push.send_to_all("Test", "Body") == 2
    assert [s["endpoint"] for s in push.subscriptions()] == [subscription(2)["endpoint"], subscription(3)["endpoint"]]


def test_out_of_service_notice_alerts_once(pushes) -> None:
    push.subscribe(subscription())
    client = signed_in()
    client.put("/api/admin/notice", json={"text": "Closed for refit until Friday.", "closed": True})
    assert len(pushes.sent) == 1 and "Closed for refit until Friday." in pushes.sent[0]["data"]
    client.put("/api/admin/notice", json={"text": "Closed for refit until Friday.", "closed": True})
    assert len(pushes.sent) == 1
    client.put("/api/admin/notice", json={"text": "Road work near the landing.", "closed": False})
    assert len(pushes.sent) == 1
    assert client.get("/api/admin").json()["subscribers"] == 1


def test_alert_wording() -> None:
    assert push.status_message("In Service", True, {}) == (
        "LaHave Ferry is running",
        "The ferry is now listed as in service.",
    )
    assert push.status_message("Out of Service", False, {}) == (
        "LaHave Ferry: Out of Service",
        "The ferry is now listed as out of service.",
    )
    assert push.status_message("Out of Service", False, {"Service Suspension": "Mechanical repairs"})[1] == (
        "The ferry is now listed as out of service. Service Suspension: Mechanical repairs."
    )


def test_alerts_can_be_turned_off_straight_after_turning_them_on() -> None:
    """Unsubscribing is not rate limited, so a quick on-then-off really stops the alerts."""
    client = visitor("203.0.113.5")
    assert client.post("/api/push/subscribe", json=subscription()).status_code == 204
    assert client.post("/api/push/unsubscribe", json={"endpoint": subscription()["endpoint"]}).status_code == 204
    assert push.subscriptions() == []
