#!/usr/bin/env python3
"""Find and store missing monthly Last.fm album artwork locally.

Also downloads the Wrapped artwork listed in media/lastfm/covers-wrapped.json.

Uses public iTunes Search and Deezer catalog endpoints as artwork sources.
Only exact normalized artist + album matches are accepted.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "media" / "lastfm"
COVER_DIR = ROOT / "media" / "assets" / "covers" / "lastfm"
MAX_BYTES = 8 * 1024 * 1024
USER_AGENT = "DanielMediaArchive/1.0 (+https://danielneves.com/media/)"


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", "", value.casefold())


def request_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def find_itunes(artist: str, album: str) -> tuple[str, str] | None:
    query = urllib.parse.urlencode({"term": f"{artist} {album}", "entity": "album", "limit": 15})
    payload = request_json(f"https://itunes.apple.com/search?{query}")
    for item in payload.get("results", []):
        if normalize(item.get("artistName", "")) == normalize(artist) and normalize(item.get("collectionName", "")) == normalize(album):
            artwork = item.get("artworkUrl100") or item.get("artworkUrl60") or ""
            if artwork:
                return artwork.replace("100x100bb", "600x600bb"), "Apple iTunes Search API"
    return None


def find_deezer(artist: str, album: str) -> tuple[str, str] | None:
    query = urllib.parse.urlencode({"q": f'artist:"{artist}" album:"{album}"', "limit": 25})
    payload = request_json(f"https://api.deezer.com/search/album?{query}")
    for item in payload.get("data", []):
        found_artist = (item.get("artist") or {}).get("name", "")
        found_album = item.get("title", "")
        if normalize(found_artist) == normalize(artist) and normalize(found_album) == normalize(album):
            artwork = item.get("cover_xl") or item.get("cover_big") or item.get("cover") or ""
            if artwork:
                return artwork, "Deezer"
    return None


def save_image(url: str, artist: str, album: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=35) as response:
        data = response.read(MAX_BYTES + 1)
        content_type = response.headers.get("Content-Type", "").split(";")[0].lower()
    if not data or len(data) > MAX_BYTES:
        raise ValueError("empty image or image exceeds 8 MB")
    if data.startswith(b"\xff\xd8\xff"):
        extension = ".jpg"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        extension = ".png"
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        extension = ".webp"
    else:
        raise ValueError(f"unsupported image payload ({content_type})")
    digest = hashlib.sha256(f"{artist}|{album}".encode("utf-8")).hexdigest()[:20]
    COVER_DIR.mkdir(parents=True, exist_ok=True)
    destination = COVER_DIR / f"album-{digest}{extension}"
    if not destination.exists():
        destination.write_bytes(data)
    return f"./assets/covers/lastfm/{destination.name}"


def find_deezer_loose(artist: str, album: str) -> tuple[str, str] | None:
    """Deezer search without field syntax, still requiring an exact match."""
    query = urllib.parse.urlencode({"q": f"{artist} {album}", "limit": 15})
    payload = request_json(f"https://api.deezer.com/search/album?{query}")
    for item in payload.get("data", []):
        found_artist = (item.get("artist") or {}).get("name", "")
        found_album = item.get("title", "")
        if normalize(found_artist) == normalize(artist) and normalize(found_album) == normalize(album):
            artwork = item.get("cover_xl") or item.get("cover_big") or item.get("cover") or ""
            if artwork:
                return artwork, "Deezer"
    return None


def sync_wrapped_covers() -> tuple[int, int]:
    """Download artwork listed in covers-wrapped.json when the file is absent."""
    manifest_path = DATA_DIR / "covers-wrapped.json"
    if not manifest_path.exists():
        return 0, 0
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    saved = missing = 0
    changed = False
    for key, entry in manifest.items():
        artist, _, album = key.partition("|")
        image = (entry.get("image") or "").strip()
        local = ROOT / "media" / image.removeprefix("./") if image else None
        if local is not None and local.exists():
            continue
        found = None
        for lookup in (find_itunes, find_deezer, find_deezer_loose):
            try:
                found = lookup(artist, album)
            except Exception as error:
                print(f"WARNING: wrapped lookup failed for {artist} / {album}: {error}")
            if found:
                break
            time.sleep(0.15)
        if not found:
            missing += 1
            print(f"MISSING wrapped cover: {artist} / {album}")
            continue
        try:
            entry["image"] = save_image(found[0], artist, album)
            entry["source"] = found[1]
            saved += 1
            changed = True
            print(f"SAVED wrapped cover: {artist} / {album} [{found[1]}]")
        except Exception as error:
            missing += 1
            print(f"WARNING: could not save wrapped cover {artist} / {album}: {error}")
    if changed:
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return saved, missing


def main() -> int:
    updated = saved = missing = 0
    for snapshot_path in sorted(DATA_DIR.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].json")):
        snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
        changed = False
        for album in snapshot.get("albums", []):
            image = (album.get("image") or "").strip()
            if image.startswith("./assets/covers/lastfm/"):
                continue
            artist, name = album.get("artist", "").strip(), album.get("name", "").strip()
            if not artist or not name:
                continue
            found = None
            for lookup in (find_itunes, find_deezer):
                try:
                    found = lookup(artist, name)
                except Exception as error:
                    print(f"WARNING: lookup failed for {artist} — {name}: {error}")
                if found:
                    break
                time.sleep(0.15)
            if not found:
                missing += 1
                print(f"MISSING: {artist} — {name}")
                continue
            try:
                album["image"] = save_image(found[0], artist, name)
                album["image_source"] = found[1]
                saved += 1
                changed = True
                print(f"SAVED: {artist} — {name} [{found[1]}]")
            except Exception as error:
                missing += 1
                print(f"WARNING: could not save {artist} — {name}: {error}")
        if changed:
            snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            updated += 1
    wrapped_saved, wrapped_missing = sync_wrapped_covers()
    saved += wrapped_saved
    missing += wrapped_missing
    print(f"Last.fm artwork: {saved} saved; {missing} unmatched; {updated} monthly snapshots updated.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"Last.fm artwork sync failed: {error}", file=sys.stderr)
        raise
