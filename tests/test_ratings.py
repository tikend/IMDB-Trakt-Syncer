import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from IMDBTraktSyncer import errorHandling, imdbData, verifyCredentials


class ImdbTitleTypesTest(unittest.TestCase):
    def test_shorts_are_read_from_every_export(self):
        exports = (
            (imdbData.get_imdb_ratings, "ratings.csv", "Your Rating,Date Rated", "8,2024-03-02"),
            (imdbData.get_imdb_watchlist, "watchlist.csv", "Created", "2024-03-02"),
            (imdbData.get_imdb_checkins, "checkins.csv", "Created", "2024-03-02"),
        )
        for fetcher, file_name, columns, values in exports:
            with self.subTest(file_name), tempfile.TemporaryDirectory() as directory:
                Path(directory, file_name).write_text(
                    f"Const,Title,Year,Title Type,{columns}\n"
                    f"tt1,A Short,2000,Short,{values}\n"
                    f"tt2,A Game,2000,Video Game,{values}\n", encoding="utf-8")
                items = fetcher(None, None, directory)[0]
                self.assertEqual([(i["IMDB_ID"], i["Type"]) for i in items], [("tt1", "movie")])


class ImdbRatingActionTest(unittest.TestCase):
    def action(self, existing, wanted, trakt_is_newer=False):
        return errorHandling.imdb_rating_action(existing, wanted, trakt_is_newer)

    def test_unrated_title_is_rated(self):
        self.assertEqual(self.action(None, 8), "rate")

    def test_same_rating_is_left_alone(self):
        self.assertEqual(self.action(8, 8), "same")

    def test_different_rating_is_kept_unless_trakt_is_known_to_be_newer(self):
        self.assertEqual(self.action(6, 8), "keep")
        self.assertEqual(self.action("?", 8), "keep")
        self.assertEqual(self.action(6, 8, trakt_is_newer=True), "rate")


class SkipEpisodeRatingsTest(unittest.TestCase):
    def ask(self, saved, answers=()):
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(verifyCredentials, "__file__", str(Path(directory, "module.py"))), \
                mock.patch("builtins.print"), mock.patch("builtins.input", side_effect=answers):
            settings = Path(directory, "credentials.txt")
            settings.write_text(json.dumps(saved), encoding="utf-8")
            return verifyCredentials.prompt_skip_episode_ratings_on_imdb(), json.loads(settings.read_text(encoding="utf-8"))

    def test_saved_choice_is_used_without_asking(self):
        for choice in (True, False):
            with self.subTest(choice):
                self.assertEqual(self.ask({"skip_episode_ratings_on_imdb": choice})[0], choice)

    def test_answer_is_saved_next_to_the_other_settings(self):
        value, saved = self.ask({"sync_ratings": True}, ["maybe", "y"])
        self.assertTrue(value)
        self.assertEqual(saved, {"sync_ratings": True, "skip_episode_ratings_on_imdb": True})

    def test_only_episodes_are_removed(self):
        items = [{"Type": "movie"}, {"Type": "episode"}, {"Type": "show"}]
        self.assertEqual(errorHandling.remove_episodes(items), [{"Type": "movie"}, {"Type": "show"}])


if __name__ == "__main__":
    unittest.main()
