import json
import mysql.connector
from datetime import datetime, timedelta, timezone
from fetch_emails import get_gmail_service

# -----------------------
# MySQL Configuration
# -----------------------
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "shreinithi@12",
    "database": "happyfox"
}

# -----------------------
# Load Rules
# -----------------------
with open("rules.json", "r") as f:
    RULES = json.load(f)

def fetch_emails_from_mysql():
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM emails ORDER BY date_received DESC LIMIT 50")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

from datetime import datetime, timezone, timedelta

def match_condition(email, condition):
    field = condition["field"]
    predicate = condition["predicate"]
    value = condition["value"]

    if field == "from":
        field_value = email["sender"].lower()
    elif field == "subject":
        field_value = email["subject"].lower()
    elif field == "received":
        try:
            days = int(value.split()[0])
            email_dt = email.get("date_received")

            if not isinstance(email_dt, datetime):
                return False  # invalid date format

            if email_dt.tzinfo is None:
                email_dt = email_dt.replace(tzinfo=timezone.utc)

            return email_dt >= datetime.now(timezone.utc) - timedelta(days=days)
        except Exception:
            return False
    else:
        return False  # Unknown field

    if predicate == "contains":
        return value.lower() in field_value
    else:
        return False  # Unknown predicate


def matches_rule(email, rule):
    if rule["match"] == "all":
        return all(match_condition(email, c) for c in rule["conditions"])
    else:  # "any"
        return any(match_condition(email, c) for c in rule["conditions"])

def apply_actions(service, email, actions):
    for action in actions:
        # Skip Gmail API calls for fake/test emails
        is_fake_id = str(email.get("id", "")).startswith("test-")

        if action["action"] == "mark_as_read":
            if not is_fake_id:
                service.users().messages().modify(
                    userId="me",
                    id=email["id"],
                    body={"removeLabelIds": ["UNREAD"]}
                ).execute()
            print("    -> Marked as read" + (" [SKIPPED - Test ID]" if is_fake_id else ""))

        elif action["action"] == "mark_as_unread":
            if not is_fake_id:
                service.users().messages().modify(
                    userId="me",
                    id=email["id"],
                    body={"addLabelIds": ["UNREAD"]}
                ).execute()
            print("    -> Marked as unread" + (" [SKIPPED - Test ID]" if is_fake_id else ""))

        elif action["action"] == "move":
            print(f"    -> Moved to folder: {action['destination']}")


def process_emails():
    emails = fetch_emails_from_mysql()
    print(f"[+] Retrieved {len(emails)} emails from MySQL")

    service = get_gmail_service()

    for email in emails:
        print(f"   Preview: ID={email['id']} | From={email['sender']} | Subject={email['subject']}")
        for rule in RULES:
            if matches_rule(email, rule):
                print(f"[Rule Matched: {rule['name']}] -> {email['subject']}")
                apply_actions(service, email, rule['actions'])
                break  # Only apply the first matching rule

if __name__ == "__main__":
    process_emails()
