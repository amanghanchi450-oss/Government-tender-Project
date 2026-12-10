from datetime import date, datetime


OPEN = "OPEN"
CLOSING_SOON = "CLOSING SOON"
CLOSED = "CLOSED"
DATE_REVIEW_REQUIRED = "DATE REVIEW REQUIRED"
CLOSING_SOON_DAYS = 7


def classify_status(closing_date, today=None):
    if not closing_date:
        return DATE_REVIEW_REQUIRED
    try:
        closing = (
            closing_date
            if isinstance(closing_date, date)
            else datetime.fromisoformat(str(closing_date)).date()
        )
    except (TypeError, ValueError):
        return DATE_REVIEW_REQUIRED

    reference_date = today or date.today()
    if isinstance(reference_date, datetime):
        reference_date = reference_date.date()
    days_remaining = (closing - reference_date).days
    if days_remaining < 0:
        return CLOSED
    if days_remaining <= CLOSING_SOON_DAYS:
        return CLOSING_SOON
    return OPEN
