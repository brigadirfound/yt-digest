import types
import unittest
from unittest.mock import MagicMock, patch

import yt_digest


class YtDigestTests(unittest.TestCase):
    def test_video_id_formats(self):
        cases = {
            "dQw4w9WgXcQ": "dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ": "dQw4w9WgXcQ",
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=42s": "dQw4w9WgXcQ",
            "https://www.youtube.com/shorts/AbCdEf123_-": "AbCdEf123_-",
            "https://www.youtube.com/embed/12345678901": "12345678901",
            "not-a-valid-url": None,
            "": None,
        }
        for raw, expected in cases.items():
            self.assertEqual(yt_digest.video_id(raw), expected)

    def test_fmt_timestamp(self):
        self.assertEqual(yt_digest.fmt(0), "00:00")
        self.assertEqual(yt_digest.fmt(5.9), "00:05")
        self.assertEqual(yt_digest.fmt(65), "01:05")
        self.assertEqual(yt_digest.fmt(3605), "60:05")

    def test_fetch_groups_by_30_second_chunks(self):
        snippets = [
            types.SimpleNamespace(start=0.0, text="Привет"),
            types.SimpleNamespace(start=12.0, text="мир\nвторая строка"),
            types.SimpleNamespace(start=31.0, text="конец первого блока"),
            types.SimpleNamespace(start=35.0, text="начало второго"),
        ]
        api = MagicMock()
        api.fetch.return_value = snippets

        out = yt_digest.fetch("dQw4w9WgXcQ", api)
        lines = out.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], "[00:00] Привет мир вторая строка конец первого блока")
        self.assertEqual(lines[1], "[00:35] начало второго")

    def test_search_parses_ids_and_filters_min_views(self):
        fake_html = (
            'prefix"videoRenderer":{"videoId":"aaaaaaaaaaa","viewCountText":{"simpleText":"12 500 просмотров"}}'
            'mid"videoRenderer":{"videoId":"bbbbbbbbbbb","viewCountText":{"simpleText":"800 просмотров"}}'
            'mid"videoRenderer":{"videoId":"aaaaaaaaaaa","viewCountText":{"simpleText":"12 500 просмотров"}}'
            'mid"videoRenderer":{"videoId":"ccccccccccc","viewCountText":{"simpleText":"45 000 views"}}'
        )
        fake_resp = MagicMock(text=fake_html)
        with patch.object(yt_digest.requests, "get", return_value=fake_resp):
            ids = yt_digest.search("test", n=5, sort="rel", min_views=10000)
        self.assertEqual(ids, ["aaaaaaaaaaa", "ccccccccccc"])
        self.assertEqual(yt_digest.VIEWS["aaaaaaaaaaa"], "12 500 просмотров")


if __name__ == "__main__":
    unittest.main()
