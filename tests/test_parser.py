import unittest

from scraper.parser import normalize_date, parse_feed


class FeedParserTests(unittest.TestCase):
    def test_extracts_only_feed_provided_public_fields(self):
        feed = b"""<?xml version="1.0"?>
        <rss version="2.0"><channel><title>Notices</title><item>
          <title>Road repair notice</title>
          <link>https://notice.example/17</link>
          <pubDate>Wed, 09 Dec 2026 10:00:00 GMT</pubDate>
          <department>Public Works</department>
          <reference_number>REF-17</reference_number>
          <location>District 1</location>
          <closing_date>2026-12-30</closing_date>
        </item></channel></rss>"""

        [tender] = parse_feed(feed, "https://feed.example/public.xml")

        self.assertEqual(tender["title"], "Road repair notice")
        self.assertEqual(tender["department"], "Public Works")
        self.assertEqual(tender["reference_number"], "REF-17")
        self.assertEqual(tender["publication_date"], "2026-12-09")
        self.assertEqual(tender["closing_date"], "2026-12-30")
        self.assertFalse(tender["is_sample"])

    def test_ignores_invalid_notice_links_and_dates(self):
        feed = b"""<rss version="2.0"><channel><item>
          <title>Unlinked notice</title>
          <link>javascript:alert(1)</link>
        </item></channel></rss>"""

        self.assertEqual(parse_feed(feed, "https://feed.example/public.xml"), [])
        self.assertIsNone(normalize_date("not a date"))


if __name__ == "__main__":
    unittest.main()
