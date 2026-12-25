# Freshservice Ticket Automation

Create IT support tickets in [Freshservice](https://www.freshworks.com/freshservice/)
in bulk from an Excel file, instead of typing them in one by one.

For each row, the program:

1. Creates a ticket through the Freshservice API.
2. Sets it to the status in the sheet, for example Closed.
3. Reports the result. A bad row is skipped and the rest continue.

## Setup

Needs Python 3.10 or newer. Run these from the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Then fill in `.env`:

| Setting | What it is |
|---|---|
| `FRESHSERVICE_DOMAIN` | Your Freshservice address, such as `yourcompany.freshservice.com` |
| `FRESHSERVICE_API_KEY` | The API key from your Freshservice profile settings |
| `REQUESTER_EMAIL_DOMAIN` | Added to each `netid` to make the requester's email |

## Excel format

The sheet must be named `Sheet1` (or use `--sheet`) and have all of these columns:

| Column | Required value? | Meaning |
|---|---|---|
| `netid` | Yes | The requester's username |
| `title` | Yes | Ticket subject |
| `description` | No | What happened |
| `date` | No | Added to the top of the description |
| `service` | No | Affected service |
| `resolution` | No | How it was solved |
| `status` | No | 2 Open (default), 3 Pending, 4 Resolved, 5 Closed |
| `source` | No | 1 Email, 2 Portal, 3 Phone (default) |
| `group_id` | No | ID of the support group |
| `responder_id` | No | ID of the agent |

`netid`, `service` and `resolution` are also saved in the custom fields `csu_id`,
`issue_field_test` and `resolution`. If your account uses other names, change
them in `src/freshservice_tickets/excel.py`.

## Run

Check the tickets first. This creates nothing:

```bash
python -m freshservice_tickets.main tickets.xlsx --dry-run
```

Then create them:

```bash
python -m freshservice_tickets.main tickets.xlsx
```

**Running the same file twice creates every ticket twice.** If some rows fail,
make a new file with only those rows before you try again.

## Test

```bash
pytest
```

The tests never contact Freshservice.

## Project layout

| Path | Contents |
|---|---|
| `src/freshservice_tickets/main.py` | Command line program |
| `src/freshservice_tickets/excel.py` | Reads the sheet and builds tickets |
| `src/freshservice_tickets/client.py` | Calls the Freshservice API |
| `src/freshservice_tickets/config.py` | Reads settings from `.env` |
| `tests/` | Tests |

`.env` and Excel files are in `.gitignore`, because they hold your API key and
people's details.

## Ideas for later

- Remember which rows are done, so a file can be run again safely
- Slow down automatically when Freshservice limits requests
- A web page for uploading files

## Branches

- `main`: stable code
- `development`: finished work is merged and tested here first

Create a branch from `development` for each change and open a pull request into
`development`. When it is tested, open one from `development` to `main`.
