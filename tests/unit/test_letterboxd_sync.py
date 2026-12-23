import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "sync_letterboxd_diary.py"
SPEC = importlib.util.spec_from_file_location("sync_letterboxd_diary", SCRIPT)
SYNC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SYNC)


class LetterboxdDiarySyncTests(unittest.TestCase):
    def test_parses_diary_watch_and_review_but_skips_lists(self):
        xml = """<?xml version="1.0"?>
        <rss xmlns:letterboxd="https://letterboxd.com">
          <channel>
            <item>
              <title>Arrival, 2016</title>
              <link>https://letterboxd.com/danielneves/film/arrival/</link>
              <guid>letterboxd-watch-100</guid>
              <letterboxd:watchedDate>2026-12-22</letterboxd:watchedDate>
              <letterboxd:filmTitle>Arrival</letterboxd:filmTitle>
              <letterboxd:filmYear>2016</letterboxd:filmYear>
              <letterboxd:memberRating>4.5</letterboxd:memberRating>
              <letterboxd:rewatch>No</letterboxd:rewatch>
              <description><![CDATA[<p><img src="poster.jpg"/></p><p>Watched on Tuesday.</p>]]></description>
            </item>
            <item>
              <title>Past Lives, 2023</title>
              <link>https://letterboxd.com/danielneves/film/past-lives/</link>
              <guid>letterboxd-review-101</guid>
              <letterboxd:watchedDate>2026-12-21</letterboxd:watchedDate>
              <letterboxd:filmTitle>Past Lives</letterboxd:filmTitle>
              <letterboxd:filmYear>2023</letterboxd:filmYear>
              <letterboxd:rewatch>Yes</letterboxd:rewatch>
              <description><![CDATA[<p><img src="poster.jpg"/></p><p>A beautiful film.</p>]]></description>
            </item>
            <item>
              <title>My list</title>
              <guid>letterboxd-list-102</guid>
            </item>
          </channel>
        </rss>"""
        entries = SYNC.parse_feed(xml)
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["title"], "Arrival")
        self.assertEqual(entries[0]["rating"], 4.5)
        self.assertEqual(entries[0]["comment"], "")
        self.assertEqual(entries[1]["rating"], None)
        self.assertEqual(entries[1]["comment"], "A beautiful film.")
        self.assertTrue(entries[1]["rewatch"])

    def test_compact_row_preserves_url_and_guid(self):
        entry = {
            "guid": "letterboxd-watch-123",
            "title": "Arrival",
            "release_year": 2016,
            "watched_at": "2026-12-22",
            "rating": 4.5,
            "comment": "",
            "rewatch": False,
            "url": "https://letterboxd.com/danielneves/film/arrival/",
        }
        row = SYNC.compact_row(entry)
        self.assertEqual(row[3], "2026.12.22")
        self.assertEqual(row[7], entry["url"])
        self.assertEqual(row[8], entry["guid"])


if __name__ == "__main__":
    unittest.main()
