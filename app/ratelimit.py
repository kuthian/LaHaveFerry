"""Limits how often one visitor can try something. It slows down admin password guessing.

Visitors are told apart by IP address. Behind Caddy, uvicorn's --proxy-headers
makes the request's client address the visitor's real IP. IPv6 addresses are
grouped by their /64 network, because one household can use any address in it.

The record is kept in memory, so it starts empty on every restart. That is
fine for a single worker; more workers would each keep their own.
"""

from __future__ import annotations

import ipaddress
import threading
import time

# Expired entries are cleared once this many visitors are being tracked.
PRUNE_AT = 10_000


def visitor_key(host: str | None) -> str:
    if not host:
        return "unknown"
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host
    if address.version == 6:
        if address.ipv4_mapped:
            return str(address.ipv4_mapped)
        return str(ipaddress.ip_network(f"{address}/64", strict=False))
    return str(address)


class Cooldown:
    """Allows one action per key every ``seconds``."""

    def __init__(self, seconds: float) -> None:
        self.seconds = seconds
        self._next_allowed: dict[str, float] = {}
        self._lock = threading.Lock()

    def wait_time(self, key: str, now: float | None = None) -> float:
        """Seconds until ``key`` may act again, or 0 after recording that it acted now."""
        moment = time.monotonic() if now is None else now
        with self._lock:
            allowed_at = self._next_allowed.get(key, 0.0)
            if moment < allowed_at:
                return allowed_at - moment
            if len(self._next_allowed) >= PRUNE_AT:
                self._next_allowed = {k: t for k, t in self._next_allowed.items() if t > moment}
            self._next_allowed[key] = moment + self.seconds
            return 0.0

    def clear(self) -> None:
        with self._lock:
            self._next_allowed.clear()
