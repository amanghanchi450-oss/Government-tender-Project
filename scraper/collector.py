import logging
from urllib.parse import urlparse

import requests

from scraper.parser import parse_feed


logger = logging.getLogger(__name__)

USER_AGENT = "GovernmentTenderTracker/1.0 (public RSS feed reader)"


def collect_tenders(feed_url, timeout=15):
    """Fetch a configured public RSS/Atom feed; never attempts authenticated access."""
    parsed_url = urlparse(feed_url or "")
    if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
        raise ValueError("Configure a valid public HTTP(S) RSS/Atom feed URL first.")

    logger.info("Fetching configured public tender feed: %s", feed_url)
    response = requests.get(
        feed_url,
        timeout=timeout,
        headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/atom+xml, application/xml"},
    )
    response.raise_for_status()
    return parse_feed(response.content, feed_url)
