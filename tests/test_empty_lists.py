import os
import tempfile
import unittest
from unittest import mock

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support.ui import WebDriverWait

from IMDBTraktSyncer import imdbData

WATCHLIST = "https://www.imdb.com/list/watchlist"
RATINGS = "https://www.imdb.com/list/ratings"
CHECKINS = "https://www.imdb.com/list/checkins"
EXPORTS = "https://www.imdb.com/exports/"


class FakeImdb:
    """Shows a list page as "empty", "full" (has titles) or "broken" (shows neither)."""

    def __init__(self, **lists):
        self.lists = {WATCHLIST: lists.get("watchlist"), RATINGS: lists.get("ratings"), CHECKINS: lists.get("checkins")}
        self.url = None
        self.visited = []
        self.exported = []
        self.now = 0

    def load(self, url, driver, wait):
        self.url = url
        self.visited.append(url)
        return True, 200, url, driver, wait

    def find_elements(self, by, selector):
        page = self.lists.get(self.url)
        if self.url == EXPORTS:
            return [mock.Mock(text="ready")]
        if "This list is empty." in selector:
            return [mock.Mock()] if page in ("empty", "contradicting") else []
        return [mock.Mock()] if page in ("full", "contradicting") else []

    def export(self, driver, wait):
        if self.lists[self.url] == "broken":
            raise TimeoutException()
        self.exported.append(self.url)


class EmptyListTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def generate(self, imdb, watchlist=False, ratings=False, history=False):
        def sleep(seconds):
            imdb.now += seconds
        with mock.patch.object(imdbData.EH, "get_page_with_retries", side_effect=imdb.load), \
                mock.patch.object(imdbData, "click_imdb_export", side_effect=imdb.export), \
                mock.patch("builtins.print"), \
                mock.patch("time.sleep", side_effect=sleep), \
                mock.patch("time.monotonic", side_effect=lambda: imdb.now):
            return imdbData.generate_imdb_exports(
                imdb, WebDriverWait(imdb, 10), self.folder, watchlist, ratings, history, False, False)[2]

    def test_empty_list_is_not_exported(self):
        imdb = FakeImdb(watchlist="empty", ratings="full")
        self.assertEqual(self.generate(imdb, watchlist=True, ratings=True), {"watchlist.csv"})
        self.assertEqual(imdb.exported, [RATINGS])

    def test_only_empty_lists_do_not_wait_for_an_export(self):
        imdb = FakeImdb(watchlist="empty", checkins="empty")
        self.assertEqual(self.generate(imdb, watchlist=True, history=True), {"watchlist.csv", "checkins.csv"})
        self.assertNotIn(EXPORTS, imdb.visited)

    def test_list_with_titles_is_exported(self):
        imdb = FakeImdb(watchlist="full")
        self.assertEqual(self.generate(imdb, watchlist=True), set())
        self.assertEqual(imdb.exported, [WATCHLIST])

    def test_empty_message_next_to_titles_does_not_count_as_empty(self):
        imdb = FakeImdb(watchlist="contradicting")
        self.assertEqual(self.generate(imdb, watchlist=True), set())

    def test_page_that_shows_neither_still_stops_the_sync(self):
        with self.assertRaises(RuntimeError):
            self.generate(FakeImdb(watchlist="broken"), watchlist=True)

    def test_empty_list_is_read_as_empty_even_when_an_old_file_is_left(self):
        with open(os.path.join(self.folder, "watchlist.csv"), "w") as file:
            file.write("Const,Title,Year,Title Type,Created\ntt1,Old,2000,Movie,2024-03-02\n")
        with mock.patch.object(imdbData.EH, "get_page_with_retries") as load, \
                mock.patch("builtins.print") as printed:
            imdbData.download_imdb_exports(None, None, self.folder, True, False, True, False, False,
                                           empty_files={"watchlist.csv", "checkins.csv"})
            self.assertEqual(imdbData.get_imdb_watchlist(None, None, self.folder)[:2], ([], 0))
            self.assertEqual(imdbData.get_imdb_checkins(None, None, self.folder)[:2], ([], 0))
        load.assert_not_called()
        printed.assert_not_called()


if __name__ == "__main__":
    unittest.main()
