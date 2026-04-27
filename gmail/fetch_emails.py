import base64
import sqlite3
import os
import pickle
from pathlib import Path
from email.utils import parsedate_to_datetime
from dotenv import load_dotenv

from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
QUERY = "after:2025/02/01"

ACCOUNTS = [
    {
        "db_path": Path("db/database.sqlite"),
        "token_path": Path("config/token.pickle"),
        "client_config": {
            "installed": {
                "client_id": os.getenv("GMAIL_CLIENT_ID"),
                "project_id": os.getenv("GMAIL_PROJECT_ID"),
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "client_secret": os.getenv("GMAIL_CLIENT_SECRET"),
                "redirect_uris": ["http://localhost"]
            }
        }
    },
    {
        "db_path": Path("db/database2.sqlite"),
        "token_path": Path("config/token2.pickle"),
        "client_config": {
            "installed": {
                "client_id": os.getenv("GMAIL_CLIENT_ID_2"),
                "project_id": os.getenv("GMAIL_PROJECT_ID_2"),
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "client_secret": os.getenv("GMAIL_CLIENT_SECRET_2"),
                "redirect_uris": ["http://localhost"]
            }
        }
    }
]


def fetch_emails(account):
    print(f"🔄 Starting email fetch for DB: {account['db_path']}")
    service = get_gmail_service(account)
    
    # Ensure DB directory exists
    account['db_path'].parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(account['db_path'])

    # Create table if not exists just in case
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS raw_emails (
            message_id TEXT PRIMARY KEY,
            thread_id TEXT,
            sender TEXT,
            subject TEXT,
            date TEXT,
            body TEXT,
            processed INTEGER DEFAULT 0,
            rfc_message_id TEXT,
            gmail_link TEXT
        )
    """)
    conn.commit()

    total = 0
    page_token = None

    while True:
        response = service.users().messages().list(
            userId="me",
            q=QUERY,
            maxResults=500,
            pageToken=page_token
        ).execute()

        messages = response.get("messages", [])

        if not messages:
            break

        for msg in messages:
            msg_id = msg["id"]

            full_msg = service.users().messages().get(
                userId="me",
                id=msg_id,
                format="full"
            ).execute()

            headers = full_msg["payload"]["headers"]

            sender = get_header(headers, "From")
            subject = get_header(headers, "Subject")
            date_raw = get_header(headers, "Date")
            date = parsedate_to_datetime(date_raw).isoformat() if date_raw else None

            body = get_body(full_msg["payload"])

            email_data = (
                full_msg["id"],
                full_msg["threadId"],
                sender,
                subject,
                date,
                body
            )

            save_email(conn, email_data)
            total += 1

        print(f"📨 {total} emails saved so far...")

        page_token = response.get("nextPageToken")
        if not page_token:
            break

    conn.close()
    print(f"✅ Final total of saved emails: {total}")


def get_gmail_service(account):
    creds = None
    token_path = account["token_path"]
    client_config = account["client_config"]

    if token_path.exists():
        with open(token_path, "rb") as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_config(
                client_config, SCOPES
            )
            creds = flow.run_local_server(port=0)

        # Ensure config directory exists
        token_path.parent.mkdir(parents=True, exist_ok=True)
        with open(token_path, "wb") as token:
            pickle.dump(creds, token)

    return build("gmail", "v1", credentials=creds)


def get_body(payload):
    if "parts" in payload:
        for part in payload["parts"]:
            if part["mimeType"] == "text/plain":
                data = part["body"].get("data")
                if data:
                    return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
    else:
        data = payload["body"].get("data")
        if data:
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")

    return ""


def get_header(headers, name):
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def save_email(conn, email_data):
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR IGNORE INTO raw_emails
        (message_id, thread_id, sender, subject, date, body)
        VALUES (?, ?, ?, ?, ?, ?)
    """, email_data)
    conn.commit()


if __name__ == "__main__":
    for acc in ACCOUNTS:
        client_id = acc["client_config"]["installed"]["client_id"]
        # Skip if not configured or still using the default placeholder
        if client_id and client_id != "your_client_id_here" and client_id != "your_second_client_id_here":
            fetch_emails(acc)
