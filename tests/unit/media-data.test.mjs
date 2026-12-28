import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

const media = path.resolve("media");
const read = (name) => JSON.parse(fs.readFileSync(path.join(media, name), "utf8"));

test("2012–2019 combined archive preserves all 500 diary records", () => {
  const archive = read("letterboxd-2012-2019.json");
  assert.equal(archive.archives.length, 8);
  let total = 0;
  for (const yearArchive of archive.archives) {
    const year = yearArchive.diary_year;
    assert.ok(year >= 2012 && year <= 2019);
    assert.equal(yearArchive.entries.length, yearArchive.entry_count);
    total += yearArchive.entries.length;
    for (const row of yearArchive.entries) {
      assert.equal(row.length, 8, `Unexpected row shape in ${year}`);
      assert.match(row[0], new RegExp("^" + year + "-"));
      assert.ok(row[2], "Film title must not be empty");
      assert.match(row[7], /^https:\/\/boxd\.it\//);
    }
  }
  assert.equal(total, 500);
});

test("annual Letterboxd files match their declared diary years", () => {
  for (const year of [2020, 2021, 2022, 2023, 2024]) {
    const archive = read(`letterboxd-${year}.json`);
    assert.equal(archive.diary_year, year);
    assert.equal(archive.entries.length, archive.entry_count);
    for (const row of archive.entries) {
      assert.equal(row.length, 8);
      assert.match(row[0], new RegExp("^" + year + "-"));
    }
  }
});

test("2025 and 2026 archive formats are usable", () => {
  const archive2025 = read("letterboxd-2025.json");
  assert.equal(archive2025.entries.length, archive2025.entry_count);
  assert.ok(archive2025.entries.every((entry) => entry.watched_at.startsWith("2025-")));

  const archive2026 = read("letterboxd-2026.json");
  assert.ok(Array.isArray(archive2026));
  assert.ok(archive2026.length > 0);
  assert.ok(archive2026.every((row) => {
    // Older diary rows have 7 fields; current sync rows also include URL and GUID.
    assert.ok(row.length === 7 || row.length === 9, `Unexpected 2026 row shape: ${row.length}`);
    assert.match(String(row[3]), /^2026\\.\\d{2}\\.\\d{2}$/);
    if (row.length === 9) {
      assert.match(row[7], /^https:\\/\\/(?:www\\.)?letterboxd\\.com\\//);
      assert.equal(row[8], row[0], "GUID must match the diary entry slug");
    }
    return true;
  }));
});

test("books are ordered before films in each month", () => {
  const source = fs.readFileSync(path.join(media, "media.js"), "utf8");
  const match = source.match(/const categories = \[([^\]]+)\]/);
  assert.ok(match, "Category order must be declared");
  const categories = [...match[1].matchAll(/"([^"]+)"/g)].map((item) => item[1]);
  assert.ok(categories.indexOf("Books") >= 0);
  assert.ok(categories.indexOf("Movies") >= 0);
  assert.ok(categories.indexOf("Books") < categories.indexOf("Movies"));
});

test("archive sources fail independently instead of replacing the whole page with a generic error", () => {
  const source = fs.readFileSync(path.join(media, "media.js"), "utf8");
  assert.match(source, /async function loadSafely\(/);
  assert.match(source, /loadLetterboxdYearsBefore2020/);
  assert.match(source, /loadSafely\("Last\.fm", loadLastFm\)/);
  assert.doesNotMatch(source, /Não foi possível carregar o arquivo/);
  assert.doesNotMatch(source, /DecompressionStream/);
});

test("2026 Last.fm archive contains three ranked albums for all twelve months", () => {
  const index = read("lastfm/index.json");
  assert.equal(index.months.length, 12);
  let trackedPlays = 0;
  for (let month = 1; month <= 12; month++) {
    const file = `2026-${String(month).padStart(2, "0")}.json`;
    const snapshot = read(path.join("lastfm", file));
    assert.equal(snapshot.year, 2026);
    assert.equal(snapshot.month, month);
    assert.equal(snapshot.timezone, "America/Fortaleza");
    assert.equal(snapshot.albums.length, 3);
    assert.deepEqual(snapshot.albums.map((album) => album.rank), [1, 2, 3]);
    assert.ok(snapshot.albums.every((album) => album.artist && album.name && album.play_count > 0));
    trackedPlays += snapshot.tracked_plays;
  }
  assert.equal(trackedPlays, 9489);
});
