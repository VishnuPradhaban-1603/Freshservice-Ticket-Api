from unittest.mock import Mock

import pandas as pd
import pytest
import requests

from freshservice_tickets import main as program
from freshservice_tickets.client import FreshserviceClient, FreshserviceError
from freshservice_tickets.excel import build_ticket, read_sheet

ROW = {"netid": "00123", "title": "Printer", "description": "Paper jam", "resolution": "Fixed",
       "service": "Printing", "date": "2025-02-25", "responder_id": 7, "group_id": None,
       "status": 5, "source": None}


def make_client(status=201, body=None):
    client = FreshserviceClient("test.freshservice.com", "key")
    reply = Mock(ok=status < 400, status_code=status, text="details", json=lambda: body)
    client.session.request = Mock(return_value=reply)
    return client


@pytest.fixture
def excel_file(tmp_path):
    path = tmp_path / "tickets.xlsx"
    pd.DataFrame([ROW, {**ROW, "netid": None}, {**ROW, "status": 2}]).to_excel(path, sheet_name="Sheet1", index=False)
    return path


def test_read_sheet_keeps_leading_zeros(excel_file):
    assert read_sheet(excel_file)["netid"][0] == "00123"


def test_read_sheet_names_missing_columns(tmp_path):
    path = tmp_path / "bad.xlsx"
    pd.DataFrame([{"netid": "a"}]).to_excel(path, sheet_name="Sheet1", index=False)
    with pytest.raises(ValueError, match="title.*status"):
        read_sheet(path)


def test_build_ticket():
    ticket = build_ticket(pd.Series(ROW), 2, "example.edu")
    assert ticket.final_status == 5
    assert ticket.payload["email"] == "00123@example.edu"
    assert ticket.payload["description"] == "Date: Tuesday, February 25, 2025\n\nPaper jam"
    assert ticket.payload["status"] == 2
    assert ticket.payload["source"] == 3
    assert ticket.payload["responder_id"] == 7 and ticket.payload["group_id"] is None


@pytest.mark.parametrize("change, message", [
    ({"netid": None}, "netid is empty"), ({"title": " "}, "title is empty"),
    ({"status": "Closed"}, "status must be a whole number"),
])
def test_unusable_rows(change, message):
    with pytest.raises(ValueError, match=message):
        build_ticket(pd.Series({**ROW, **change}), 2, "example.edu")


def test_unreadable_date():
    ticket = build_ticket(pd.Series({**ROW, "date": "soon"}), 2, "example.edu")
    assert ticket.payload["description"].startswith("Date: Unknown Date")


def test_client_uses_one_address_for_both_calls():
    client = make_client(body={"ticket": {"id": 42}})
    assert client.create_ticket({"subject": "x"}) == 42
    client.update_status(42, 5)
    create, update = client.session.request.call_args_list
    assert create.args == ("POST", "https://test.freshservice.com/api/v2/tickets")
    assert update.args == ("PUT", "https://test.freshservice.com/api/v2/tickets/42")
    assert update.kwargs["json"] == {"ticket": {"status": 5}}


def test_client_errors():
    with pytest.raises(FreshserviceError, match="HTTP 401"):
        make_client(401).create_ticket({})
    client = make_client()
    client.session.request.side_effect = requests.ConnectionError
    with pytest.raises(FreshserviceError, match="Could not reach"):
        client.create_ticket({})


def test_process_skips_bad_rows_and_only_updates_when_needed(excel_file):
    client = Mock()
    client.create_ticket.side_effect = [101, 102]
    assert program.process(read_sheet(excel_file), client, "example.edu") == 1
    assert client.create_ticket.call_count == 2
    client.update_status.assert_called_once_with(101, 5)


def test_one_failure_does_not_stop_the_rest(excel_file):
    client = Mock()
    client.create_ticket.side_effect = [FreshserviceError("HTTP 500"), 102]
    assert program.process(read_sheet(excel_file), client, "example.edu") == 2


def test_dry_run_never_contacts_freshservice(excel_file, monkeypatch, capsys):
    monkeypatch.setenv("FRESHSERVICE_DOMAIN", "test.freshservice.com")
    monkeypatch.setenv("FRESHSERVICE_API_KEY", "private-key")
    monkeypatch.setenv("REQUESTER_EMAIL_DOMAIN", "example.edu")
    monkeypatch.setattr(program, "FreshserviceClient", Mock(side_effect=AssertionError))
    assert program.main([str(excel_file), "--dry-run"]) == 1  # one row has no netid
    output = capsys.readouterr().out
    assert "00123@example.edu" in output and "private-key" not in output


def test_missing_settings(excel_file, monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("FRESHSERVICE_API_KEY", raising=False)
    with pytest.raises(SystemExit):
        program.main([str(excel_file)])
    assert "FRESHSERVICE_API_KEY" in capsys.readouterr().err
