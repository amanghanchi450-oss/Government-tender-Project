import logging
import os
import sqlite3
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import Flask, abort, flash, make_response, redirect, render_template, request, url_for
import requests

import database
from config import Config
from services.tender_service import (
    build_csv,
    filtered_tenders,
    refresh_tenders,
    sample_records,
    tender_statistics,
)
from services.status_service import (
    CLOSED,
    CLOSING_SOON,
    DATE_REVIEW_REQUIRED,
    OPEN,
    classify_status,
)


def configure_logging(app):
    app.logger.setLevel(logging.INFO)
    log_path = Path(app.config["DATABASE_PATH"]).parent / "app.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if not any(
        isinstance(handler, RotatingFileHandler)
        and getattr(handler, "baseFilename", None) == str(log_path.resolve())
        for handler in app.logger.handlers
    ):
        handler = RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=3)
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        app.logger.addHandler(handler)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    app.config["DATABASE_PATH"] = Path(app.config["DATABASE_PATH"])
    app.config["EXPORT_DIR"] = Path(app.config["EXPORT_DIR"])
    configure_logging(app)

    database.init_db(app.config["DATABASE_PATH"])
    if app.config["SAMPLE_DATA"] and database.count_tenders(app.config["DATABASE_PATH"]) == 0:
        database.upsert_tenders(
            app.config["DATABASE_PATH"], sample_records()
        )
        app.logger.info("Initialized clearly labelled demonstration tender records")

    @app.context_processor
    def provide_status_constants():
        return {
            "OPEN": OPEN,
            "CLOSING_SOON": CLOSING_SOON,
            "CLOSED": CLOSED,
            "DATE_REVIEW_REQUIRED": DATE_REVIEW_REQUIRED,
        }

    @app.get("/")
    def index():
        all_records = database.get_tenders(app.config["DATABASE_PATH"])
        filters = request.args.to_dict()
        records = filtered_tenders(all_records, filters)
        stats = tender_statistics(all_records)
        return render_template(
            "index.html",
            tenders=records,
            stats=stats,
            filters=filters,
            departments=database.distinct_values(app.config["DATABASE_PATH"], "department"),
            locations=database.distinct_values(app.config["DATABASE_PATH"], "location"),
            last_updated=max(
                (record["collected_at"] for record in all_records), default=None
            ),
        )

    @app.get("/tenders")
    def tenders():
        all_records = database.get_tenders(app.config["DATABASE_PATH"])
        filters = request.args.to_dict()
        return render_template(
            "tenders.html",
            tenders=filtered_tenders(all_records, filters),
            filters=filters,
            departments=database.distinct_values(app.config["DATABASE_PATH"], "department"),
            locations=database.distinct_values(app.config["DATABASE_PATH"], "location"),
        )

    @app.get("/tenders/<int:tender_id>")
    def tender_details(tender_id):
        tender = database.get_tender(app.config["DATABASE_PATH"], tender_id)
        if tender is None:
            abort(404)
        tender["status"] = classify_status(tender.get("closing_date"))
        return render_template("tender_details.html", tender=tender)

    @app.post("/collect")
    def collect():
        try:
            count = refresh_tenders(
                app.config["DATABASE_PATH"],
                app.config["TENDER_FEED_URL"],
                app.config["REQUEST_TIMEOUT"],
            )
            flash(f"Collection completed. {count} tender record(s) processed.", "success")
        except (ValueError, requests.RequestException, sqlite3.Error) as exc:
            app.logger.exception("Tender collection failed")
            flash(
                f"Collection failed: {exc}. Previously collected records were preserved.",
                "error",
            )
        return redirect(request.referrer or url_for("index"))

    @app.get("/export/csv")
    def export_csv():
        records = filtered_tenders(
            database.get_tenders(app.config["DATABASE_PATH"]), request.args.to_dict()
        )
        response = make_response(build_csv(records))
        response.headers["Content-Type"] = "text/csv; charset=utf-8"
        response.headers["Content-Disposition"] = 'attachment; filename="tenders.csv"'
        return response

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "5000")),
        debug=False,
    )
