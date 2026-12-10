# Government Tender Tracker

A Flask application for organizing tender notices from public RSS/Atom feeds. It stores records in SQLite, labels demonstration records clearly, classifies deadlines, supports filtering, and exports CSV.

**Student:** Amanbhai Siddikbhai Ghanchi  
**Enrollment number:** 2024010568  
**Project type:** Public web data collection

## Important data note

The application starts with fictional, clearly labelled `[SAMPLE]` records so the dashboard is useful before a source is configured. They have no source links and must not be treated as real notices. Configure a public official RSS/Atom feed to collect live records. Collection does not log in, bypass CAPTCHA, or evade access restrictions. Verify every notice at its official source.

## Requirements

- Python 3.10 or later
- Internet access only when installing dependencies or collecting from a feed

## Install and run

From the project directory, create and activate a virtual environment, then install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000>.

The SQLite database and application log are created automatically in `instance/`. The `exports/` folder is reserved for optional saved exports; CSV downloads are generated on demand.

## Configure a public source

Set `TENDER_FEED_URL` to an official, publicly accessible RSS or Atom feed URL before starting the application. For example, in PowerShell:

```powershell
$env:TENDER_FEED_URL = "https://official-government-domain.example/public-tenders.xml"
python app.py
```

Replace the example with a feed documented by the relevant government portal. Use only a URL whose public use is permitted. The collector uses a 15-second timeout by default; change it with `REQUEST_TIMEOUT`. If a feed is unavailable, the application reports the error and retains all previously collected records.

Feed items need a title and a valid HTTP(S) notice link. Standard RSS/Atom title, link, and publication date fields are recognized, together with common custom fields for department, reference number, location, and closing date. Missing information remains blank; unrecognized dates are marked for review. The dashboard's **Collect latest** button requests the configured feed.

## Features

- Dashboard totals and OPEN, CLOSING SOON, CLOSED, and DATE REVIEW REQUIRED classifications
- Search, department, location, keyword, and closing-date range filters
- Tender details with a link to the original public notice when supplied
- CSV export containing source URLs, collection timestamps, and a sample indicator
- SQLite de-duplication, structured logging, and preservation of records after failed collection

Closing dates within seven days (including today) are classified as CLOSING SOON. A missing or invalid closing date is DATE REVIEW REQUIRED.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Configuration

| Environment variable | Default | Purpose |
|---|---|---|
| `TENDER_FEED_URL` | unset | Public RSS/Atom source URL |
| `DATABASE_PATH` | `instance/tenders.db` | SQLite database location |
| `REQUEST_TIMEOUT` | `15` | Feed request timeout in seconds |
| `SAMPLE_DATA` | `true` | Add fictional demonstration records when the database is empty |
| `SECRET_KEY` | development-only value | Flask session signing key; set a private key for deployment |
| `PORT` | `5000` | Local Flask server port |

This built-in Flask server is intended for local development and demonstration, not production hosting.
