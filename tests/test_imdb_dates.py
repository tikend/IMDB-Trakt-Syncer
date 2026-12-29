import tempfile
import unittest
from pathlib import Path

from IMDBTraktSyncer import imdbData


class ImdbDatesTest(unittest.TestCase):
    def read(self, fetcher, file_name, header, row):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, file_name).write_text(f"{header}\n{row}\n", encoding="utf-8")
            return fetcher(None, None, directory)[0][0]

    def test_check_in_without_a_date_is_sent_as_unknown_not_today(self):
        cases = {
            "column missing": ("Const,Title,Year,Title Type", "tt1,Film,2000,Movie"),
            "value empty": ("Const,Created,Title,Year,Title Type", "tt1,,Film,2000,Movie"),
        }
        for name, (header, row) in cases.items():
            with self.subTest(name):
                item = self.read(imdbData.get_imdb_checkins, "checkins.csv", header, row)
                self.assertEqual(item["WatchedAt"], "unknown")
                self.assertIsNone(item["Date_Added"])

    def test_watchlist_item_without_a_date_has_no_date(self):
        item = self.read(imdbData.get_imdb_watchlist, "watchlist.csv",
                         "Const,Title,Year,Title Type", "tt1,Film,2000,Movie")
        self.assertIsNone(item["Date_Added"])

    def test_check_in_date_is_kept_when_present(self):
        item = self.read(imdbData.get_imdb_checkins, "checkins.csv",
                         "Const,Created,Title,Year,Title Type", "tt1,2024-03-02,Film,2000,Movie")
        self.assertEqual(item["WatchedAt"], "2024-03-02T00:00:00.000Z")


if __name__ == "__main__":
    unittest.main()
