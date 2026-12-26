#!/usr/bin/env python3
"""Collect Last.fm recent-track RSS and build durable monthly album charts."""
from __future__ import annotations

import calendar
import datetime as dt
import html
import hashlib
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "media" / "lastfm"
COVER_DIR = ROOT / "media" / "assets" / "covers" / "lastfm"
MAX_COVER_BYTES = 8 * 1024 * 1024
STATE = DATA / "plays.json"
INDEX = DATA / "index.json"
USERNAME = os.environ.get("LASTFM_USERNAME", "danielnbl")
API_KEY = os.environ.get("LASTFM_API_KEY", "").strip()
BACKFILL_2026 = os.environ.get("LASTFM_BACKFILL_2026", "0").strip().lower() in {"1", "true", "yes"}
API_URL = "https://ws.audioscrobbler.com/2.0/"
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


def persist_cover(url, play_id):
    """Save RSS artwork locally; never keep a remote hotlink in archive JSON."""
    if not url:
        return ""
    if url.startswith("./assets/covers/"):
        return url
    if not url.startswith(("https://", "http://")):
        return ""

    digest = hashlib.sha256(play_id.encode("utf-8")).hexdigest()[:20]
    request = urllib.request.Request(url, headers={"User-Agent": "DanielMediaArchive/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            content_type = response.headers.get("Content-Type", "").split(";")[0].lower()
            data = response.read(MAX_COVER_BYTES + 1)
        if not data or len(data) > MAX_COVER_BYTES:
            raise ValueError("image is empty or exceeds 8 MB")
        if data.startswith(b"\xff\xd8\xff"):
            extension = ".jpg"
        elif data.startswith(b"\x89PNG\r\n\x1a\n"):
            extension = ".png"
        elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
            extension = ".webp"
        else:
            raise ValueError(f"unsupported image payload ({content_type})")

        COVER_DIR.mkdir(parents=True, exist_ok=True)
        destination = COVER_DIR / f"{digest}{extension}"
        if not destination.exists():
            destination.write_bytes(data)
        return f"./assets/covers/lastfm/{destination.name}"
    except Exception as error:
        print(f"WARNING: could not save Last.fm artwork for {play_id}: {error}")
        return ""


def lastfm_api(method, **params):
    """Call a public Last.fm API method using the configured application key."""
    if not API_KEY:
        return None
    query = {"method": method, "user": USERNAME, "api_key": API_KEY, "format": "json"}
    query.update({key: value for key, value in params.items() if value is not None})
    request = urllib.request.Request(
        f"{API_URL}?{urlencode(query)}",
        headers={"User-Agent": "DanielMediaArchive/1.0 (+https://danielneves.com/media/)"},
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if "error" in payload:
        raise RuntimeError(f"Last.fm API error {payload.get('error')}: {payload.get('message')}")
    return payload


def album_image_url(artist, album):
    """Look up canonical album artwork when the chart response has no image."""
    try:
        payload = lastfm_api("album.getInfo", artist=artist, album=album, autocorrect=1)
        image_nodes = (payload or {}).get("album", {}).get("image", [])
        if isinstance(image_nodes, dict):
            image_nodes = [image_nodes]
        for image_node in reversed(image_nodes):
            url = image_node.get("#text") or image_node.get("url") or ""
            if url.startswith(("https://", "http://")):
                return url
    except Exception as error:
        print(f"WARNING: could not retrieve artwork for {artist} — {album}: {error}")
    return ""


def monthly_api_chart(year, month, existing_plays):
    """Fetch a full calendar-month album chart from Last.fm, then retain its top three."""
    first_day = dt.datetime(year, month, 1, 0, 0, 0, tzinfo=TZ)
    last_day_number = calendar.monthrange(year, month)[1]
    last_day = dt.datetime(year, month, last_day_number, 23, 59, 59, tzinfo=TZ)
    try:
        payload = lastfm_api(
            "user.getWeeklyAlbumChart",
            **{"from": int(first_day.timestamp()), "to": int(last_day.timestamp()), "limit": 1000},
        )
    except Exception as error:
        print(f"WARNING: Last.fm monthly chart {year}-{month:02d} could not be fetched: {error}")
        return None
    if payload is None:
        return None

    chart = payload.get("weeklyalbumchart", {})
    raw_albums = chart.get("album", [])
    if isinstance(raw_albums, dict):
        raw_albums = [raw_albums]

    cover_lookup = {
        (play["artist"].casefold(), play["album"].casefold()): play.get("image", "")
        for play in existing_plays
    }
    albums = {}
    for raw in raw_albums:
        artist_value = raw.get("artist", "")
        if isinstance(artist_value, dict):
            artist = clean(artist_value.get("name") or artist_value.get("#text") or "")
        else:
            artist = clean(artist_value)
        name = clean(raw.get("name", ""))
        if not artist or not name:
            continue
        key = (artist.casefold(), name.casefold())
        count = int(raw.get("playcount", 0) or 0)
        item = albums.setdefault(key, {
            "artist": artist, "name": name, "play_count": 0,
            "url": raw.get("url", ""), "image": "",
        })
        item["play_count"] += count
        image_nodes = raw.get("image", [])
        if isinstance(image_nodes, dict):
            image_nodes = [image_nodes]
        for image_node in reversed(image_nodes):
            candidate = image_node.get("#text") or image_node.get("url") or ""
            if candidate.startswith(("https://", "http://")):
                item["image"] = candidate
                break
        if not item["image"]:
            item["image"] = cover_lookup.get(key, "")

    ranking = sorted(
        albums.values(),
        key=lambda album: (-album["play_count"], album["artist"].casefold(), album["name"].casefold()),
    )
    if not ranking:
        return None

    ranking = ranking[:3]
    for rank, album in enumerate(ranking, 1):
        album["rank"] = rank
        image_url = album["image"] or album_image_url(album["artist"], album["name"])
        album["image"] = persist_cover(image_url, f"monthly-api|{year}-{month:02d}|{album['artist']}|{album['name']}")
    month_key = f"{year}-{month:02d}"
    return {
        "username": USERNAME,
        "year": year,
        "month": month,
        "timezone": "America/Fortaleza",
        "generated_at": local_now().isoformat(),
        "period": {"from": f"{month_key}-01", "to": f"{month_key}-{last_day_number:02d}"},
        "source": "https://www.last.fm/api/show/user.getWeeklyAlbumChart",
        "source_note": "Gráfico mensal oficial do Last.fm consultado por intervalo de datas; Top 3 ordenado pela quantidade de audições.",
        "tracked_plays": sum(album["play_count"] for album in albums.values()),
        "albums": ranking,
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
    # Migrate old RSS image URLs into repository-local cover files.
    for play in state["plays"]:
        play["image"] = persist_cover(play.get("image", ""), play["id"])

    known = {play["id"] for play in state["plays"]}
    added = 0
    for item in items:
        item["image"] = persist_cover(item.get("image", ""), item["id"])
        if item["id"] not in known:
            state["plays"].append(item)
            known.add(item["id"])
            added += 1

    state["plays"].sort(key=lambda play: play["played_at"])
    DATA.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    now = local_now()
    current_month = now.strftime("%Y-%m")
    by_month = defaultdict(list)
    first_seen = {}
    for play in state["plays"]:
        album_key = (play["artist"].casefold(), play["album"].casefold())
        first_seen.setdefault(album_key, play["played_at"])
        moment = dt.datetime.fromisoformat(play["played_at"]).astimezone(TZ)
        by_month[moment.strftime("%Y-%m")].append(play)

    # Update the active month only. A closed month is immutable once its JSON exists.
    index = []
    for month_key, plays in sorted(by_month.items()):
        filename = f"{month_key}.json"
        snapshot_path = DATA / filename
        if snapshot_path.exists():
            existing = load_json(snapshot_path, {})
            # A complete backup snapshot is authoritative, including the open month.
            # Keep it static until a newer backup is explicitly imported.
            if month_key != current_month or existing.get("source") == "Last.fm listening-history backup":
                index.append({
                    "month": month_key,
                    "file": filename,
                    "tracked_plays": existing.get("tracked_plays", 0),
                    "album_count": len(existing.get("albums", [])),
                })
                continue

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
        ranking = sorted(
            albums.values(),
            key=lambda album: (-album["play_count"], album["artist"].casefold(), album["name"].casefold())
        )[:3]
        for rank, album in enumerate(ranking, 1):
            album["rank"] = rank
            album["is_new_discovery"] = first_seen[(album["artist"].casefold(), album["name"].casefold())][:7] == month_key
        year, month = map(int, month_key.split("-"))
        snapshot = {
            "username": USERNAME,
            "year": year,
            "month": month,
            "timezone": "America/Fortaleza",
            "generated_at": now.isoformat(),
            "period": {"from": f"{month_key}-01", "to": f"{month_key}-{calendar.monthrange(year, month)[1]:02d}"},
            "source": FEED_URL,
            "source_note": "Snapshot do mês vigente, calculado a partir das audições capturadas no arquivo local. Ao fechar o mês, o JSON torna-se estático.",
            "tracked_plays": len(plays),
            "albums": ranking,
        }
        snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Optional one-time backfill. Existing closed months are never fetched or overwritten again.
    if BACKFILL_2026:
        if not API_KEY:
            print("BACKFILL_2026 requested but LASTFM_API_KEY is missing; no historical charts were fetched.")
        else:
            print("Backfilling missing 2026 monthly charts from Last.fm API. Existing closed-month files are immutable.")
            for month_number in range(1, 13):
                month_key = f"2026-{month_number:02d}"
                snapshot_path = DATA / f"{month_key}.json"
                if month_key != current_month and snapshot_path.exists():
                    existing = load_json(snapshot_path, {})
                    source = existing.get("source", "")
                    # Replace only a partial RSS snapshot; keep backup/API snapshots immutable.
                    if source not in (FEED_URL, "https://www.last.fm/api/show/user.getWeeklyAlbumChart"):
                        print(f"Skipping archived month {month_key}: local backup/API snapshot already exists.")
                        continue
                    print(f"Replacing partial RSS snapshot for {month_key} with the official API chart.")
                monthly = monthly_api_chart(2026, month_number, state["plays"])
                if not monthly:
                    continue
                snapshot_path.write_text(
                    json.dumps(monthly, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )

    # Index every local month file, including static imports from a future backup.
    index = []
    for snapshot_path in sorted(DATA.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].json")):
        month_key = snapshot_path.stem
        snapshot = load_json(snapshot_path, {})
        index.append({
            "month": month_key,
            "file": snapshot_path.name,
            "tracked_plays": snapshot.get("tracked_plays", 0),
            "album_count": len(snapshot.get("albums", [])),
        })

    window_start = now - dt.timedelta(days=60)
    top_artist = None
    artist_chart = None

    # Prefer Last.fm's date-bounded artist chart so the full 60-day period is represented.
    try:
        payload = lastfm_api(
            "user.getWeeklyArtistChart",
            **{"from": int(window_start.timestamp()), "to": int(now.timestamp()), "limit": 1000},
        )
        if payload is not None:
            chart = payload.get("weeklyartistchart", {})
            raw_artists = chart.get("artist", [])
            if isinstance(raw_artists, dict):
                raw_artists = [raw_artists]
            artist_counts = []
            for raw in raw_artists:
                name = clean(raw.get("name") or raw.get("#text") or "")
                count = int(raw.get("playcount", 0) or 0)
                if name and count:
                    artist_counts.append({"name": name, "play_count": count})
            if artist_counts:
                top_artist = sorted(
                    artist_counts,
                    key=lambda artist: (-artist["play_count"], artist["name"].casefold())
                )[0]
                top_artist.update({
                    "from": window_start.isoformat(),
                    "to": now.isoformat(),
                    "window_days": 60,
                    "complete": True,
                    "source_note": "Last.fm artist chart queried for the exact rolling 60-day interval."
                })
                artist_chart = "lastfm_api"
    except Exception as error:
        print(f"WARNING: Last.fm 60-day artist chart could not be fetched: {error}")

    # Without API access, use only the locally captured plays and disclose incomplete coverage.
    if top_artist is None:
        artist_counts = {}
        dated_plays = []
        for play in state["plays"]:
            played_at = dt.datetime.fromisoformat(play["played_at"]).astimezone(TZ)
            if window_start <= played_at <= now:
                dated_plays.append(played_at)
                artist_key = play["artist"].casefold()
                artist_counts.setdefault(artist_key, {"name": play["artist"], "play_count": 0})
                artist_counts[artist_key]["play_count"] += 1

        if artist_counts:
            top_artist = sorted(
                artist_counts.values(),
                key=lambda artist: (-artist["play_count"], artist["name"].casefold())
            )[0]
            coverage_start = min(dated_plays)
            coverage_days = max(0, (now - coverage_start).days)
            top_artist.update({
                "from": window_start.isoformat(),
                "to": now.isoformat(),
                "window_days": 60,
                "coverage_from": coverage_start.isoformat(),
                "coverage_days": coverage_days,
                "complete": coverage_days >= 60,
                "source_note": "Calculated from the local archive; coverage may not span the full 60-day window."
            })

    INDEX.write_text(json.dumps({
        "username": USERNAME,
        "updated_at": now.isoformat(),
        "last_60d_artist": top_artist,
        "artist_chart_source": artist_chart or "local_archive",
        "months": index
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Feed items parsed: {len(items)}; new plays: {added}; total stored: {len(state['plays'])}")
    print(f"Active month updated: {current_month}; archived months kept static: {len(index) - (1 if current_month in [i['month'] for i in index] else 0)}")
    if top_artist:
        print(f"Top artist in tracked 15-day window: {top_artist['name']} ({top_artist['play_count']} plays)")


if __name__ == "__main__":
    main()
