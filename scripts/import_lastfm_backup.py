#!/usr/bin/env python3
"""Import a Last.fm backup (CSV, JSON or SQLite) into the local 2026 archive.

The importer is intentionally offline: it does not call Last.fm's API. It normalizes
scrobbles from the supplied backup, merges them into plays.json and creates the
monthly Top 3 snapshots once. It may replace a partial RSS snapshot with the complete
backup; after import, the weekly collector keeps closed months static.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sqlite3
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "media" / "lastfm"
STATE = DATA / "plays.json"
INDEX = DATA / "index.json"
TZ = ZoneInfo("America/Fortaleza")
YEAR = 2026


def text(value):
    if isinstance(value, dict):
        return str(value.get("name") or value.get("#text") or value.get("value") or "").strip()
    return str(value or "").strip()


def first(record, names):
    lowered = {str(k).casefold(): v for k, v in record.items()}
    for name in names:
        value = lowered.get(name.casefold())
        if value not in (None, ""):
            return value
    return None


def parse_time(value):
    if value is None:
        return None
    try:
        number = float(value)
        if number > 10_000_000_000:
            number /= 1000
        moment = dt.datetime.fromtimestamp(number, tz=dt.timezone.utc)
        return moment.astimezone(TZ)
    except (TypeError, ValueError, OverflowError, OSError):
        pass
    raw = str(value).strip()
    if not raw:
        return None
    try:
        moment = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%Y-%m-%d %H:%M:%S"):
            try:
                moment = dt.datetime.strptime(raw, fmt)
                break
            except ValueError:
                continue
        else:
            return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=dt.timezone.utc)
    return moment.astimezone(TZ)


def normalize_row(row):
    row = dict(row)
    artist = text(first(row, ("artist", "artist_name", "creator")))
    track = text(first(row, ("track", "track_name", "name", "title")))
    album = text(first(row, ("album", "album_name")))
    timestamp = first(row, ("uts_timestamp", "timestamp", "date", "datetime", "played_at", "datetime_utc", "time"))
    moment = parse_time(timestamp)
    if not artist or not track or not album or not moment or moment.year != YEAR:
        return None
    played_at = moment.isoformat()
    url = text(first(row, ("url", "track_url", "link")))
    identity = "|".join((played_at, artist.casefold(), track.casefold(), album.casefold()))
    return {
        "id": identity,
        "played_at": played_at,
        "artist": artist,
        "track": track,
        "album": album,
        "url": url,
        "image": "",
        "source": "LAST.FM BACKUP",
    }


def rows_from_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        yield from csv.DictReader(handle)


def rows_from_json(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        yield from data
        return
    if isinstance(data, dict):
        for key in ("scrobbles", "plays", "tracks", "recenttracks"):
            value = data.get(key)
            if isinstance(value, list):
                yield from value
                return
            if isinstance(value, dict):
                nested = value.get("track") or value.get("scrobble")
                if isinstance(nested, list):
                    yield from nested
                    return
        raise ValueError("JSON backup does not contain a recognizable scrobbles/plays/tracks array.")
    raise ValueError("Unsupported JSON backup structure.")


def rows_from_sqlite(path):
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        table = next((name for name in ("scrobbles", "plays", "tracks") if name in tables), None)
        if not table:
            raise ValueError(f"No scrobbles/plays/tracks table found. Tables: {tables}")
        cursor = connection.execute(f'SELECT * FROM "{table}"')
        columns = [col[0] for col in cursor.description]
        for values in cursor:
            yield dict(zip(columns, values))
    finally:
        connection.close()


def rows_from_backup(path):
    suffix = path.suffix.casefold()
    if suffix in (".sqlite", ".db", ".sqlite3"):
        yield from rows_from_sqlite(path)
    elif suffix == ".csv":
        yield from rows_from_csv(path)
    elif suffix in (".json", ".jsonl"):
        yield from rows_from_json(path)
    else:
        raise ValueError("Backup file must be CSV, JSON, SQLite (.db/.sqlite/.sqlite3).")


def month_snapshot(month_key, plays, now):
    albums = {}
    for play in plays:
        key = (play["artist"].casefold(), play["album"].casefold())
        if key not in albums:
            albums[key] = {
                "artist": play["artist"],
                "name": play["album"],
                "play_count": 0,
                "image": play.get("image", ""),
                "url": play.get("url", ""),
            }
        album = albums[key]
        album["play_count"] += 1
        if not album["image"] and play.get("image"):
            album["image"] = play["image"]
        if not album["url"] and play.get("url"):
            album["url"] = play["url"]

    ranking = sorted(
        albums.values(),
        key=lambda album: (-album["play_count"], album["artist"].casefold(), album["name"].casefold()),
    )[:3]
    for rank, album in enumerate(ranking, 1):
        album["rank"] = rank

    year, month = map(int, month_key.split("-"))
    return {
        "username": "danielnbl",
        "year": year,
        "month": month,
        "timezone": "America/Fortaleza",
        "generated_at": now.isoformat(),
        "period": {
            "from": f"{month_key}-01",
            "to": f"{month_key}-{__import__('calendar').monthrange(year, month)[1]:02d}",
        },
        "source": "Last.fm listening-history backup",
        "source_note": "Snapshot calculated from the imported scrobble backup and stored locally. Closed months remain static.",
        "tracked_plays": len(plays),
        "albums": ranking,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("backup", help="Last.fm scrobble backup: CSV, JSON or SQLite")
    args = parser.parse_args()
    backup = Path(args.backup)
    if not backup.is_file():
        raise SystemExit(f"Backup file not found: {backup}")

    DATA.mkdir(parents=True, exist_ok=True)
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {
        "username": "danielnbl", "timezone": "America/Fortaleza", "plays": []
    }
    existing = state.get("plays", [])
    fingerprints = {
        "|".join((
            play.get("played_at", ""),
            play.get("artist", "").casefold(),
            play.get("track", "").casefold(),
            play.get("album", "").casefold(),
        ))
        for play in existing
    }

    imported = 0
    skipped = 0
    for row in rows_from_backup(backup):
        normalized = normalize_row(row)
        if not normalized:
            skipped += 1
            continue
        fingerprint = normalized["id"]
        if fingerprint in fingerprints:
            skipped += 1
            continue
        existing.append(normalized)
        fingerprints.add(fingerprint)
        imported += 1

    existing.sort(key=lambda play: play.get("played_at", ""))
    state["plays"] = existing
    state["username"] = "danielnbl"
    state["timezone"] = "America/Fortaleza"
    state["backup_imported_at"] = dt.datetime.now(TZ).isoformat()
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    now = dt.datetime.now(TZ)
    current_month = now.strftime("%Y-%m")
    by_month = {}
    for play in existing:
        if not str(play.get("played_at", "")).startswith(f"{YEAR}-"):
            continue
        month_key = play["played_at"][:7]
        by_month.setdefault(month_key, []).append(play)

    written = []
    for month_key, month_plays in sorted(by_month.items()):
        destination = DATA / f"{month_key}.json"
        # A full backup is authoritative: allow this explicit one-time import to
        # replace partial RSS snapshots, then the scheduled collector freezes them.
        snapshot = month_snapshot(month_key, month_plays, now)
        destination.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written.append(month_key)

    months = []
    for path in sorted(DATA.glob(f"{YEAR}-??.json")):
        snapshot = json.loads(path.read_text(encoding="utf-8"))
        months.append({
            "month": path.stem,
            "file": path.name,
            "tracked_plays": snapshot.get("tracked_plays", 0),
            "album_count": len(snapshot.get("albums", [])),
        })
    index = json.loads(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else {"username": "danielnbl"}
    index["months"] = months
    index["updated_at"] = now.isoformat()
    INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Imported 2026 scrobbles: {imported}; skipped/duplicate/out-of-year rows: {skipped}.")
    print(f"Local play database: {len(existing)} total plays. Monthly snapshots written: {written}.")


if __name__ == "__main__":
    main()
