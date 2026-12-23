#!/usr/bin/env python3
"""Incrementally sync the public Letterboxd diary RSS feed into the media archive."""
from __future__ import annotations

import base64
import gzip
import html
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "media"
USERNAME = os.environ.get("LETTERBOXD_USERNAME", "danielneves")
FEED_URL = os.environ.get("LETTERBOXD_RSS_URL", f"https://letterboxd.com/{USERNAME}/rss/")
LB_NS = "{https://letterboxd.com}"


class DescriptionText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        value = " ".join(data.split())
        if value:
            self.parts.append(value)


def clean_review(description: str) -> str:
    parser = DescriptionText()
    parser.feed(description or "")
    parts = [p for p in parser.parts if not p.lower().startswith("watched on ")]
    parts = [p for p in parts if p.lower() != "this review may contain spoilers."]
    return "\n".join(parts).strip()


def child_text(item: ET.Element, tag: str, namespace: str = LB_NS) -> str:
    node = item.find(namespace + tag)
    return (node.text or "").strip() if node is not None else ""


def parse_feed(xml_text: str) -> list[dict]:
    root = ET.fromstring(xml_text)
    channel = root.find("channel")
    if channel is None:
        raise ValueError("Letterboxd RSS is missing its channel element.")

    entries = []
    for item in channel.findall("item"):
        guid = (item.findtext("guid") or "").strip()
        if not (guid.startswith("letterboxd-watch-") or guid.startswith("letterboxd-review-")):
            continue

        title = child_text(item, "filmTitle")
        watched = child_text(item, "watchedDate")
        link = (item.findtext("link") or "").strip()
        if not title or not watched or not link:
            continue
        # Reject malformed dates instead of publishing partial records.
        date.fromisoformat(watched)

        year_text = child_text(item, "filmYear")
        rating_text = child_text(item, "memberRating")
        entries.append({
            "guid": guid,
            "title": title,
            "release_year": int(year_text) if year_text.isdigit() else None,
            "watched_at": watched,
            "rating": float(rating_text) if rating_text else None,
            "comment": clean_review(item.findtext("description") or ""),
            "rewatch": child_text(item, "rewatch").lower() == "yes",
            "url": link,
        })
    return entries


def compact_row(entry: dict) -> list:
    # Keep the historical compact schema; append URL and GUID for reliable new-entry identity.
    slug = entry["guid"]
    return [
        slug, entry["title"], entry["release_year"], entry["watched_at"].replace("-", "."),
        entry["rating"], entry["comment"], 1 if entry["rewatch"] else 0,
        entry["url"], entry["guid"],
    ]


def row_identity(row: list) -> tuple:
    slug, title, release_year, watched, rating, comment, rewatch = row[:7]
    normalized = re.sub(r"[^a-z0-9]+", " ", str(title).lower()).strip()
    return normalized, str(watched).replace(".", "-")


def main() -> int:
    current_year = date.today().year
    archive_path = MEDIA / f"letterboxd-{current_year}.json"
    request = urllib.request.Request(
        FEED_URL,
        headers={"User-Agent": "DanielMediaArchive/1.0 (+https://danielneves.com/media/)"},
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        if response.status != 200:
            raise RuntimeError(f"Letterboxd RSS returned HTTP {response.status}")
        xml_text = response.read().decode("utf-8")

    feed_entries = parse_feed(xml_text)
    if not feed_entries:
        raise RuntimeError("The Letterboxd RSS feed contained no diary entries; refusing to overwrite the archive.")

    existing = []
    if archive_path.exists():
        existing = json.loads(archive_path.read_text(encoding="utf-8"))
        if not isinstance(existing, list):
            raise ValueError(f"{archive_path} must contain the compact diary array.")

    by_identity = {row_identity(row): row for row in existing}
    added = 0
    ignored_other_years = 0
    for entry in feed_entries:
        watched_year = int(entry["watched_at"][:4])
        if watched_year != current_year:
            ignored_other_years += 1
            continue
        row = compact_row(entry)
        identity = row_identity(row)
        previous = by_identity.get(identity)
        if previous is None:
            by_identity[identity] = row
            added += 1
        else:
            # Refresh metadata for entries already in the archive without losing existing records.
            by_identity[identity] = row

    merged = sorted(by_identity.values(), key=lambda row: str(row[3]), reverse=True)
    archive_path.write_text(
        json.dumps(merged, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )

    # Keep the compressed source in sync because the cover workflow expands it on every run.
    if current_year == 2026:
        compressed = gzip.compress(
            json.dumps(merged, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
            mtime=0,
        )
        encoded = base64.b64encode(compressed).decode("ascii")
        (MEDIA / "letterboxd-2026.json.gz.b64").write_text(encoded + "\n", encoding="ascii")

    print(
        f"Letterboxd sync complete: {len(feed_entries)} diary items in RSS; "
        f"{added} new entries for {current_year}; {len(merged)} total in archive."
    )
    if ignored_other_years:
        print(f"Note: {ignored_other_years} backfilled diary entries from other viewing years were not imported.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"Letterboxd sync failed: {error}", file=sys.stderr)
        raise
