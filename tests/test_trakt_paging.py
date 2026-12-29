import json
import math
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlparse

from IMDBTraktSyncer import traktData

DEFAULT_LIMIT = 100
MAX_LIMIT = 250


def movie(number):
    return {
        "type": "movie", "listed_at": "2026-01-01T00:00:00.000Z",
        "rated_at": "2026-01-01T00:00:00.000Z", "rating": 7,
        "movie": {"title": f"Movie {number}", "year": 2000,
                  "ids": {"imdb": f"tt{number:07d}", "trakt": number}},
    }


class FakeTrakt:
    """Pages results the way Trakt documents it: a default size and a silently clamped maximum."""

    def __init__(self, item_count, failing_page=None, send_headers=True):
        self.items = [movie(n) for n in range(item_count)]
        self.failing_page = failing_page
        self.send_headers = send_headers

    def get(self, url, headers=None, params=None, payload=None, max_retries=5):
        query = {key: values[0] for key, values in parse_qs(urlparse(url).query).items()}
        query.update(params or {})
        page = int(query.get("page", 1))
        limit = min(int(query.get("limit", DEFAULT_LIMIT)), MAX_LIMIT)
        if page == self.failing_page:
            return None  # What make_trakt_request returns once its retries run out
        page_headers = {
            "X-Pagination-Page": str(page), "X-Pagination-Limit": str(limit),
            "X-Pagination-Page-Count": str(math.ceil(len(self.items) / limit)),
        }
        body = self.items[(page - 1) * limit:page * limit]
        return mock.Mock(status_code=200, text=json.dumps(body), json=lambda: body,
                         headers=page_headers if self.send_headers else {})


class TraktPagingTest(unittest.TestCase):
    FETCHERS = (traktData.get_trakt_watchlist, traktData.get_trakt_ratings)

    def fetch(self, fetcher, trakt):
        with mock.patch.object(traktData.EH, "make_trakt_request", side_effect=trakt.get):
            return fetcher("user")

    def test_every_item_is_read_once_when_the_list_spans_pages(self):
        for fetcher in self.FETCHERS:
            with self.subTest(fetcher.__name__):
                ids = [item["IMDB_ID"] for item in self.fetch(fetcher, FakeTrakt(577))]
                self.assertEqual(ids, [f"tt{n:07d}" for n in range(577)])

    def test_empty_list_is_read_as_empty(self):
        for fetcher in self.FETCHERS:
            with self.subTest(fetcher.__name__):
                self.assertEqual(self.fetch(fetcher, FakeTrakt(0)), [])

    def test_response_without_paging_headers_is_one_page(self):
        for fetcher in self.FETCHERS:
            with self.subTest(fetcher.__name__):
                self.assertEqual(len(self.fetch(fetcher, FakeTrakt(20, send_headers=False))), 20)

    def test_failed_page_stops_the_sync_instead_of_returning_part_of_the_list(self):
        for fetcher in self.FETCHERS:
            with self.subTest(fetcher.__name__):
                with self.assertRaisesRegex(RuntimeError, "Trakt"):
                    self.fetch(fetcher, FakeTrakt(577, failing_page=2))


if __name__ == "__main__":
    unittest.main()
