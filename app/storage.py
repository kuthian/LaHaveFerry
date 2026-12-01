"""JSON files in the data directory.

Everything the app keeps lives in one directory: `data/` next to the code, or
LAHAVEFERRY_DATA_DIR when that is set. It is gitignored, so deploys leave it alone.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any

# Held while reading and rewriting a file, so two requests cannot interleave.
LOCK = threading.RLock()


def data_dir() -> Path:
    override = os.environ.get("LAHAVEFERRY_DATA_DIR", "").strip()
    if override:
        return Path(override)
    return Path(__file__).resolve().parent.parent / "data"


def read_json(name: str, default: Any) -> Any:
    path = data_dir() / name
    if not path.is_file():
        return default
    text = path.read_text()
    return json.loads(text) if text.strip() else default


def write_json(name: str, value: Any) -> None:
    path = data_dir() / name
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, indent=2))
    tmp.replace(path)
