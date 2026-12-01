"""The cooldowns that slow down repeated requests."""

from app.ratelimit import Cooldown, visitor_key


def test_cooldown_ends() -> None:
    cooldown = Cooldown(120)
    assert cooldown.wait_time("a", now=0) == 0
    assert cooldown.wait_time("a", now=119) == 1
    assert cooldown.wait_time("a", now=120) == 0


def test_ipv6_visitors_are_grouped_by_network() -> None:
    assert visitor_key("2001:db8:1:2:aaaa::1") == visitor_key("2001:db8:1:2:bbbb::9") == "2001:db8:1:2::/64"
    assert visitor_key("2001:db8:1:3::1") != visitor_key("2001:db8:1:2::1")
    assert visitor_key("::ffff:203.0.113.7") == "203.0.113.7"
    assert visitor_key("203.0.113.7") == "203.0.113.7"
