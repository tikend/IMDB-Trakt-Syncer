import os
import tempfile
import unittest
from unittest import mock

from IMDBTraktSyncer import imdbData

DOWNLOAD_NAME = "d32ff495.csv"


class ExportDownloadTest(unittest.TestCase):
    """Windows can keep a finished download locked for a moment (Chrome or antivirus)."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.now = 0
        self.real_replace = os.replace

    def sleep(self, seconds):
        self.now += seconds

    def download(self, locked_seconds):
        def click(script, *args):
            if "click" in script:
                with open(os.path.join(self.folder, DOWNLOAD_NAME), "w") as file:
                    file.write("ratings")

        def replace(source, target):
            if self.now < locked_seconds:
                raise PermissionError(13, "used by another process")
            self.real_replace(source, target)

        section = mock.Mock(text="Your ratings")
        driver = mock.Mock()
        driver.execute_script.side_effect = click
        wait = mock.Mock()
        wait.until.return_value = [section]
        with mock.patch.object(imdbData.EH, "get_page_with_retries",
                               return_value=(True, 200, "", driver, wait)), \
                mock.patch.object(imdbData.EC, "visibility_of"), \
                mock.patch("os.replace", side_effect=replace), \
                mock.patch("time.sleep", side_effect=self.sleep), \
                mock.patch("time.monotonic", side_effect=lambda: self.now):
            imdbData.download_imdb_exports(driver, wait, self.folder, False, True, False, False, False)

    def test_waits_until_the_download_is_released(self):
        self.download(locked_seconds=5)
        self.assertEqual(os.listdir(self.folder), ["ratings.csv"])

    def test_stops_when_the_download_stays_locked(self):
        with self.assertRaises(RuntimeError) as caught:
            self.download(locked_seconds=10_000)
        self.assertIsInstance(caught.exception.__cause__, PermissionError)
        self.assertTrue(20 <= self.now <= 60, self.now)
        self.assertEqual(os.listdir(self.folder), [DOWNLOAD_NAME])


if __name__ == "__main__":
    unittest.main()
