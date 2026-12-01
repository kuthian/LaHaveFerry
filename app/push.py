"""Push notifications when the ferry's status changes.

Browsers that turn on alerts send a push subscription: an endpoint URL at their
push service (Google, Apple, Mozilla, or Microsoft) plus keys for encrypting
messages. They are kept in data/push_subscriptions.json. When the status from
511 Nova Scotia changes, or the admin posts an out-of-service notice, every
subscription gets a notification.

Messages are signed with a VAPID key made on first use and kept in
data/vapid_private.pem. Browsers tie a subscription to that key, so replacing
the file means everyone has to turn alerts on again.

The server sends a request to each endpoint, so only the known push services are
accepted. Anything else could make the server send requests into private networks.
"""

from __future__ import annotations

import base64
import json
import logging
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid
from pywebpush import WebPushException, webpush

from app.storage import LOCK, data_dir, read_json, write_json

SUBSCRIPTIONS_FILE = "push_subscriptions.json"
KEY_FILE = "vapid_private.pem"
# Push services identify the sender by this. A URL keeps an email address out of it.
VAPID_SUBJECT = "https://lahaveferry.ca"
# Hosts of the push services browsers use. An endpoint must be one of these or a subdomain.
PUSH_SERVICES = (
    "fcm.googleapis.com",
    "push.apple.com",
    "push.services.mozilla.com",
    "notify.windows.com",
)
MAX_SUBSCRIPTIONS = 20_000
# A status alert is useless an hour late, so push services may drop it after that.
TTL_SECONDS = 60 * 60

log = logging.getLogger(__name__)


class InvalidSubscription(ValueError):
    pass


def _vapid() -> Vapid:
    path = data_dir() / KEY_FILE
    with LOCK:
        if not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            key = Vapid()
            key.generate_keys()
            key.save_key(str(path))
            path.chmod(0o600)
    return Vapid.from_file(str(path))


def public_key() -> str:
    """The key browsers need to subscribe, as URL-safe base64 without padding."""
    raw = _vapid().public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _check(subscription: dict[str, Any]) -> dict[str, Any]:
    endpoint = subscription.get("endpoint")
    keys = subscription.get("keys") or {}
    if not isinstance(endpoint, str) or len(endpoint) > 1000:
        raise InvalidSubscription("Missing or overlong endpoint.")
    url = urlparse(endpoint)
    host = (url.hostname or "").lower()
    if url.scheme != "https" or url.port not in (None, 443):
        raise InvalidSubscription("The endpoint must be an https URL.")
    if not any(host == service or host.endswith("." + service) for service in PUSH_SERVICES):
        raise InvalidSubscription("The endpoint is not a known push service.")
    p256dh, auth = keys.get("p256dh"), keys.get("auth")
    if not all(isinstance(k, str) and 0 < len(k) <= 200 for k in (p256dh, auth)):
        raise InvalidSubscription("Missing or invalid keys.")
    return {"endpoint": endpoint, "keys": {"p256dh": p256dh, "auth": auth}}


def subscriptions() -> list[dict[str, Any]]:
    return read_json(SUBSCRIPTIONS_FILE, [])


def subscribe(subscription: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Saves a subscription, replacing any with the same endpoint. Returns the clean copy."""
    clean = _check(subscription)
    with LOCK:
        others = [s for s in subscriptions() if s["endpoint"] != clean["endpoint"]]
        if len(others) >= MAX_SUBSCRIPTIONS:
            raise InvalidSubscription("Too many subscriptions.")
        stamp = (now or datetime.now(UTC)).isoformat()
        write_json(SUBSCRIPTIONS_FILE, [*others, {**clean, "created_at": stamp}])
    return clean


def unsubscribe(endpoint: str) -> None:
    with LOCK:
        write_json(SUBSCRIPTIONS_FILE, [s for s in subscriptions() if s["endpoint"] != endpoint])


def send(subscription: dict[str, Any], title: str, body: str) -> bool:
    """Sends one notification. False when the push service says the subscription is gone."""
    payload = json.dumps({"title": title, "body": body, "url": "/"})
    try:
        webpush(
            subscription_info={"endpoint": subscription["endpoint"], "keys": subscription["keys"]},
            data=payload,
            vapid_private_key=_vapid(),
            vapid_claims={"sub": VAPID_SUBJECT},
            ttl=TTL_SECONDS,
            timeout=10,
            headers={"Urgency": "high"},
        )
    except WebPushException as error:
        status = error.response.status_code if error.response is not None else None
        if status in (404, 410):
            return False
        log.warning("Push to %s failed: %s", urlparse(subscription["endpoint"]).hostname, error)
    except Exception:
        log.exception("Push to %s failed", urlparse(subscription["endpoint"]).hostname)
    return True


def send_to_all(title: str, body: str) -> int:
    """Notifies every subscription and forgets the ones that are gone. Returns how many were sent."""
    current = subscriptions()
    gone = {s["endpoint"] for s in current if not send(s, title, body)}
    if gone:
        with LOCK:
            write_json(SUBSCRIPTIONS_FILE, [s for s in subscriptions() if s["endpoint"] not in gone])
    return len(current) - len(gone)


def status_message(status: str, running: bool, details: dict[str, str]) -> tuple[str, str]:
    """The notification for a new status from 511 Nova Scotia."""
    if running:
        return "LaHave Ferry is running", "The ferry is now listed as in service."
    extra = " ".join(f"{label}: {value}." for label, value in details.items())
    return f"LaHave Ferry: {status}", f"The ferry is now listed as {status.lower()}. {extra}".strip()
