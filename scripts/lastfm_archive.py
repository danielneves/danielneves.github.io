#!/usr/bin/env python3
"""Collect Last.fm recent-track RSS and build durable monthly album charts."""
from __future__ import annotations

import calendar
import datetime as dt
import html
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "media" / "lastfm"
STATE = DATA / "plays.json"
INDEX = DATA / "index.json"
USERNAME = os.environ.get("LASTFM_USERNAME", "danielnbl")
FEED_URL = f"https://lfm.xiffy.nl/{USERNAME}"
TZ = ZoneInfo("America/Fortaleza")


def local_now():
    return dt.datetime.now(TZ)


def clean(value):
    return re.sub(r"\s+", " ", html.unescape(value or "")).strip()


def child_text(node, names):
    wanted = {name.lower() for name in names}
    for child in node.iter():
        tag = child.tag.rsplit("}", 1)[-1].lower()
        if tag in wanted and child.text:
            return clean(child.text)
    return ""


def parse_date(value):
    if not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = dt.datetime.strptime(value, "%a, %d %b %Y %H:%M:%S %z")
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(TZ)


def parse_item(item):
    title = child_text(item, ["title"])
    description = child_text(item, ["description", "encoded", "summary"])
    artist = child_text(item, ["artist", "creator"])
    album = child_text(item, ["album"])
    track = child_text(item, ["track"])
    if not track:
        track = title
    if not artist:
        artist = child_text(item, ["author"])
    if not album:
        match = re.search(r"(?:album|from)\s*[:：]\s*[“\"']?([^<|\\n]+)", description, re.I)
        if match:
            album = clean(re.sub(r"<[^>]+>", "", match.group(1))).strip("”\"' ")
    if not artist and " – " in title:
        artist, track = [clean(part) for part in title.split(" – ", 1)]
    elif not artist and " - " in title:
        artist, track = [clean(part) for part in title.split(" - ", 1)]
    guid = child_text(item, ["guid"]) or child_text(item, ["link"])
    link = child_text(item, ["link"])
    date = parse_date(child_text(item, ["pubdate", "date", "published"]))
    image = ""
    for node in item.iter():
        if node.tag.rsplit("}", 1)[-1].lower() == "enclosure":
            image = node.attrib.get("url", "")
            if image:
                break
    if not image:
        match = re.search(r'<img[^>]+src=["\']([^"\']+)', description, re.I)
        if match:
            image = html.unescape(match.group(1))
    if not date or not artist or not album:
        return None
    key = f"{date.isoformat()}|{guid or (artist + chr(124) + track)}"
    return {
        "id": key,
        "played_at": date.isoformat(),
        "artist": artist,
        "track": track,
        "album": album,
        "url": link,
        "image": image,
    }


def load_json(path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def main():
    request = urllib.request.Request(FEED_URL, headers={"User-Agent": "DanielMediaArchive/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        xml_data = response.read()
    root = ET.fromstring(xml_data)
    items = [parsed for node in root.iter() if node.tag.rsplit("}", 1)[-1].lower() == "item"
             if (parsed := parse_item(node))]
    # The upstream service uses Last.fm's default page size (50 recent tracks).
    # Warn when a weekly window may have more tracks than one response can show.
    if len(items) >= 50:
        oldest = min(dt.datetime.fromisoformat(item["played_at"]) for item in items)
        if oldest >= local_now() - dt.timedelta(days=7):
            print("WARNING: 50+ plays returned and the oldest is within 7 days; weekly counts may be truncated.")

    state = load_json(STATE, {"username": USERNAME, "timezone": "America/Fortaleza", "plays": []})
    known = {play["id"] for play in state["plays"]}
    added = 0
    for item in items:
        if item["id"] not in known:
            state["plays"].append(item)
            known.add(item["id"])
            added += 1

    state["plays"].sort(key=lambda play: play["played_at"])
    DATA.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    by_month = defaultdict(list)
    first_seen = {}
    for play in state["plays"]:
        album_key = (play["artist"].casefold(), play["album"].casefold())
        first_seen.setdefault(album_key, play["played_at"])
        moment = dt.datetime.fromisoformat(play["played_at"]).astimezone(TZ)
        by_month[moment.strftime("%Y-%m")].append(play)

    index = []
    for month_key, plays in sorted(by_month.items()):
        albums = {}
        for play in plays:
            key = (play["artist"].casefold(), play["album"].casefold())
            if key not in albums:
                albums[key] = {
                    "artist": play["artist"], "name": play["album"], "play_count": 0,
                    "image": play.get("image", ""), "url": play.get("url", ""),
                    "first_played_at": first_seen[key],
                }
            album = albums[key]
            album["play_count"] += 1
            if not album["image"] and play.get("image"):
                album["image"] = play["image"]
            if play["played_at"] < album["first_played_at"]:
                album["first_played_at"] = play["played_at"]
        ranking = sorted(albums.values(), key=lambda album: (-album["play_count"], album["artist"].casefold(), album["name"].casefold()))[:5]
        for rank, album in enumerate(ranking, 1):
            album["rank"] = rank
            album["is_new_discovery"] = first_seen[(album["artist"].casefold(), album["name"].casefold())][:7] == month_key
        year, month = map(int, month_key.split("-"))
        snapshot = {
            "username": USERNAME,
            "year": year,
            "month": month,
            "timezone": "America/Fortaleza",
            "generated_at": local_now().isoformat(),
            "period": {"from": f"{month_key}-01", "to": f"{month_key}-{calendar.monthrange(year, month)[1]:02d}"},
            "source": FEED_URL,
            "source_note": "Coleta incremental do RSS; somente audições capturadas pelo monitoramento entram na contagem.",
            "tracked_plays": len(plays),
            "albums": ranking,
        }
        filename = f"{month_key}.json"
        (DATA / filename).write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        index.append({"month": month_key, "file": filename, "tracked_plays": len(plays), "album_count": len(ranking)})

    INDEX.write_text(json.dumps({"username": USERNAME, "updated_at": local_now().isoformat(), "months": index}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Feed items parsed: {len(items)}; new plays: {added}; total stored: {len(state['plays'])}")


if __name__ == "__main__":
    main()
