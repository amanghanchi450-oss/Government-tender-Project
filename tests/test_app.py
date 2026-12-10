import logging
import tempfile
import unittest
from logging.handlers import RotatingFileHandler
from pathlib import Path
from unittest.mock import patch

import requests

from app import create_app


class FlaskApplicationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-key",
                "DATABASE_PATH": root / "tenders.sqlite",
                "EXPORT_DIR": root / "exports",
                "SAMPLE_DATA": True,
                "TENDER_FEED_URL": "",
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        test_root = Path(self.temp_dir.name).resolve()
        for handler in list(logging.getLogger("app").handlers):
            if (
                isinstance(handler, RotatingFileHandler)
                and Path(handler.baseFilename).parent == test_root
            ):
                logging.getLogger("app").removeHandler(handler)
                handler.close()
        self.temp_dir.cleanup()

    def test_dashboard_and_detail_pages_render_sample_records(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Demonstration data is included", response.data)
        self.assertIn(b"[SAMPLE]", response.data)

        details = self.client.get("/tenders/1")
        self.assertEqual(details.status_code, 200)
        self.assertIn(b"Demonstration record", details.data)

    def test_csv_export_includes_sample_marker_and_source_column(self):
        response = self.client.get("/export/csv")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Official Source URL", response.data)
        self.assertIn(b"Demonstration Sample", response.data)
        self.assertIn(b"YES", response.data)

    def test_collection_failure_does_not_remove_existing_records(self):
        with patch(
            "services.tender_service.collect_tenders",
            side_effect=requests.ConnectionError("feed unavailable"),
        ):
            response = self.client.post("/collect", follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Previously collected records were preserved", response.data)
        self.assertIn(b"[SAMPLE]", response.data)


if __name__ == "__main__":
    unittest.main()
