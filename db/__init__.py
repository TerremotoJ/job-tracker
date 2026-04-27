"""The single SQLite database every script reads and writes, and its schema."""
import sqlite3
from pathlib import Path

DB_PATH = Path("db/database.sqlite")


def connect() -> sqlite3.Connection:
    """Opens the database, creating the file and the tables on first use."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    ensure_schema(conn)
    return conn


def ensure_schema(conn: sqlite3.Connection) -> None:
    """Creates the tables if they do not exist yet. Safe to run on every start."""
    conn.executescript("""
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
        );

        CREATE TABLE IF NOT EXISTS email_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id TEXT,
            company TEXT,
            position TEXT,
            work_type TEXT,
            event_type TEXT,
            confidence REAL,
            date TEXT
        );

        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT,
            position TEXT,
            work_type TEXT,
            first_date TEXT,
            last_date TEXT,
            status TEXT,
            events_json TEXT,
            group_reason TEXT
        );
    """)
    conn.commit()
