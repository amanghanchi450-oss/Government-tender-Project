import tempfile
import unittest
from pathlib import Path

from database import get_tenders, init_db, upsert_tenders


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "nested" / "test.sqlite"
        init_db(self.database_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_upsert_prevents_duplicate_reference_records(self):
        record = {
            "title": "Public road maintenance",
            "reference_number": "REF-01",
            "source_url": "https://procurement.example.gov/notice/1",
        }
        upsert_tenders(self.database_path, [record])
        upsert_tenders(self.database_path, [{**record, "title": "Updated title"}])

        tenders = get_tenders(self.database_path)
        self.assertEqual(len(tenders), 1)
        self.assertEqual(tenders[0]["title"], "Updated title")

    def test_missing_title_is_skipped(self):
        count = upsert_tenders(self.database_path, [{"department": "Public Works"}])
        self.assertEqual(count, 0)
        self.assertEqual(get_tenders(self.database_path), [])


if __name__ == "__main__":
    unittest.main()
