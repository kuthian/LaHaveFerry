"""The admin password and sessions, and the official notice.

The admin page at /admin lets the site's owner post a notice that outranks the
status from 511 Nova Scotia, and see whether the app can still read 511. Its
password is set on the server, and only a scrypt hash of it is kept:

    .venv/bin/python -m app.admin set-password

Until a password is set, the admin page cannot be used.
"""

from __future__ import annotations

import getpass
import hashlib
import hmac
import os
import secrets
import sys
import time
from datetime import UTC, datetime
from typing import Any

from app.storage import LOCK, data_dir, read_json, write_json

ADMIN_FILE = "admin.json"
SECRET_FILE = "secret.key"
SESSION_SECONDS = 30 * 24 * 60 * 60
MIN_PASSWORD = 12
MAX_NOTICE = 500
_SCRYPT = {"n": 2**14, "r": 8, "p": 1}


def _secret() -> bytes:
    """A random key made on first use. It signs admin sessions."""
    path = data_dir() / SECRET_FILE
    with LOCK:
        if not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(secrets.token_bytes(32))
        return path.read_bytes()


def _settings() -> dict[str, Any]:
    return read_json(ADMIN_FILE, {})


def _update(**changes: Any) -> None:
    with LOCK:
        write_json(ADMIN_FILE, {**_settings(), **changes})


# Password


def _hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)


def set_password(password: str) -> None:
    if len(password) < MIN_PASSWORD:
        raise ValueError(f"The password must be at least {MIN_PASSWORD} characters.")
    salt = secrets.token_bytes(16)
    _update(password=f"scrypt${salt.hex()}${_hash_password(password, salt).hex()}")


def password_is_set() -> bool:
    return bool(_settings().get("password"))


def check_password(password: str) -> bool:
    stored = _settings().get("password", "")
    if not stored:
        return False
    _, salt, digest = stored.split("$")
    return hmac.compare_digest(_hash_password(password, bytes.fromhex(salt)).hex(), digest)


# Sessions. A token is "<expiry>.<signature>". The signature covers the password hash,
# so setting a new password signs everyone out.


def _sign(expires: int) -> str:
    message = f"{expires}.{_settings().get('password', '')}".encode()
    return hmac.new(_secret(), message, hashlib.sha256).hexdigest()


def new_session(now: float | None = None) -> str:
    expires = int((time.time() if now is None else now) + SESSION_SECONDS)
    return f"{expires}.{_sign(expires)}"


def session_is_valid(token: str | None, now: float | None = None) -> bool:
    if not token or not password_is_set():
        return False
    expires, _, signature = token.partition(".")
    if not expires.isdigit() or int(expires) < (time.time() if now is None else now):
        return False
    return hmac.compare_digest(signature, _sign(int(expires)))


# Official notice


def get_notice(now: datetime | None = None) -> dict[str, Any] | None:
    """The notice, unless there is none or it has expired."""
    notice = _settings().get("notice")
    if not notice:
        return None
    until = notice.get("until")
    if until and datetime.fromisoformat(until) <= (now or datetime.now(UTC)):
        return None
    return notice


def set_notice(text: str, closed: bool, until: datetime | None, now: datetime | None = None) -> dict[str, Any]:
    text = text.strip()
    if not text or len(text) > MAX_NOTICE:
        raise ValueError(f"The notice must be 1 to {MAX_NOTICE} characters.")
    notice = {
        "text": text,
        "closed": closed,
        "until": until.astimezone(UTC).isoformat() if until else None,
        "posted_at": (now or datetime.now(UTC)).astimezone(UTC).isoformat(),
    }
    _update(notice=notice)
    return notice


def clear_notice() -> None:
    _update(notice=None)


def _main(argv: list[str]) -> int:
    if argv != ["set-password"]:
        print("Usage: python -m app.admin set-password", file=sys.stderr)
        return 2
    password = getpass.getpass("New admin password: ")
    if getpass.getpass("Again: ") != password:
        print("The passwords did not match. Nothing was changed.", file=sys.stderr)
        return 1
    try:
        set_password(password)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Admin password saved in {data_dir() / ADMIN_FILE}. Existing admin sessions were signed out.")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
