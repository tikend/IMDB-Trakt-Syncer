import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

from IMDBTraktSyncer import checkVersion


class UpdateNoticeTest(unittest.TestCase):
    def notice(self, installed, published):
        page = io.BytesIO(f'[project]\nname = "IMDBTraktSyncer"\nversion = "{published}"\n'.encode())
        output = io.StringIO()
        with mock.patch.object(checkVersion, "get_installed_version", return_value=installed), \
                mock.patch("urllib.request.urlopen", return_value=page) as urlopen, \
                redirect_stdout(output):
            checkVersion.checkVersion()
        self.assertIn("tikend/IMDB-Trakt-Syncer", urlopen.call_args.args[0])
        return output.getvalue()

    def test_newer_version_points_to_the_fork_not_pypi(self):
        text = self.notice("3.7.0", "3.8.0")
        self.assertIn("pip install --upgrade git+https://github.com/tikend/IMDB-Trakt-Syncer.git", text)
        self.assertNotIn("RileyXX", text)

    def test_current_version_prints_nothing(self):
        self.assertEqual(self.notice("3.7.0", "3.7.0"), "")


if __name__ == "__main__":
    unittest.main()
