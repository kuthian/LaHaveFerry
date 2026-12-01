"""Fixtures every test gets: an empty data folder, a recorded push sender, and a built site."""

import shutil
from pathlib import Path

import httpx
import pytest
from pywebpush import WebPushException

from app import push
from app.routes import site
from app.routes.admin import login_cooldown
from app.routes.alerts import subscribe_cooldown

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("LAHAVEFERRY_DATA_DIR", str(tmp_path))
    login_cooldown.clear()
    subscribe_cooldown.clear()


@pytest.fixture(autouse=True)
def pushes(monkeypatch):
    """Records every push instead of sending it. Set ``fail[endpoint] = status`` to make one fail."""
    sent: list[dict] = []
    fail: dict[str, int] = {}

    def fake_webpush(subscription_info, data, **kwargs):
        endpoint = subscription_info["endpoint"]
        if endpoint in fail:
            raise WebPushException("failed", response=httpx.Response(fail[endpoint]))
        sent.append({"endpoint": endpoint, "data": data, **kwargs})

    monkeypatch.setattr(push, "webpush", fake_webpush)
    sent_log = type("Pushes", (), {"sent": sent, "fail": fail})
    return sent_log


@pytest.fixture(autouse=True)
def built_site(tmp_path_factory, monkeypatch):
    """The web app as the server sees it after a build: index.html plus the public files.

    Built from the sources, so the tests never depend on an earlier npm run build."""
    dist = tmp_path_factory.mktemp("dist")
    shutil.copytree(FRONTEND / "public", dist, dirs_exist_ok=True)
    shutil.copy(FRONTEND / "index.html", dist / "index.html")
    monkeypatch.setattr(site, "FRONTEND_DIST", dist)
    return dist
