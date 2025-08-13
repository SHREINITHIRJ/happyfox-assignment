import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import process_emails
import mysql.connector
import json
from unittest.mock import MagicMock, patch



# Load rules for reference
with open("rules.json", "r") as f:
    RULES = json.load(f)

# ---------- Helper: Insert a fake email into DB ----------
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

# ---------- Integration Test ----------
def test_process_emails_applies_rules(monkeypatch):
    # 1. Insert a fake email into DB that should match "Job portals & alerts"
    insert_fake_email(
        "test-integration-1",
        "LinkedIn Job Alerts <jobalerts-noreply@linkedin.com>",
        "Data Scientist role at Company",
        "2025-08-12 10:00:00"
    )

    # 2. Mock Gmail API service
    fake_service = MagicMock()
    monkeypatch.setattr(process_emails, "get_gmail_service", lambda: fake_service)

    # 3. Run process_emails
    process_emails.process_emails()

    # 4. Check that Gmail modify API was called (meaning a rule applied)
    assert fake_service.users().messages().modify.called, "Gmail API was not called — rule might not have matched!"
