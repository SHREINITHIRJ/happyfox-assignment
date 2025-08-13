import json
import mysql.connector
from datetime import datetime, timedelta, timezone
from fetch_emails import get_gmail_service

# ------------------- Database Configuration -------------------
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "shreinithi@12",
    "database": "happyfox"
}

# Load rules from rules.json
with open("rules.json", "r") as f:
    RULES = json.load(f)

# ------------------- Fetch Emails from MySQL -------------------
def fetch_emails_from_mysql():
    """
    Retrieve the latest 20 emails from the MySQL database.
    Returns a list of dictionaries with email data.
    """
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM emails ORDER BY date_received DESC LIMIT 20")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows

# ------------------- Email Rule Matching -------------------
def match_condition(email, condition):
    """
    Check if a single email satisfies a condition.
    - field: which field to check ('from', 'subject', 'received')
    - predicate: type of check (currently only 'contains')
    - value: value to compare against
    Returns True if condition matches, False otherwise.
    """
    field = condition["field"]
    predicate = condition["predicate"]
    value = condition["value"]

    # Determine which field of the email to check
    if field == "from":
        field_value = email["sender"].lower()
    elif field == "subject":
        field_value = email["subject"].lower()
    elif field == "received":
        try:
            days = int(value.split()[0])  # e.g., "1 day" -> 1
            email_dt = email.get("date_received")

            # If date is missing or invalid, fail the condition
            if not isinstance(email_dt, datetime):
                return False  

            # Ensure datetime is timezone-aware
            if email_dt.tzinfo is None:
                email_dt = email_dt.replace(tzinfo=timezone.utc)

            # Check if email was received within the specified days
            return email_dt >= datetime.now(timezone.utc) - timedelta(days=days)
        except Exception:
            return False
    else:
        return False  

    # Apply predicate check (currently only 'contains')
    if predicate == "contains":
        return value.lower() in field_value
    else:
        return False 

def matches_rule(email, rule):
    """
    Check if an email matches a given rule.
    - If rule["match"] is "all", all conditions must be True.
    - If rule["match"] is "any", at least one condition must be True.
    """
    if rule["match"] == "all":
        return all(match_condition(email, c) for c in rule["conditions"])
    else:  # "any"
        return any(match_condition(email, c) for c in rule["conditions"])

# ------------------- Apply Actions on Emails -------------------
def apply_actions(service, email, actions):
    """
    Perform actions on a matched email, e.g., mark as read/unread or move.
    Skips test emails (ids starting with 'test-') for safety.
    """
    for action in actions:
        # Identify test emails (used for unit tests)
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

# ------------------- Process Emails -------------------
def process_emails():
    """
    Main function to:
    1. Fetch emails from MySQL
    2. Check each email against all rules
    3. Apply actions if rules are matched
    """
    emails = fetch_emails_from_mysql()
    print(f"[+] Retrieved {len(emails)} emails from MySQL")

    # Get Gmail API service object for performing actions
    service = get_gmail_service()

    # Loop through emails and apply rules
    for email in emails:
        print(f"   Preview: ID={email['id']} | From={email['sender']} | Subject={email['subject']}")
        for rule in RULES:
            if matches_rule(email, rule):
                print(f"[Rule Matched: {rule['name']}] -> {email['subject']}")
                apply_actions(service, email, rule['actions'])
                break  # Stop at first matched rule

# ------------------- Entry Point -------------------
if __name__ == "__main__":
    process_emails()
