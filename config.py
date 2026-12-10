import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
EXPORT_DIR = BASE_DIR / "exports"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-development-key")
    DATABASE_PATH = Path(os.environ.get("DATABASE_PATH", INSTANCE_DIR / "tenders.db"))
    EXPORT_DIR = Path(os.environ.get("EXPORT_DIR", EXPORT_DIR))
    TENDER_FEED_URL = os.environ.get("TENDER_FEED_URL", "").strip()
    REQUEST_TIMEOUT = float(os.environ.get("REQUEST_TIMEOUT", "15"))
    SAMPLE_DATA = os.environ.get("SAMPLE_DATA", "true").strip().lower() not in {
        "0",
        "false",
        "no",
    }
