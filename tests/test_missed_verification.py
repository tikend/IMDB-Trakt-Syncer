import unittest
from unittest import mock

from selenium.webdriver.support.ui import WebDriverWait

from IMDBTraktSyncer import errorHandling, imdbData
from tests.test_imdb_verification import CHALLENGE, FakeChrome


class MissedVerificationTest(unittest.TestCase):
    """A check nobody completes must end the whole sync, not only the current title."""

    def setUp(self):
        self.chrome = FakeChrome((CHALLENGE, 0))
        self.wait = WebDriverWait(self.chrome, 10)
        self.printed = self.patch("builtins.print")
        self.patch("time.sleep", side_effect=self.chrome.sleep)
        self.patch("time.monotonic", side_effect=lambda: self.chrome.now)
        self.patch("time.time", side_effect=lambda: self.chrome.now)
        self.logger = self.patch("IMDBTraktSyncer.errorLogger.logger")

    def patch(self, target, **kwargs):
        patcher = mock.patch(target, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def printed_text(self):
        return " ".join(str(call.args[0]) for call in self.printed.call_args_list)

    def test_loading_a_page_stops_the_sync(self):
        with self.assertRaises(errorHandling.VerificationNotCompleted):
            errorHandling.get_page_with_retries(self.chrome.current_url, self.chrome, self.wait)
        self.assertLess(self.chrome.now, 330)  # one wait, no retries

    def test_looking_up_a_moved_title_does_not_hide_it(self):
        with self.assertRaises(errorHandling.VerificationNotCompleted):
            errorHandling.resolve_imdb_id_with_driver("tt0000001", self.chrome, self.wait)

    def test_reading_reviews_does_not_hide_it(self):
        self.chrome.current_url = "https://www.imdb.com/user/ur1"
        loads = [(True, 200, self.chrome.current_url, self.chrome, self.wait),
                 errorHandling.VerificationNotCompleted()]
        self.patch("IMDBTraktSyncer.errorHandling.get_page_with_retries", side_effect=loads)
        with self.assertRaises(errorHandling.VerificationNotCompleted):
            imdbData.get_imdb_reviews(self.chrome, self.wait, "")

    def test_message_says_what_to_do_and_does_not_ask_for_a_bug_report(self):
        errorHandling.report_sync_error(errorHandling.VerificationNotCompleted())
        self.assertIn("Run the sync again", self.printed_text())
        self.assertNotIn("GitHub", self.printed_text())
        self.logger.error.assert_called_once()

    def test_other_errors_are_still_reported_in_full(self):
        errorHandling.report_sync_error(ValueError("boom"))
        self.assertIn("GitHub", self.printed_text())
        self.logger.error.assert_called_once()


if __name__ == "__main__":
    unittest.main()
