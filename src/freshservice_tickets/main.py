"""Create tickets from an Excel file: python -m freshservice_tickets.main tickets.xlsx"""
import argparse
import json

from freshservice_tickets.client import FreshserviceClient, FreshserviceError
from freshservice_tickets.config import ConfigError, load_settings
from freshservice_tickets.excel import STATUS_OPEN, build_ticket, read_sheet


def process(df, client, email_domain):
    """Create a ticket for each row. With no client, only show them. Returns the number of problems."""
    problems = 0
    for row_number, (_, row) in enumerate(df.iterrows(), start=2):  # Excel row 1 is the header
        try:
            ticket = build_ticket(row, row_number, email_domain)
        except ValueError as error:
            print(f"❌ Row {row_number}: skipped, {error}")
            problems += 1
            continue
        if client is None:
            print(f"Row {row_number}, final status {ticket.final_status}:\n{json.dumps(ticket.payload, indent=2)}")
            continue

        try:
            ticket_id = client.create_ticket(ticket.payload)
        except FreshserviceError as error:
            print(f"❌ Row {row_number}: ticket not created for {ticket.netid}. {error}")
            problems += 1
            continue
        print(f"✅ Row {row_number}: created ticket {ticket_id} for {ticket.netid}")

        if ticket.final_status != STATUS_OPEN:
            try:
                client.update_status(ticket_id, ticket.final_status)
            except FreshserviceError as error:
                print(f"⚠️ Row {row_number}: ticket {ticket_id} exists, but its status was not updated. {error}")
                problems += 1
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="Excel file (.xlsx or .xlsm)")
    parser.add_argument("--sheet", default="Sheet1")
    parser.add_argument("--dry-run", action="store_true", help="show the tickets without creating them")
    args = parser.parse_args(argv)

    try:
        settings = load_settings()
        df = read_sheet(args.file, args.sheet)
    except (ConfigError, OSError, ValueError) as error:
        parser.error(str(error))

    client = None if args.dry_run else FreshserviceClient(settings.domain, settings.api_key)
    problems = process(df, client, settings.email_domain)
    print(f"\nFinished {len(df)} rows with {problems} problem(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
