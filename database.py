import hashlib
import logging
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS tenders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    record_key TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    department TEXT,
    reference_number TEXT,
    location TEXT,
    publication_date TEXT,
    closing_date TEXT,
    source_url TEXT,
    collected_at TEXT NOT NULL,
    is_sample INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_tenders_closing_date ON tenders(closing_date);
CREATE INDEX IF NOT EXISTS idx_tenders_department ON tenders(department);
"""

TENDER_FIELDS = (
    "title",
    "department",
    "reference_number",
    "location",
    "publication_date",
    "closing_date",
    "source_url",
)


def _record_key(tender):
    identity = tender.get("reference_number") or tender.get("source_url")
    if not identity:
        identity = "|".join(
            str(tender.get(field) or "").strip().casefold()
            for field in ("title", "department", "location", "closing_date")
        )
    sample_marker = "sample" if tender.get("is_sample") else "live"
    return hashlib.sha256(f"{sample_marker}|{identity}".encode("utf-8")).hexdigest()


@contextmanager
def _connection(database_path):
    connection = sqlite3.connect(str(database_path))
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db(database_path):
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _connection(path) as connection:
        connection.executescript(SCHEMA)
    logger.info("SQLite database initialized at %s", path)


def upsert_tenders(database_path, tenders):
    """Insert or update valid tender records; return the number processed."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    count = 0
    with _connection(database_path) as connection:
        for tender in tenders:
            title = str(tender.get("title") or "").strip()
            if not title:
                logger.warning("Skipping a tender record without a title")
                continue
            row = {field: tender.get(field) for field in TENDER_FIELDS}
            row["title"] = title
            row["collected_at"] = tender.get("collected_at") or now
            row["is_sample"] = int(bool(tender.get("is_sample", False)))
            row["record_key"] = _record_key({**row, **tender})
            connection.execute(
                """
                INSERT INTO tenders (
                    record_key, title, department, reference_number, location,
                    publication_date, closing_date, source_url, collected_at, is_sample
                ) VALUES (
                    :record_key, :title, :department, :reference_number, :location,
                    :publication_date, :closing_date, :source_url, :collected_at, :is_sample
                )
                ON CONFLICT(record_key) DO UPDATE SET
                    title = excluded.title,
                    department = excluded.department,
                    reference_number = excluded.reference_number,
                    location = excluded.location,
                    publication_date = excluded.publication_date,
                    closing_date = excluded.closing_date,
                    source_url = excluded.source_url,
                    collected_at = excluded.collected_at
                """,
                row,
            )
            count += 1
    logger.info("Processed %s tender record(s)", count)
    return count


def get_tenders(database_path):
    with _connection(database_path) as connection:
        rows = connection.execute(
            "SELECT * FROM tenders ORDER BY closing_date IS NULL, closing_date, id DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def get_tender(database_path, tender_id):
    with _connection(database_path) as connection:
        row = connection.execute(
            "SELECT * FROM tenders WHERE id = ?", (tender_id,)
        ).fetchone()
    return dict(row) if row else None


def count_tenders(database_path):
    with _connection(database_path) as connection:
        return connection.execute("SELECT COUNT(*) FROM tenders").fetchone()[0]


def distinct_values(database_path, field):
    if field not in {"department", "location"}:
        raise ValueError(f"Unsupported filter field: {field}")
    with _connection(database_path) as connection:
        rows = connection.execute(
            f"SELECT DISTINCT {field} FROM tenders "
            f"WHERE {field} IS NOT NULL AND TRIM({field}) != '' ORDER BY {field}"
        ).fetchall()
    return [row[0] for row in rows]
