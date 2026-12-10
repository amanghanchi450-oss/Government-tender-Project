import logging
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

import feedparser


logger = logging.getLogger(__name__)


def normalize_date(value):
    """Return an ISO date for recognized date values, otherwise None."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (tuple, list)) and len(value) >= 6:
        try:
            return date(*value[:3]).isoformat()
        except (TypeError, ValueError):
            return None

    text = str(value).strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        pass
    try:
        return parsedate_to_datetime(text).date().isoformat()
    except (TypeError, ValueError, OverflowError):
        pass
    for date_format in ("%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d %b %Y"):
        try:
            return datetime.strptime(text, date_format).date().isoformat()
        except ValueError:
            continue
    logger.warning("Could not parse date value %r", text)
    return None


def _valid_http_url(value):
    if not value:
        return None
    url = str(value).strip()
    parsed = urlparse(url)
    return url if parsed.scheme in {"http", "https"} and parsed.netloc else None


def _field(entry, *names):
    for name in names:
        value = entry.get(name)
        if value:
            return str(value).strip()
    return None


def parse_feed(content, feed_url):
    """Parse RSS/Atom bytes into normalized tender records without fabricating fields."""
    parsed = feedparser.parse(content)
    if parsed.bozo:
        logger.warning("Feed %s reported a parsing issue: %s", feed_url, parsed.bozo_exception)

    tenders = []
    for entry in parsed.entries:
        title = _field(entry, "tender_title", "title")
        source_url = _valid_http_url(_field(entry, "link"))
        if not title or not source_url:
            logger.warning("Skipping feed item without a title or valid public link")
            continue

        published = entry.get("published_parsed") or entry.get("updated_parsed")
        published_text = _field(entry, "publication_date", "published", "updated")
        close_text = _field(
            entry, "closing_date", "close_date", "submission_deadline", "deadline"
        )
        tenders.append(
            {
                "title": title,
                "department": _field(entry, "department", "organization", "agency"),
                "reference_number": _field(
                    entry, "reference_number", "tender_reference", "reference"
                ),
                "location": _field(entry, "location", "place"),
                "publication_date": normalize_date(published or published_text),
                "closing_date": normalize_date(close_text),
                "source_url": source_url,
                "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "is_sample": False,
            }
        )
    return tenders
