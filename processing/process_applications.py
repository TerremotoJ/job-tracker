import json
from datetime import datetime

from db import connect

MAX_GAP_DAYS = 45  # separates reapplications for the same job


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
    conn = connect()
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
    current_bucket = {}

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

        # -------- grouping key --------

        if not can_group(company, position):
            key = f"single::{message_id}"
            group_reason = "unknown_company_or_position"

        else:
            base_key = (norm(company), norm(position))

            # A gap of MAX_GAP_DAYS or more starts a new application; later events stay in it
            if base_key not in last_seen:
                current_bucket[base_key] = 0
            elif (event_date - last_seen[base_key]).days >= MAX_GAP_DAYS:
                current_bucket[base_key] += 1
            bucket = current_bucket[base_key]

            key = (*base_key, bucket)
            group_reason = "company_position_timebucket"

            last_seen[base_key] = event_date

        # -------- create application --------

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

        # -------- final status --------

        if event_type == "rejection":
            app["status"] = "rejected"
        elif event_type == "offer":
            app["status"] = "offered"
        elif event_type == "interview" and app["status"] in (None, "applied"):
            app["status"] = "in progress"
        elif event_type == "application" and app["status"] is None:
            app["status"] = "applied"

    # ---------- Persistence ----------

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
