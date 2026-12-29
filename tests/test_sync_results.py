import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.support.ui import WebDriverWait

from IMDBTraktSyncer import errorHandling, verifyCredentials

URL = "https://api.trakt.tv/sync/ratings"


class FakeTrakt:
    """Knows one title under one type. Accepts every request, like Trakt does, and lists what it could not find."""

    def __init__(self, known_type, status=201):
        self.known_type = known_type
        self.status = status
        self.saved = []

    def request(self, url, payload=None, **_):
        if payload is None:
            found = [{"type": self.known_type, self.known_type: {}}] if self.known_type else []
            return mock.Mock(status_code=200, json=lambda: found)
        if self.status != 201:
            return mock.Mock(status_code=self.status)
        not_found = {"movies": [], "shows": [], "seasons": [], "episodes": []}
        for group, entries in payload.items():
            if group == f"{self.known_type}s":
                self.saved.append((group, entries))
            else:
                not_found[group] = [{"ids": entry["ids"]} for entry in entries]
        return mock.Mock(status_code=201, json=lambda: {"not_found": not_found})


class SendToTraktTest(unittest.TestCase):
    def send(self, trakt, item_type, url=URL, **fields):
        with mock.patch.object(errorHandling, "make_trakt_request", side_effect=trakt.request):
            return errorHandling.send_to_trakt(url, {"IMDB_ID": "tt1", "Type": item_type}, **fields)

    def test_known_title_is_saved(self):
        trakt = FakeTrakt("movie")
        self.assertEqual(self.send(trakt, "movie", rating=8), "saved")
        self.assertEqual(trakt.saved, [("movies", [{"ids": {"imdb": "tt1"}, "rating": 8}])])

    def test_title_unknown_to_trakt_is_not_reported_as_saved(self):
        trakt = FakeTrakt(None)
        self.assertEqual(self.send(trakt, "movie", rating=8), "not on Trakt")
        self.assertEqual(trakt.saved, [])

    def test_title_filed_under_another_type_is_saved_there(self):
        trakt = FakeTrakt("movie")
        self.assertEqual(self.send(trakt, "show", rating=8), "saved")
        self.assertEqual(trakt.saved, [("movies", [{"ids": {"imdb": "tt1"}, "rating": 8}])])

    def test_history_never_marks_a_whole_show_as_watched(self):
        trakt = FakeTrakt("show")
        url = "https://api.trakt.tv/sync/history"
        self.assertEqual(self.send(trakt, "movie", url, watched_at="unknown"), "not on Trakt")
        self.assertEqual(trakt.saved, [])

    def test_refused_request_is_a_failure(self):
        self.assertEqual(self.send(FakeTrakt("movie", status=420), "movie"), "failed")

    def test_no_answer_is_a_failure(self):
        with mock.patch.object(errorHandling, "make_trakt_request", return_value=None):
            self.assertEqual(errorHandling.send_to_trakt(URL, {"IMDB_ID": "tt1", "Type": "movie"}), "failed")


class ImdbRatingShownTest(unittest.TestCase):
    def wait_for(self, rating, shown_after):
        clock = {"now": 0}

        def find_element(*_):
            if shown_after is None or clock["now"] < shown_after:
                raise NoSuchElementException()
            return mock.Mock(get_attribute=lambda _name: " 8 ")

        driver = mock.Mock(find_element=find_element)
        with mock.patch("time.sleep", side_effect=lambda s: clock.update(now=clock["now"] + s)), \
                mock.patch("time.monotonic", side_effect=lambda: clock["now"]):
            errorHandling.wait_for_imdb_rating(WebDriverWait(driver, 10), rating)
        return clock["now"]

    def test_waits_until_the_rating_is_shown(self):
        self.assertGreaterEqual(self.wait_for(8, shown_after=4), 4)

    def test_rating_that_never_appears_is_a_failure(self):
        with self.assertRaises(TimeoutException):
            self.wait_for(8, shown_after=None)

    def test_another_rating_is_a_failure(self):
        with self.assertRaises(TimeoutException):
            self.wait_for(9, shown_after=0)


class CredentialsFileTest(unittest.TestCase):
    SAVED = {
        "trakt_client_id": "id", "trakt_client_secret": "", "trakt_access_token": "access",
        "trakt_refresh_token": "refresh", "trakt_token_expires": "2999-01-01T00:00:00",
        "imdb_username": "user", "imdb_password": "password", "sync_ratings": True,
    }

    def read_credentials(self, saved):
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(verifyCredentials, "__file__", str(Path(directory, "module.py"))), \
                mock.patch.object(verifyCredentials.authTrakt, "authenticate",
                                  return_value=("new", "newer", "2999-01-01T00:00:00")):
            file = Path(directory, "credentials.txt")
            file.write_text(json.dumps(saved), encoding="utf-8")
            before = file.read_bytes()
            verifyCredentials.prompt_get_credentials()
            return file.read_bytes() != before, json.loads(file.read_text(encoding="utf-8"))

    def test_file_is_not_rewritten_when_nothing_changed(self):
        self.assertFalse(self.read_credentials(self.SAVED)[0])

    def test_new_login_is_saved_with_the_other_settings(self):
        changed, saved = self.read_credentials({**self.SAVED, "trakt_token_expires": "2000-01-01T00:00:00"})
        self.assertTrue(changed)
        self.assertEqual((saved["trakt_access_token"], saved["sync_ratings"]), ("new", True))


if __name__ == "__main__":
    unittest.main()
