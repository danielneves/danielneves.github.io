#!/usr/bin/env python3
"""Expand the current compressed Letterboxd import to plain JSON for browsers."""
from __future__ import annotations

import base64
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "media"
ARCHIVES = (
    ("letterboxd-2026.json.gz.b64", "letterboxd-2026.json"),
)


def main() -> None:
    for compressed_name, plain_name in ARCHIVES:
        compressed = MEDIA / compressed_name
        output = MEDIA / plain_name
        encoded = compressed.read_text(encoding="ascii").strip()
        padded = encoded + ("=" * (-len(encoded) % 4))
        raw = gzip.decompress(base64.b64decode(padded, validate=True))
        data = json.loads(raw.decode("utf-8"))

        if not isinstance(data, list):
            raise ValueError("The 2026 archive must contain a compact array of diary rows.")
        count = len(data)

        output.write_text(
            json.dumps(data, ensure_ascii=False, separators=(",", ":")) + chr(10),
            encoding="utf-8",
        )
        print(f"Prepared {plain_name}: {count} diary records, {output.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
