import unittest
from unittest import mock

from selenium.webdriver.support.ui import WebDriverWait

from IMDBTraktSyncer import checkChrome, errorHandling

CHALLENGE_LOADING = (202, "")
CHALLENGE_WITHOUT_TITLE = (405, "")
CHALLENGE = (405, "Let's confirm you are human")
OLD_CHALLENGE = (405, "Human Verification")
HOMEPAGE = (200, "IMDb: Ratings, Reviews, and Where to Watch")


class FakeChrome:
    """Shows each page for a number of seconds, then moves to the next; the last page stays."""

    current_url = "https://www.imdb.com/"
    window_handles = ["main"]
    switch_to = mock.Mock()
    _syncer_chrome_options = mock.Mock(arguments=[])

    def __init__(self, *pages):
        self.pages = pages
        self.now = 0

    def sleep(self, seconds):
        self.now += seconds

    @property
    def page(self):
        elapsed = self.now
        for page, seconds in self.pages[:-1]:
            if elapsed < seconds:
                return page
            elapsed -= seconds
        return self.pages[-1][0]

    @property
    def title(self):
        return self.page[1]

    def get(self, url):
        pass

    def maximize_window(self):
        pass

    def execute_script(self, script):
        if "readyState" in script:
            return "complete"
        return self.page[0] if script.strip().startswith("return") else True


class ImdbVerificationTest(unittest.TestCase):
    def load(self, *pages):
        chrome = FakeChrome(*pages)
        with mock.patch("time.sleep", side_effect=chrome.sleep), \
                mock.patch("time.monotonic", side_effect=lambda: chrome.now), \
                mock.patch("time.time", side_effect=lambda: chrome.now), \
                mock.patch("builtins.print") as printed:
            result = errorHandling.get_page_with_retries(chrome.current_url, chrome, WebDriverWait(chrome, 10))
        text = " ".join(str(call.args[0]) for call in printed.call_args_list)
        return result[0], result[1], text

    def test_waits_for_the_user_to_complete_the_check(self):
        for challenge in (CHALLENGE, OLD_CHALLENGE):
            with self.subTest(challenge[1]):
                success, status, text = self.load((CHALLENGE_LOADING, 3), (challenge, 60), (HOMEPAGE, 0))
                self.assertEqual((success, status), (True, 200))
                self.assertIn("Complete the", text)
                self.assertIn("Verification passed", text)

    def test_waits_for_the_user_when_the_check_has_no_title_yet(self):
        for before in ([], [(CHALLENGE_LOADING, 3)]):
            with self.subTest(before=before):
                success, status, text = self.load(
                    *before, (CHALLENGE_WITHOUT_TITLE, 1), (CHALLENGE, 60), (HOMEPAGE, 0))
                self.assertEqual((success, status), (True, 200))
                self.assertIn("Verification passed", text)

    def test_check_that_passes_by_itself_does_not_ask_the_user(self):
        success, status, text = self.load((CHALLENGE_LOADING, 3), (HOMEPAGE, 0))
        self.assertEqual((success, status, text), (True, 200, ""))

    def test_normal_page_loads_without_waiting(self):
        self.assertEqual(self.load((HOMEPAGE, 0)), (True, 200, ""))

    def test_chrome_is_visible_because_imdb_blocks_hidden_chrome(self):
        self.assertEqual(checkChrome.get_browser_type(), ("chrome", False))


if __name__ == "__main__":
    unittest.main()
