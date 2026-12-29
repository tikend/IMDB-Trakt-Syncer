import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import urlparse

from IMDBTraktSyncer import authTrakt, verifyCredentials

TOKENS = {"access_token": "new-access", "refresh_token": "new-refresh", "expires_in": 604800}
DEVICE = {
    "device_code": "device", "user_code": "ABCD1234",
    "verification_url": "https://trakt.tv/activate", "expires_in": 600, "interval": 5,
}


def reply(status, body=None):
    response = mock.Mock(status_code=status, headers={})
    response.json.return_value = body
    return response


class TraktLoginTest(unittest.TestCase):
    def setUp(self):
        self.device_token_replies = [reply(200, TOKENS)]
        self.requested_urls = []
        self.payloads = []
        for patcher in (
            mock.patch("requests.post", side_effect=self.fake_post),
            mock.patch("time.sleep"),
            mock.patch("builtins.print"),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def fake_post(self, url, json=None, **_):
        self.requested_urls.append(url)
        self.payloads.append(json)
        if url.endswith("/oauth/device/code"):
            return reply(200, DEVICE)
        if url.endswith("/oauth/device/token"):
            return self.device_token_replies.pop(0)
        return reply(200, TOKENS)

    def assert_only_auth_host_used(self):
        self.assertEqual({urlparse(url).hostname for url in self.requested_urls}, {"auth.trakt.tv"})

    def test_new_login_only_uses_the_auth_host(self):
        self.assertEqual(authTrakt.authenticate("id", "secret")[:2], ("new-access", "new-refresh"))
        self.assert_only_auth_host_used()

    def test_token_refresh_only_uses_the_auth_host(self):
        self.assertEqual(authTrakt.authenticate("id", "secret", "old")[:2], ("new-access", "new-refresh"))
        self.assert_only_auth_host_used()

    def test_login_keeps_waiting_until_the_user_approves(self):
        self.device_token_replies = [reply(400), reply(400), reply(200, TOKENS)]
        self.assertEqual(authTrakt.authenticate("id", "secret")[0], "new-access")

    def test_login_stops_when_the_user_denies_access(self):
        self.device_token_replies = [reply(418)]
        with self.assertRaisesRegex(RuntimeError, "denied"):
            authTrakt.authenticate("id", "secret")

    def test_app_without_a_secret_never_sends_one(self):
        authTrakt.authenticate("id", "")
        authTrakt.authenticate("id", "", "old")
        self.assertFalse([p for p in self.payloads if "client_secret" in p])

    def test_existing_secret_is_still_sent(self):
        authTrakt.authenticate("id", "secret", "old")
        self.assertEqual(self.payloads[-1]["client_secret"], "secret")

    def test_first_run_does_not_ask_for_a_secret(self):
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(verifyCredentials, "__file__", str(Path(directory, "module.py"))), \
                mock.patch("builtins.input", return_value="typed") as asked:
            credentials = verifyCredentials.prompt_get_credentials()
        self.assertEqual(credentials, ("typed", "", "new-access", "new-refresh", "typed", "typed"))
        self.assertFalse([c for c in asked.call_args_list if "secret" in c.args[0].lower()])


if __name__ == "__main__":
    unittest.main()
