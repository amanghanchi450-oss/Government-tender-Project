import unittest
from datetime import date, timedelta

from services.status_service import (
    CLOSED,
    CLOSING_SOON,
    DATE_REVIEW_REQUIRED,
    OPEN,
    classify_status,
)


class TenderStatusTests(unittest.TestCase):
    def test_classifies_open_closing_soon_and_closed(self):
        today = date(2026, 12, 10)
        self.assertEqual(classify_status("2026-12-20", today), OPEN)
        self.assertEqual(classify_status("2026-12-17", today), CLOSING_SOON)
        self.assertEqual(classify_status("2026-12-09", today), CLOSED)

    def test_missing_or_invalid_date_requires_review(self):
        self.assertEqual(classify_status(None), DATE_REVIEW_REQUIRED)
        self.assertEqual(classify_status("not a date"), DATE_REVIEW_REQUIRED)

    def test_date_today_is_closing_soon(self):
        today = date.today()
        self.assertEqual(classify_status(today.isoformat(), today), CLOSING_SOON)


if __name__ == "__main__":
    unittest.main()
