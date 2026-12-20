import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "sync_movie_posters.py"
SPEC = importlib.util.spec_from_file_location("sync_movie_posters", SCRIPT)
POSTERS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(POSTERS)


class MoviePosterUnitTests(unittest.TestCase):
    def test_title_normalization_handles_accents_and_punctuation(self):
        self.assertEqual(POSTERS.normalize("Amélie & Other Stories!"), "amelie other stories")

    def test_manifest_key_includes_release_year(self):
        self.assertEqual(POSTERS.poster_key("Amélie", 2001), "amelie|2001")
        self.assertNotEqual(POSTERS.poster_key("Amélie", 2001), POSTERS.poster_key("Amélie", 2020))

    def test_prefers_textless_portrait_poster_over_backdrop(self):
        image, kind = POSTERS.choose_textless_image({
            "posters": [
                {"file_path": "/with-title.jpg", "iso_639_1": "en", "height": 900, "width": 600, "aspect_ratio": 0.66, "vote_average": 10, "vote_count": 100},
                {"file_path": "/textless.jpg", "iso_639_1": None, "height": 900, "width": 600, "aspect_ratio": 0.66, "vote_average": 7, "vote_count": 15},
            ],
            "backdrops": [
                {"file_path": "/backdrop.jpg", "iso_639_1": None, "height": 1080, "width": 1920, "aspect_ratio": 1.77, "vote_average": 9, "vote_count": 200}
            ],
        })
        self.assertEqual(kind, "textless_poster")
        self.assertEqual(image["file_path"], "/textless.jpg")

    def test_uses_textless_backdrop_only_when_no_textless_poster_exists(self):
        image, kind = POSTERS.choose_textless_image({
            "posters": [
                {"file_path": "/localized.jpg", "iso_639_1": "en", "height": 900, "width": 600, "aspect_ratio": 0.66}
            ],
            "backdrops": [
                {"file_path": "/still.jpg", "iso_639_1": None, "height": 1080, "width": 1920, "aspect_ratio": 1.77}
            ],
        })
        self.assertEqual(kind, "backdrop_crop")
        self.assertEqual(image["file_path"], "/still.jpg")

    def test_rejects_images_without_textless_language_flag(self):
        image, kind = POSTERS.choose_textless_image({
            "posters": [{"file_path": "/localized.jpg", "iso_639_1": "en", "height": 900, "width": 600, "aspect_ratio": 0.66}],
            "backdrops": [],
        })
        self.assertIsNone(image)
        self.assertEqual(kind, "")


if __name__ == "__main__":
    unittest.main()
