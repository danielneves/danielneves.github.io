#!/usr/bin/env python3
"""Expand the two gzip/base64 Letterboxd imports to plain JSON for browsers."""
from __future__ import annotations

import base64
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "media"
ARCHIVES = (
    ("letterboxd-2026.json.gz.b64", "letterboxd-2026.json"),
    (None, "letterboxd-2012-2019.json"),
)


def main() -> None:
    for compressed_name, plain_name in ARCHIVES:
        output = MEDIA / plain_name
        if compressed_name is None:
            parts_dir = MEDIA / "letterboxd-2012-2019.parts"
            parts = sorted(parts_dir.glob("part*.txt"))
            if len(parts) != 6:
                raise ValueError(f"Expected 6 verified archive parts in {parts_dir}, found {len(parts)}.")
            encoded = "".join(part.read_text(encoding="ascii").strip() for part in parts)
        else:
            compressed = MEDIA / compressed_name
            encoded = compressed.read_text(encoding="ascii").strip()
        # Base64 exports sometimes omit the final padding characters.
        encoded += "=" * (-len(encoded) % 4)
        raw = gzip.decompress(base64.b64decode(encoded, validate=True))
        data = json.loads(raw.decode("utf-8"))

        if plain_name == "letterboxd-2026.json":
            if not isinstance(data, list):
                raise ValueError("The 2026 archive must contain a compact array of diary rows.")
            count = len(data)
        else:
            archives = data.get("archives") if isinstance(data, dict) else None
            if not isinstance(archives, list):
                raise ValueError("The 2012–2019 archive must contain an 'archives' array.")
            count = sum(len(year.get("entries", [])) for year in archives)

        output.write_text(
            json.dumps(data, ensure_ascii=False, separators=(",", ":")) + chr(10),
            encoding="utf-8",
        )
        print(f"Prepared {plain_name}: {count} diary records, {output.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
