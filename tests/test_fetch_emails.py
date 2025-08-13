# tests/test_fetch_emails.py

import sys
import os
import base64
from unittest.mock import MagicMock, patch, mock_open
from datetime import datetime
import pytest # type: ignore

# Ensure project root is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import fetch_emails
from mysql.connector import Error as MySQLError


# ---------- clean_text tests ----------
def test_clean_text_removes_extra_spaces():
    text = "Hello    World\nThis is \t a test."
    cleaned = fetch_emails.clean_text(text)
    assert cleaned == "Hello World This is a test."

def test_clean_text_handles_none_and_empty():
    assert fetch_emails.clean_text(None) == ""
    assert fetch_emails.clean_text("") == ""


# ---------- store_email_mysql tests ----------
@patch("mysql.connector.connect")
def test_store_email_mysql_creates_and_inserts(mock_connect):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_connect.return_value = mock_conn
    mock_conn.cursor.return_value = mock_cursor

    fetch_emails.store_email_mysql(
        email_id="123",
        sender="test@example.com",
        subject="Subject",
        body="Body",
        date_received=datetime(2025, 8, 13, 12, 0, 0),
    )

    # Verify CREATE TABLE and INSERT were executed
    assert any("CREATE TABLE" in str(call[0][0]) for call in mock_cursor.execute.call_args_list)
    assert any("INSERT IGNORE" in str(call[0][0]) for call in mock_cursor.execute.call_args_list)
    mock_conn.commit.assert_called_once()
    mock_conn.close.assert_called_once()

@patch("mysql.connector.connect", side_effect=Exception("DB connection failed"))
def test_store_email_mysql_handles_connection_failure(_mock_connect):
    # Should not raise
    fetch_emails.store_email_mysql(
        email_id="123",
        sender="fail@example.com",
        subject="Fail",
        body="No DB",
        date_received=datetime(2025, 8, 13, 12, 0, 0),
    )

@patch("mysql.connector.connect", side_effect=MySQLError("MySQL down"))
def test_store_email_mysql_handles_mysql_error(_mock_connect):
    # Should not raise
    fetch_emails.store_email_mysql(
        email_id="123",
        sender="mysqlerror@example.com",
        subject="MySQL Error",
        body="Body",
        date_received=datetime(2025, 8, 13, 12, 0, 0),
    )


# ---------- get_gmail_service tests ----------
@patch("os.path.exists", return_value=False)
@patch("fetch_emails.InstalledAppFlow")
def test_get_gmail_service_missing_credentials(mock_flow_cls, _mock_exists):
    # Force the client secrets load to raise FileNotFoundError
    mock_flow_cls.from_client_secrets_file.side_effect = FileNotFoundError
    with pytest.raises(FileNotFoundError):
        fetch_emails.get_gmail_service()

@patch("os.path.exists", return_value=True)
@patch("google.oauth2.credentials.Credentials.from_authorized_user_file", side_effect=Exception("Auth fail"))
def test_get_gmail_service_auth_error(_mock_creds_loader, _mock_exists):
    with pytest.raises(Exception) as ei:
        fetch_emails.get_gmail_service()
    assert "Auth fail" in str(ei.value)

@patch("fetch_emails.build")  # avoid real discovery HTTP
@patch("builtins.open", new_callable=mock_open)  # swallow token.json write
@patch("os.path.exists", return_value=True)
@patch("google.oauth2.credentials.Credentials.from_authorized_user_file")
def test_get_gmail_service_refresh_flow(mock_creds_loader, _mock_exists, _mopen, mock_build):
    # Simulate expired creds WITH refresh token
    mock_creds = MagicMock()
    mock_creds.valid = False
    mock_creds.expired = True
    mock_creds.refresh_token = "refresh"
    mock_creds.to_json.return_value = "{}"
    mock_creds_loader.return_value = mock_creds

    # Patch Request used inside module
    with patch("fetch_emails.Request", MagicMock()):
        service = fetch_emails.get_gmail_service()

    assert service is not None
    mock_creds.refresh.assert_called_once()
    mock_build.assert_called_once()
    # ensure credentials passed to build are the refreshed creds object
    assert mock_build.call_args.kwargs.get("credentials") is mock_creds

@patch("fetch_emails.build")  # avoid real discovery HTTP
@patch("builtins.open", new_callable=mock_open)  # swallow token.json write
@patch("os.path.exists", return_value=True)
@patch("google.oauth2.credentials.Credentials.from_authorized_user_file")
@patch("fetch_emails.InstalledAppFlow")
def test_get_gmail_service_no_refresh_token(mock_flow_cls, mock_creds_loader, _mock_exists, _mopen, mock_build):
    # Creds are expired but WITHOUT refresh token -> goes to InstalledAppFlow
    mock_creds = MagicMock()
    mock_creds.valid = False
    mock_creds.expired = True
    mock_creds.refresh_token = None
    mock_creds_loader.return_value = mock_creds

    mock_flow = MagicMock()
    mock_flow_cls.from_client_secrets_file.return_value = mock_flow

    new_creds = MagicMock()
    new_creds.to_json.return_value = "{}"
    mock_flow.run_local_server.return_value = new_creds

    service = fetch_emails.get_gmail_service()
    assert service is not None
    mock_flow.run_local_server.assert_called_once()
    mock_build.assert_called_once()
    # ensure credentials passed to build are the new creds returned by flow
    assert mock_build.call_args.kwargs.get("credentials") is new_creds


# ---------- fetch_emails tests ----------
@patch("fetch_emails.get_gmail_service")
@patch("fetch_emails.store_email_mysql")
def test_fetch_emails_processes_and_stores(mock_store, mock_get_service):
    mock_service = MagicMock()
    mock_get_service.return_value = mock_service

    mock_service.users().messages().list().execute.return_value = {
        "messages": [{"id": "abc123"}]
    }
    mock_service.users().messages().get().execute.return_value = {
        "payload": {
            "headers": [
                {"name": "From", "value": "Tester <test@example.com>"},
                {"name": "Subject", "value": "Hello"},
                {"name": "Date", "value": "Wed, 13 Aug 2025 12:00:00 +0000"},
            ],
            "parts": [
                {
                    "mimeType": "text/plain",
                    "body": {"data": base64.urlsafe_b64encode(b"Hello world").decode("utf-8")},
                }
            ],
        }
    }

    fetch_emails.fetch_emails()

    mock_store.assert_called_once()
    args = mock_store.call_args[0]
    assert args[1] == "Tester <test@example.com>"
    assert args[2] == "Hello"
    assert "Hello world" in args[3]

@patch("fetch_emails.get_gmail_service")
@patch("fetch_emails.store_email_mysql")
def test_fetch_emails_handles_empty_body_data(mock_store, mock_get_service):
    mock_service = MagicMock()
    mock_get_service.return_value = mock_service

    mock_service.users().messages().list().execute.return_value = {
        "messages": [{"id": "abc123"}]
    }
    mock_service.users().messages().get().execute.return_value = {
        "payload": {
            "headers": [
                {"name": "From", "value": "EmptyBody <test@example.com>"},
                {"name": "Subject", "value": "Empty Body"},
                {"name": "Date", "value": "Wed, 13 Aug 2025 12:00:00 +0000"},
            ],
            "parts": [
                {"mimeType": "text/plain", "body": {"data": None}},
            ],
        }
    }

    fetch_emails.fetch_emails()
    mock_store.assert_called_once()

@patch("fetch_emails.get_gmail_service")
@patch("fetch_emails.store_email_mysql")
def test_fetch_emails_handles_invalid_base64(mock_store, mock_get_service):
    mock_service = MagicMock()
    mock_get_service.return_value = mock_service

    mock_service.users().messages().list().execute.return_value = {
        "messages": [{"id": "abc123"}]
    }
    mock_service.users().messages().get().execute.return_value = {
        "payload": {
            "headers": [
                {"name": "From", "value": "InvalidB64 <test@example.com>"},
                {"name": "Subject", "value": "Invalid B64"},
                {"name": "Date", "value": "Wed, 13 Aug 2025 12:00:00 +0000"},
            ],
            "parts": [
                {"mimeType": "text/plain", "body": {"data": "%%%INVALID%%%"}}
            ],
        }
    }

    fetch_emails.fetch_emails()
    mock_store.assert_called_once()

@patch("fetch_emails.get_gmail_service")
@patch("fetch_emails.store_email_mysql")
def test_fetch_emails_handles_no_parts(mock_store, mock_get_service):
    mock_service = MagicMock()
    mock_get_service.return_value = mock_service

    mock_service.users().messages().list().execute.return_value = {
        "messages": [{"id": "abc123"}]
    }
    mock_service.users().messages().get().execute.return_value = {
        "payload": {
            "headers": [
                {"name": "From", "value": "NoParts <test@example.com>"},
                {"name": "Subject", "value": "No Parts"},
                {"name": "Date", "value": "Wed, 13 Aug 2025 12:00:00 +0000"},
            ]
        }
    }

    fetch_emails.fetch_emails()
    mock_store.assert_called_once()

@patch("fetch_emails.get_gmail_service")
@patch("fetch_emails.store_email_mysql")
def test_fetch_emails_single_body_path(mock_store, mock_get_service):
    mock_service = MagicMock()
    mock_get_service.return_value = mock_service
    mock_service.users().messages().list().execute.return_value = {
        "messages": [{"id": "abc123"}]
    }
    mock_service.users().messages().get().execute.return_value = {
        "payload": {
            "headers": [
                {"name": "From", "value": "SingleBody <test@example.com>"},
                {"name": "Subject", "value": "Has Body"},
                {"name": "Date", "value": "Wed, 13 Aug 2025 12:00:00 +0000"},
            ],
            "body": {"data": base64.urlsafe_b64encode(b"Body text").decode("utf-8")}
        }
    }
    fetch_emails.fetch_emails()
    mock_store.assert_called_once()

@patch("fetch_emails.get_gmail_service")
@patch("fetch_emails.store_email_mysql")
def test_fetch_emails_handles_invalid_date(mock_store, mock_get_service):
    mock_service = MagicMock()
    mock_get_service.return_value = mock_service
    mock_service.users().messages().list().execute.return_value = {
        "messages": [{"id": "abc123"}]
    }
    mock_service.users().messages().get().execute.return_value = {
        "payload": {
            "headers": [
                {"name": "From", "value": "Test <test@example.com>"},
                {"name": "Subject", "value": "Invalid Date"},
                {"name": "Date", "value": "This is not a date"},
            ]
        }
    }
    fetch_emails.fetch_emails()
    mock_store.assert_called_once()

@patch("fetch_emails.get_gmail_service")
def test_fetch_emails_no_messages(mock_get_service):
    mock_service = MagicMock()
    mock_get_service.return_value = mock_service
    mock_service.users().messages().list().execute.return_value = {}
    fetch_emails.fetch_emails()
@patch("fetch_emails.get_gmail_service")
@patch("fetch_emails.store_email_mysql")
def test_fetch_emails_triggers_final_print(mock_store, mock_get_service, capsys):
    mock_service = MagicMock()
    mock_get_service.return_value = mock_service

    # Simulate one simple message to ensure loop runs and finishes
    mock_service.users().messages().list().execute.return_value = {
        "messages": [{"id": "xyz"}]
    }
    mock_service.users().messages().get().execute.return_value = {
        "payload": {
            "headers": [
                {"name": "From", "value": "FinalTest <final@example.com>"},
                {"name": "Subject", "value": "Final"},
                {"name": "Date", "value": "Wed, 13 Aug 2025 12:00:00 +0000"},
            ],
            "parts": [
                {
                    "mimeType": "text/plain",
                    "body": {"data": base64.urlsafe_b64encode(b"End test").decode("utf-8")},
                }
            ],
        }
    }

    fetch_emails.fetch_emails()

    # Capture stdout and assert final message is printed
    captured = capsys.readouterr()
    assert "[+] Emails saved to MySQL" in captured.out
