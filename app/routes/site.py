"""Serves the built web app from frontend/dist.

Only real pages get the app: "/" and "/admin". Any other path is a file from the
build or a 404, so search engines do not see made-up addresses as copies of the
home page. GET and HEAD both work, because uptime monitors often send HEAD.
"""

from __future__ import annotations

import mimetypes
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter()

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
# index.html names the current hashed bundles, so browsers must check it on every load.
NO_CACHE = {"Cache-Control": "no-cache"}
# Python does not know this type, and browsers expect it for the home screen manifest.
mimetypes.add_type("application/manifest+json", ".webmanifest")


def _index() -> Path:
    index_file = FRONTEND_DIST / "index.html"
    if not index_file.is_file():
        raise HTTPException(
            status_code=503,
            detail="The web app has not been built. From the frontend directory, run npm install and npm run build.",
        )
    return index_file


def _built_file(path: str) -> Path | None:
    if not path or path.startswith("api/"):
        return None
    root = FRONTEND_DIST.resolve()
    candidate = (root / path).resolve()
    if candidate != root and root not in candidate.parents:
        return None
    return candidate if candidate.is_file() else None


@router.api_route("/", methods=["GET", "HEAD"])
def index() -> FileResponse:
    return FileResponse(_index(), headers=NO_CACHE)


@router.api_route("/{full_path:path}", methods=["GET", "HEAD"])
def frontend(full_path: str) -> FileResponse:
    found = _built_file(full_path)
    if found is not None:
        # Browsers must always fetch the newest service worker.
        return FileResponse(found, headers=NO_CACHE if full_path == "sw.js" else None)
    if full_path.rstrip("/") == "admin":
        return FileResponse(_index(), headers={**NO_CACHE, "X-Robots-Tag": "noindex"})
    raise HTTPException(status_code=404, detail="Not found")
