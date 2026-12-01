"""The LaHave ferry timetable and landing locations."""

from fastapi.testclient import TestClient

from app.ferry import is_on_call, next_departures
from app.main import app
from tests.helpers import local


def test_lahave_leaves_on_the_hour_and_half_hour() -> None:
    assert next_departures(local(9, 1), (0, 30)) == [local(9, 30), local(10, 0), local(10, 30)]
    assert next_departures(local(9, 30), (0, 30))[0] == local(9, 30)


def test_riverport_leaves_on_the_quarter_hours() -> None:
    assert next_departures(local(9, 20), (15, 45))[:2] == [local(9, 45), local(10, 15)]


def test_overnight_skips_to_the_first_morning_crossing() -> None:
    assert next_departures(local(22, 40), (0, 30))[0] == local(5, 30, day=28)
    assert next_departures(local(22, 40), (15, 45))[:2] == [local(22, 45), local(5, 45, day=28)]
    assert next_departures(local(3, 0), (0, 30))[0] == local(5, 30)


def test_on_call_hours() -> None:
    assert is_on_call(local(23, 0))
    assert is_on_call(local(5, 29))
    assert not is_on_call(local(5, 30))
    assert not is_on_call(local(22, 59))


def test_each_landing_has_a_location() -> None:
    terminals = TestClient(app).get("/api/status").json()["terminals"]
    lahave, riverport = terminals
    assert (lahave["latitude"], lahave["longitude"]) == (44.29602, -64.361601)
    # The Riverport landing is across the river, to the north.
    assert riverport["latitude"] > lahave["latitude"]
