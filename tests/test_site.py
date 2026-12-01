"""The built web app, link previews, search engine files, and Add to Home Screen."""

import json
import re

from fastapi.testclient import TestClient

from app.main import app


def test_landing_page_is_served() -> None:
    response = TestClient(app).get("/")
    assert response.status_code == 200
    assert 'id="root"' in response.text


def test_page_has_link_preview_tags() -> None:
    html = TestClient(app).get("/").text
    assert 'property="og:image" content="https://lahaveferry.ca/og-image.png"' in html
    assert 'rel="manifest" href="/manifest.webmanifest"' in html
    assert 'rel="apple-touch-icon"' in html


def test_home_screen_files_are_served() -> None:
    client = TestClient(app)
    manifest = client.get("/manifest.webmanifest")
    assert manifest.headers["content-type"].startswith("application/manifest+json")
    for icon in manifest.json()["icons"]:
        assert client.get(icon["src"]).status_code == 200
    assert client.get("/favicon.ico").status_code == 200
    for path in ("/og-image.png", "/apple-touch-icon.png", "/favicon-32.png", "/favicon-96.png", "/badge-96.png"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/png"


def test_robots_and_sitemap_are_real_files() -> None:
    client = TestClient(app)
    robots = client.get("/robots.txt")
    assert robots.headers["content-type"].startswith("text/plain")
    assert "Sitemap: https://lahaveferry.ca/sitemap.xml" in robots.text
    sitemap = client.get("/sitemap.xml")
    assert "xml" in sitemap.headers["content-type"]
    assert "<loc>https://lahaveferry.ca/</loc>" in sitemap.text


def test_page_has_text_before_javascript_runs() -> None:
    html = TestClient(app).get("/").text
    assert "<h1" in html and "LaHave Ferry" in html
    assert "leaves LaHave on the hour and half hour" in html


def test_unknown_pages_are_404_and_admin_is_not_indexed() -> None:
    client = TestClient(app)
    assert client.get("/no-such-page").status_code == 404
    admin_page = client.get("/admin")
    assert admin_page.status_code == 200
    assert admin_page.headers["x-robots-tag"] == "noindex"


def test_service_worker_is_never_cached() -> None:
    response = TestClient(app).get("/sw.js")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-cache"


def test_google_gets_its_own_square_thumbnail() -> None:
    client = TestClient(app)
    html = client.get("/").text
    data = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
    assert data["primaryImageOfPage"]["url"] == "https://lahaveferry.ca/google-thumb.png"
    assert 'property="og:image" content="https://lahaveferry.ca/og-image.png"' in html
    response = client.get("/google-thumb.png")
    assert response.status_code == 200 and response.headers["content-type"] == "image/png"


def test_head_requests_work_for_uptime_monitors() -> None:
    client = TestClient(app)
    for path in ("/", "/admin", "/robots.txt"):
        response = client.head(path)
        assert response.status_code == 200, path
        assert response.content == b""
    assert client.head("/no-such-page").status_code == 404


def test_manifest_has_what_add_to_home_screen_needs() -> None:
    manifest = TestClient(app).get("/manifest.webmanifest").json()
    assert manifest["name"] == "LaHave Ferry"
    assert manifest["start_url"] == "/" and manifest["display"] == "standalone"
    sizes = {icon["sizes"] for icon in manifest["icons"]}
    assert {"192x192", "512x512"} <= sizes
    assert any(icon.get("purpose") == "maskable" for icon in manifest["icons"])


def test_sitemap_is_valid_xml_listing_the_home_page() -> None:
    import xml.etree.ElementTree as ET

    root = ET.fromstring(TestClient(app).get("/sitemap.xml").text)
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    assert [loc.text for loc in root.findall("s:url/s:loc", ns)] == ["https://lahaveferry.ca/"]


def test_robots_keeps_crawlers_out_of_admin_and_api() -> None:
    robots = TestClient(app).get("/robots.txt").text
    assert "Disallow: /admin" in robots and "Disallow: /api/" in robots


def test_page_describes_itself_for_search_results() -> None:
    html = TestClient(app).get("/").text
    assert "<title>LaHave Ferry: status, schedule, and next departure</title>" in html
    assert re.search(r'name="description"\s+content="Is the LaHave Ferry running\?', html)
    assert '<link rel="canonical" href="https://lahaveferry.ca/" />' in html
