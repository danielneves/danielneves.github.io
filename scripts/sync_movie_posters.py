#!/usr/bin/env python3
"""Download textless, photographic movie artwork from TMDb for the Letterboxd diary.

Priority:
1. Portrait posters with iso_639_1 == null (no title/tagline language).
2. A textless cinematic backdrop, center-cropped to a portrait artwork.
All successful files are stored locally in media/assets/covers/movies/.
"""
from __future__ import annotations

import base64
import difflib
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "media"
COVER_DIR = MEDIA / "assets" / "covers" / "movies"
MANIFEST = MEDIA / "movie-posters.json"
TOKEN = os.environ.get("TMDB_API_TOKEN", "").strip()
API_ROOT = "https://api.themoviedb.org/3"
IMAGE_ROOT = "https://image.tmdb.org/t/p/original"
USER_AGENT = "DanielNevesMediaArchive/1.0 (+https://danielneves.com/media/)"
IMAGE_SIZE = (420, 630)
REQUEST_DELAY = 0.22


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value or "").casefold()
    value = unicodedata.normalize("NFKD", value)
    value = "".join(char for char in value if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def poster_key(title: str, year: int | None) -> str:
    return f"{normalize(title)}|{int(year or 0)}"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows_from_archive() -> list[tuple[str, int | None]]:
    """Read all diary source formats and return unique (title, release year) pairs."""
    movies: dict[str, tuple[str, int | None]] = {}

    def add(title, year):
        if not title:
            return
        try:
            release_year = int(year) if year not in (None, "", 0) else None
        except (TypeError, ValueError):
            release_year = None
        movies.setdefault(poster_key(str(title), release_year), (str(title).strip(), release_year))

    # Years with compact eight-field records.
    for year in range(2020, 2025):
        archive = read_json(MEDIA / f"letterboxd-{year}.json")
        for row in archive.get("entries", []):
            # watched_at, logged_at, title, release_year, rating, rewatch, tags, url
            if len(row) >= 4:
                add(row[2], row[3])

    # 2025 records are objects.
    archive_2025 = read_json(MEDIA / "letterboxd-2025.json")
    for row in archive_2025.get("entries", []):
        add(row.get("title"), row.get("release_year"))

    # The plain JSON copy is created by prepare_letterboxd_archives.py.
    archive_2026 = read_json(MEDIA / "letterboxd-2026.json")
    for row in archive_2026:
        # slug, title, release_year, watched_at, rating, comment, rewatch
        if len(row) >= 3:
            add(row[1], row[2])

    old_archive = read_json(MEDIA / "letterboxd-2012-2019.json")
    for year_archive in old_archive.get("archives", []):
        for row in year_archive.get("entries", []):
            if len(row) >= 4:
                add(row[2], row[3])

    # Prioritize the newest diary year so a long first run fills the current year first.\n    return sorted(movies.values(), key=lambda item: (-(item[1] or 0), normalize(item[0])))


def request_json(url: str, retries: int = 5) -> dict:
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    last_error = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            last_error = error
            if error.code not in (429, 500, 502, 503, 504):
                detail = error.read().decode("utf-8", "replace")[:500]
                raise RuntimeError(f"TMDb API returned HTTP {error.code}: {detail}") from error
            retry_after = error.headers.get("Retry-After")
            delay = float(retry_after) if retry_after and retry_after.isdigit() else (2 ** attempt)
            time.sleep(min(delay, 30))
        except (TimeoutError, urllib.error.URLError) as error:
            last_error = error
            time.sleep(min(2 ** attempt, 30))
    raise RuntimeError(f"TMDb request failed after {retries} attempts: {last_error}")


def search_movie(title: str, year: int | None) -> dict | None:
    params = {"query": title, "include_adult": "false", "language": "en-US", "page": "1"}
    if year:
        params["year"] = str(year)
    url = f"{API_ROOT}/search/movie?{urllib.parse.urlencode(params)}"
    payload = request_json(url)
    time.sleep(REQUEST_DELAY)

    candidates = payload.get("results", [])
    if not candidates:
        return None

    target = normalize(title)
    ranked = []
    for candidate in candidates:
        candidate_year = (candidate.get("release_date") or "")[:4]
        year_exact = bool(year and candidate_year == str(year))
        title_values = [
            candidate.get("title", ""),
            candidate.get("original_title", ""),
        ]
        similarity = max(
            (difflib.SequenceMatcher(None, target, normalize(value)).ratio() for value in title_values),
            default=0,
        )
        exact_title = any(normalize(value) == target for value in title_values)
        score = similarity + (0.35 if year_exact else 0) + (0.1 if exact_title else 0)
        ranked.append((score, similarity, year_exact, candidate))

    ranked.sort(key=lambda item: item[0], reverse=True)
    best_score, similarity, year_exact, best = ranked[0]
    # Avoid silently assigning artwork from a different film with a similar title.
    if similarity < 0.88:
        return None
    if year and not year_exact and similarity < 0.98:
        return None
    return best


def choose_textless_image(images: dict) -> tuple[dict | None, str]:
    posters = [
        image for image in images.get("posters", [])
        if image.get("iso_639_1") is None
        and image.get("file_path")
        and image.get("height", 0) >= 450
        and image.get("width", 0) >= 280
        and 0.48 <= image.get("aspect_ratio", 0) <= 0.88
    ]
    if posters:
        posters.sort(
            key=lambda image: (
                image.get("vote_average", 0),
                image.get("vote_count", 0),
                image.get("height", 0),
            ),
            reverse=True,
        )
        return posters[0], "textless_poster"

    # Backdrops are photographic frames and normally have no lettering.
    backdrops = [
        image for image in images.get("backdrops", [])
        if image.get("iso_639_1") is None
        and image.get("file_path")
        and image.get("width", 0) >= 700
        and image.get("height", 0) >= 350
    ]
    if backdrops:
        backdrops.sort(
            key=lambda image: (
                image.get("vote_average", 0),
                image.get("vote_count", 0),
                image.get("width", 0),
            ),
            reverse=True,
        )
        return backdrops[0], "backdrop_crop"

    # Last resort: an English-tagged backdrop is still usually a clean cinematic frame,
    # unlike a localized key-art poster, which is much more likely to contain lettering.
    fallback_backdrops = [
        image for image in images.get("backdrops", [])
        if image.get("iso_639_1") in (None, "en")
        and image.get("file_path")
        and image.get("width", 0) >= 700
        and image.get("height", 0) >= 350
    ]
    if fallback_backdrops:
        fallback_backdrops.sort(
            key=lambda image: (
                image.get("vote_average", 0),
                image.get("vote_count", 0),
                image.get("width", 0),
            ),
            reverse=True,
        )
        return fallback_backdrops[0], "backdrop_crop_fallback"

    return None, ""


def download_image(file_path: str) -> bytes:
    url = IMAGE_ROOT + file_path
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(20 * 1024 * 1024 + 1)
        if len(data) > 20 * 1024 * 1024:
            raise ValueError("TMDb image exceeded 20 MB")
        if not data:
            raise ValueError("TMDb returned an empty image")
        return data


def save_portrait(data: bytes, destination: Path) -> None:
    from io import BytesIO

    with Image.open(BytesIO(data)) as source:
        source = ImageOps.exif_transpose(source).convert("RGB")
        portrait = ImageOps.fit(
            source,
            IMAGE_SIZE,
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )
        destination.parent.mkdir(parents=True, exist_ok=True)
        portrait.save(destination, "WEBP", quality=86, method=6)


def load_manifest() -> dict:
    if MANIFEST.exists():
        try:
            data = read_json(MANIFEST)
            if isinstance(data, dict):
                data.setdefault("posters", {})
                data.setdefault("unmatched", [])
                return data
        except (json.JSONDecodeError, OSError):
            pass
    return {"provider": "The Movie Database (TMDb)", "posters": {}, "unmatched": []}


def main() -> None:
    if not TOKEN:
        if not MANIFEST.exists():
            MANIFEST.write_text(
                json.dumps({"provider": "The Movie Database (TMDb)", "posters": {}, "unmatched": []}, indent=2) + "\\n",
                encoding="utf-8",
            )
        print("TMDB_API_TOKEN is not configured. Existing local movie posters remain unchanged; new downloads are skipped.")
        return

    movies = rows_from_archive()
    manifest = load_manifest()
    posters: dict = manifest["posters"]
    unmatched: list = []

    print(f"Unique Letterboxd films to check: {len(movies)}")
    print("Selecting textless portrait posters first; using a cinematic backdrop crop only as fallback.")

    added = 0
    skipped = 0
    for index, (title, year) in enumerate(movies, 1):
        key = poster_key(title, year)
        cached = posters.get(key)
        if cached and cached.get("file") and (MEDIA / cached["file"].removeprefix("./")).exists():
            skipped += 1
            continue

        try:
            match = search_movie(title, year)
            if not match:
                unmatched.append({"title": title, "release_year": year, "reason": "no_confident_tmdb_match"})
                continue

            movie_id = match["id"]
            params = urllib.parse.urlencode({"include_image_language": "null,en"})
            images = request_json(f"{API_ROOT}/movie/{movie_id}/images?{params}")
            time.sleep(REQUEST_DELAY)
            image, image_type = choose_textless_image(images)
            if not image:
                unmatched.append({
                    "title": title, "release_year": year, "tmdb_id": movie_id,
                    "reason": "no_textless_poster_or_backdrop",
                })
                continue

            digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]
            filename = f"{digest}.webp"
            relative_file = f"./assets/covers/movies/{filename}"
            destination = COVER_DIR / filename
            image_bytes = download_image(image["file_path"])
            save_portrait(image_bytes, destination)

            posters[key] = {
                "title": title,
                "release_year": year,
                "tmdb_id": movie_id,
                "tmdb_title": match.get("title"),
                "image_type": image_type,
                "file": relative_file,
                "source_url": f"https://www.themoviedb.org/movie/{movie_id}",
                "language": image.get("iso_639_1"),
                "original_aspect_ratio": image.get("aspect_ratio"),
            }
            added += 1
        except Exception as error:
            unmatched.append({"title": title, "release_year": year, "reason": str(error)[:300]})

        if index % 25 == 0:
            print(f"Progress: {index}/{len(movies)} checked; {added} new images; {len(unmatched)} unresolved.")

    manifest.update({
        "provider": "The Movie Database (TMDb)",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "image_policy": "Textless portrait posters (iso_639_1=null); cinematic backdrop crop only when no textless poster exists.",
        "posters": posters,
        "unmatched": unmatched,
        "checked_unique_films": len(movies),
    })
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    year_counts = {}
    for title, year in movies:
        year_counts.setdefault(str(year or "unknown"), {"total": 0, "with_poster": 0})
        year_counts[str(year or "unknown")]["total"] += 1
        key = poster_key(title, year)
        if key in posters and (MEDIA / posters[key]["file"].removeprefix("./")).exists():
            year_counts[str(year or "unknown")]["with_poster"] += 1

    print(f"Complete. New local posters: {added}; reused: {skipped}; unresolved: {len(unmatched)}.")
    if "2026" in year_counts:
        coverage = year_counts["2026"]
        print(f"2026 poster coverage: {coverage['with_poster']}/{coverage['total']} unique films.")
    print(f"Manifest: {MANIFEST}; downloaded artwork: {COVER_DIR}")


if __name__ == "__main__":
    main()
