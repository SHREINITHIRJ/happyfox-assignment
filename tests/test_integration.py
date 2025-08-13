import sys
import os
from unittest.mock import MagicMock, patch
import mysql.connector
from datetime import datetime, timezone

# Ensure project root is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import process_emails

# ------------------- Helper: Insert a fake email into DB -------------------
def insert_fake_email(email_id, sender, subject, date_received):
    conn = mysql.connector.connect(**process_emails.DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT IGNORE INTO emails (id, sender, subject, body, date_received, processed)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (email_id, sender, subject, "Test body", date_received, False))
    conn.commit()
    cursor.close()
    conn.close()


# ------------------- Integration Test -------------------
@patch("process_emails.json.load", return_value=[
    {
        "name": "HappyFox - assignment emails",
        "match": "any",
        "conditions": [
            { "field": "from", "predicate": "contains", "value": "happyfox.hire.trakstar.com" },
            { "field": "subject", "predicate": "contains", "value": "HappyFox - Assignment" }
        ],
        "actions": [
            { "action": "move", "destination": "HappyFox" },
            { "action": "mark_as_read" }
        ]
    }
])
def test_process_emails_applies_rules(_mock_json_load, monkeypatch):
    # 1️⃣ Insert a fake email that matches the rule
    insert_fake_email(
        "integration-1",  # Remove 'test-' prefix so API is called
        "happyfox.hire.trakstar.com",  # matches 'from' condition
        "HappyFox - Assignment",       # matches 'subject' condition
        datetime(2025, 8, 12, 10, 0, 0, tzinfo=timezone.utc)
    )

    # 2️⃣ Mock Gmail API service
    fake_service = MagicMock()
    monkeypatch.setattr(process_emails, "get_gmail_service", lambda: fake_service)

    # 3️⃣ Run process_emails
    process_emails.process_emails()

    # 4️⃣ Assert Gmail API was called (rule matched and action executed)
    assert fake_service.users().messages().modify.called, \
        "Gmail API was not called — rule might not have matched!"

    # 5️⃣ Optional: Print call arguments for verification
    calls = fake_service.users().messages().modify.call_args_list
    print("Gmail API called with:", calls)
