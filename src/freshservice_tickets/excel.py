"""Read tickets from an Excel sheet."""
from dataclasses import dataclass

import pandas as pd

# Freshservice's own numbers
STATUS_OPEN = 2
SOURCE_PHONE = 3
PRIORITY_LOW = 1

TEXT_COLUMNS = ["netid", "title", "description", "resolution", "service"]
COLUMNS = [*TEXT_COLUMNS, "date", "responder_id", "group_id", "status", "source"]


@dataclass
class TicketRow:
    row_number: int  # as shown in Excel
    netid: str
    payload: dict
    final_status: int


def read_sheet(path, sheet="Sheet1"):
    df = pd.read_excel(path, sheet_name=sheet, engine="openpyxl", dtype={name: str for name in TEXT_COLUMNS})
    missing = [name for name in COLUMNS if name not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in {sheet}: {', '.join(missing)}")
    return df


def build_ticket(row, row_number, email_domain):
    """Turn one Excel row into a ticket. Raises ValueError if the row can't be used."""
    text = {name: "" if pd.isna(row[name]) else row[name].strip() for name in TEXT_COLUMNS}
    for name in ("netid", "title"):
        if not text[name]:
            raise ValueError(f"{name} is empty")

    date = pd.to_datetime(row["date"], errors="coerce")
    date_text = "Unknown Date" if pd.isna(date) else date.strftime("%A, %B %d, %Y")
    payload = {
        "subject": text["title"],
        "description": f"Date: {date_text}\n\n{text['description']}",
        "email": f"{text['netid']}@{email_domain}",
        "status": STATUS_OPEN,  # the final status is set after creation
        "priority": PRIORITY_LOW,
        "source": _number(row, "source", SOURCE_PHONE),
        "group_id": _number(row, "group_id"),
        "responder_id": _number(row, "responder_id"),
        # These names must match the custom fields in your Freshservice account.
        "custom_fields": {
            "csu_id": text["netid"],
            "issue_field_test": text["service"],
            "resolution": text["resolution"],
        },
    }
    return TicketRow(row_number, text["netid"], payload, _number(row, "status", STATUS_OPEN))


def _number(row, name, default=None):
    if pd.isna(row[name]):
        return default
    try:
        return int(row[name])
    except ValueError:
        raise ValueError(f"{name} must be a whole number, not '{row[name]}'") from None
