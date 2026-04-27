import sqlite3
import json
from pathlib import Path
from datetime import datetime

DB_PATH = Path("db/database.sqlite")

MAX_GAP_DAYS = 45  # separa reaplicações para o mesmo job


# ---------- Helpers ----------

def parse_date(value):
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(value)


def is_unknown(value):
    if value is None:
        return True
    value = value.strip().lower()
    return value in {"unknown", "unk", "n/a", "none", ""}


def can_group(company, position):
    return not is_unknown(company) and not is_unknown(position)


def norm(value):
    return value.strip().lower()


# ---------- Main ----------

def aggregate_applications():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT message_id, company, position, work_type, event_type, date
        FROM email_events
        ORDER BY date ASC
    """)
    rows = cursor.fetchall()

    if not rows:
        print("⚠️ No events found")
        conn.close()
        return

    applications = {}
    last_seen = {}

    for message_id, company, position, work_type, event_type, date_raw in rows:
        event_date = parse_date(date_raw)

        event = {
            "message_id": message_id,
            "company": company,
            "position": position,
            "work_type": work_type,
            "event_type": event_type,
            "date": event_date.isoformat()
        }

        # -------- chave de agrupamento --------

        if not can_group(company, position):
            key = f"single::{message_id}"
            group_reason = "unknown_company_or_position"

        else:
            base_key = (norm(company), norm(position))

            if base_key not in last_seen:
                bucket = 0
            else:
                gap_days = (event_date - last_seen[base_key]).days
                bucket = gap_days // MAX_GAP_DAYS

            key = (*base_key, bucket)
            group_reason = "company_position_timebucket"

            last_seen[base_key] = event_date

        # -------- criar candidatura --------

        if key not in applications:
            applications[key] = {
                "company": company or "Unknown",
                "position": position or "Unknown",
                "work_type": work_type or "Unknown",
                "first_date": event_date.isoformat(),
                "last_date": event_date.isoformat(),
                "status": None,
                "events": [],
                "group_reason": group_reason
            }

        app = applications[key]

        app["events"].append({
            "message_id": message_id,
            "event_type": event_type,
            "date": event_date.isoformat()
        })

        app["first_date"] = min(app["first_date"], event_date.isoformat())
        app["last_date"] = max(app["last_date"], event_date.isoformat())

        # -------- status final --------

        if event_type == "rejection":
            app["status"] = "rejected"
        elif event_type == "offer":
            app["status"] = "offered"
        elif event_type == "interview" and app["status"] is None:
            app["status"] = "in progress"
        elif event_type == "application" and app["status"] is None:
            app["status"] = "applied"

    # ---------- Persistência ----------

    cursor.execute("""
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
        )
    """)

    cursor.execute("DELETE FROM applications")

    for app in applications.values():
        cursor.execute("""
            INSERT INTO applications
            (company, position, work_type, first_date, last_date, status, events_json, group_reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            app["company"],
            app["position"],
            app["work_type"],
            app["first_date"],
            app["last_date"],
            app["status"],
            json.dumps(app["events"], ensure_ascii=False),
            app["group_reason"]
        ))

    conn.commit()
    conn.close()

    print(f"✅ {len(applications)} applications aggregated successfully")


# ---------- Entry ----------

if __name__ == "__main__":
    aggregate_applications()
