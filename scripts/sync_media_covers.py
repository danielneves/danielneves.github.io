#!/usr/bin/env python3
"""Download game cover art into this repository so the archive never hotlinks images."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "media" / "assets" / "covers" / "manifest.json"
COVER_DIR = MANIFEST.parent
MAX_BYTES = 12 * 1024 * 1024
USER_AGENT = "DanielMediaArchive/1.0 (+https://danielneves.com/media/)"


def valid_image(data: bytes) -> bool:
    return (
        data.startswith(b"\xff\xd8\xff")
        or data.startswith(b"\x89PNG\r\n\x1a\n")
        or (data.startswith(b"RIFF") and data[8:12] == b"WEBP")
        or data.startswith(b"GIF87a")
        or data.startswith(b"GIF89a")
    )


def download(item: dict) -> None:
    filename = item["file"]
    destination = COVER_DIR / filename
    if destination.exists() and destination.stat().st_size > 0:
        print(f"Already stored: {filename}")
        return

    request = urllib.request.Request(item["url"], headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        content_type = response.headers.get("Content-Type", "").split(";")[0].lower()
        data = response.read(MAX_BYTES + 1)

    if len(data) > MAX_BYTES:
        raise ValueError(f"{filename}: image exceeds {MAX_BYTES} bytes")
    if not valid_image(data):
        raise ValueError(f"{filename}: downloaded content is not an image ({content_type})")

    COVER_DIR.mkdir(parents=True, exist_ok=True)
    fd, temp_path = tempfile.mkstemp(prefix=filename + ".", suffix=".tmp", dir=COVER_DIR)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(temp_path, destination)
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
    print(f"Saved {filename}: {len(data)} bytes ({content_type})")


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for item in manifest["covers"]:
        download(item)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"Cover asset sync failed: {error}", file=sys.stderr)
        raise
