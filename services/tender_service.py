import csv
import io
import logging
from datetime import date, timedelta

from database import get_tenders, upsert_tenders
from scraper.collector import collect_tenders
from services.status_service import (
    CLOSED,
    CLOSING_SOON,
    OPEN,
    classify_status,
)


logger = logging.getLogger(__name__)


def refresh_tenders(database_path, feed_url, timeout):
    """Collect and save a feed atomically after a successful fetch and parse."""
    tenders = collect_tenders(feed_url, timeout)
    if not tenders:
        logger.info("The configured feed contained no usable tender records")
        return 0
    return upsert_tenders(database_path, tenders)


def filtered_tenders(records, filters, today=None):
    today = today or date.today()
    search = (filters.get("search") or "").strip().casefold()
    department = (filters.get("department") or "").strip().casefold()
    location = (filters.get("location") or "").strip().casefold()
    keyword = (filters.get("keyword") or "").strip().casefold()
    closing_from = filters.get("closing_from") or ""
    closing_to = filters.get("closing_to") or ""
    status_filter = (filters.get("status") or "").strip().upper()

    results = []
    for tender in records:
        searchable = " ".join(
            str(tender.get(field) or "")
            for field in ("title", "department", "reference_number", "location", "source_url")
        ).casefold()
        if search and search not in searchable:
            continue
        if keyword and keyword not in searchable:
            continue
        if department and (tender.get("department") or "").casefold() != department:
            continue
        if location and (tender.get("location") or "").casefold() != location:
            continue

        closing = tender.get("closing_date") or ""
        if closing_from and (not closing or closing < closing_from):
            continue
        if closing_to and (not closing or closing > closing_to):
            continue

        status = classify_status(closing, today)
        if status_filter and status != status_filter:
            continue
        results.append({**tender, "status": status})
    return results


def tender_statistics(records, today=None):
    items = filtered_tenders(records, {}, today)
    statuses = [item["status"] for item in items]
    return {
        "total": len(items),
        "open": statuses.count(OPEN),
        "closing_soon": statuses.count(CLOSING_SOON),
        "closed": statuses.count(CLOSED),
    }


def build_csv(records):
    output = io.StringIO(newline="")
    columns = [
        ("title", "Tender Title"),
        ("department", "Department"),
        ("reference_number", "Tender Reference Number"),
        ("location", "Location"),
        ("publication_date", "Publication Date"),
        ("closing_date", "Closing Date"),
        ("source_url", "Official Source URL"),
        ("collected_at", "Collection Timestamp"),
        ("is_sample", "Demonstration Sample"),
    ]
    writer = csv.DictWriter(output, fieldnames=[label for _, label in columns])
    writer.writeheader()
    for record in records:
        writer.writerow(
            {
                label: (
                    "YES" if key == "is_sample" and record.get(key) else
                    "NO" if key == "is_sample" else
                    record.get(key) or ""
                )
                for key, label in columns
            }
        )
    return output.getvalue()


def sample_records():
    today = date.today()
    return [
        {
            "title": "[SAMPLE] Road resurfacing works - demonstration record",
            "department": "Sample Public Works Department",
            "reference_number": "SAMPLE-ROAD-001",
            "location": "Demonstration District A",
            "publication_date": (today - timedelta(days=4)).isoformat(),
            "closing_date": (today + timedelta(days=3)).isoformat(),
            "source_url": None,
            "is_sample": True,
        },
        {
            "title": "[SAMPLE] School building maintenance - demonstration record",
            "department": "Sample Education Department",
            "reference_number": "SAMPLE-EDU-002",
            "location": "Demonstration District B",
            "publication_date": (today - timedelta(days=6)).isoformat(),
            "closing_date": (today + timedelta(days=18)).isoformat(),
            "source_url": None,
            "is_sample": True,
        },
        {
            "title": "[SAMPLE] Water pipeline inspection - demonstration record",
            "department": "Sample Water Resources Department",
            "reference_number": "SAMPLE-WATER-003",
            "location": "Demonstration District A",
            "publication_date": (today - timedelta(days=20)).isoformat(),
            "closing_date": (today - timedelta(days=2)).isoformat(),
            "source_url": None,
            "is_sample": True,
        },
        {
            "title": "[SAMPLE] Office supplies - date needs verification",
            "department": "Sample General Administration",
            "reference_number": "SAMPLE-ADMIN-004",
            "location": "Demonstration District C",
            "publication_date": (today - timedelta(days=1)).isoformat(),
            "closing_date": None,
            "source_url": None,
            "is_sample": True,
        },
    ]


__all__ = [
    "build_csv",
    "filtered_tenders",
    "get_tenders",
    "refresh_tenders",
    "sample_records",
    "tender_statistics",
    "upsert_tenders",
]
