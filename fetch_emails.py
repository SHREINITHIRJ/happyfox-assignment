import os
import base64
import mysql.connector
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from datetime import datetime
import re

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
# Gmail API Configuration
# -----------------------
SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]


def clean_text(text: str) -> str:
    """Remove extra spaces/newlines from email body."""
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def store_email_mysql(email_id, sender, subject, body, date_received):
    """Store email into MySQL database with error handling."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS emails (
                id VARCHAR(255) PRIMARY KEY,
                sender VARCHAR(255),
                subject TEXT,
                body TEXT,
                date_received DATETIME,
                processed BOOLEAN DEFAULT FALSE
            )
        """)

        cursor.execute("""
            INSERT IGNORE INTO emails (id, sender, subject, body, date_received, processed)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (email_id, sender, subject, body, date_received, False))

        conn.commit()
        cursor.close()
        conn.close()

        print(f"[+] Stored email from: {sender} | Subject: {subject}")

    except mysql.connector.Error as e:
        print(f"[!] MySQL Error: {e}")
    except Exception as e:
        # Catch-all for unexpected DB errors
        print(f"[!] Unexpected DB Error: {e}")


def get_gmail_service():
    """Authenticate and return Gmail API service."""
    creds = None
    try:
        if os.path.exists("token.json"):
            from google.oauth2.credentials import Credentials
            creds = Credentials.from_authorized_user_file("token.json", SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
                creds = flow.run_local_server(port=0)
            with open("token.json", "w") as token:
                token.write(creds.to_json())
    except FileNotFoundError:
        print("[!] credentials.json not found.")
        raise
    except Exception as e:
        print(f"[!] Gmail API auth error: {e}")
        raise

    return build("gmail", "v1", credentials=creds)


def fetch_emails():
    """Fetch recent emails and store them in MySQL."""
    service = get_gmail_service()
    results = service.users().messages().list(userId="me", maxResults=20).execute()
    messages = results.get("messages", [])

    for msg in messages:
        msg_data = service.users().messages().get(userId="me", id=msg["id"]).execute()
        payload = msg_data.get("payload", {})
        headers = payload.get("headers", [])

        sender = subject = date_received = None
        for header in headers:
            if header["name"].lower() == "from":
                sender = header["value"]
            elif header["name"].lower() == "subject":
                subject = header["value"]
            elif header["name"].lower() == "date":
                try:
                    date_received = datetime.strptime(header["value"][:25], "%a, %d %b %Y %H:%M:%S")
                except ValueError:
                    print(f"[!] Date parse error: {header['value']}")

        body = ""
        try:
            if "parts" in payload:
                for part in payload["parts"]:
                    if part.get("mimeType") == "text/plain":
                        data = part.get("body", {}).get("data")
                        if data:
                            body = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
                        break
            elif "body" in payload and payload["body"].get("data"):
                body = base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="ignore")
        except (TypeError, ValueError, base64.binascii.Error) as e:
            print(f"[!] Error decoding body: {e}")

        body = clean_text(body)
        store_email_mysql(msg["id"], sender, subject, body, date_received)

    print("[+] Emails saved to MySQL")


if __name__ == "__main__":
    fetch_emails()
