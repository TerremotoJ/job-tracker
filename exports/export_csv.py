import csv
from pathlib import Path
from datetime import datetime

from db import connect

EXPORT_DIR = Path("exports")

conn = connect()
cursor = conn.cursor()

tables = ["raw_emails", "email_events", "applications"]

for table in tables:
    cursor.execute(f"SELECT * FROM {table}")
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]

    with open(EXPORT_DIR / f"{table}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=';', quotechar='"', quoting=csv.QUOTE_ALL)
        writer.writerow(columns)

        for row in rows:
            row = list(row)
            if 'date' in columns:
                idx = columns.index('date')
                value = row[idx]
                if value:
                    # Convert ISO 8601 to dd/mm/yyyy
                    try:
                        dt = datetime.fromisoformat(value)
                        row[idx] = dt.strftime("%d/%m/%Y")
                    except ValueError:
                        # If not a valid date, keep as is
                        pass
            writer.writerow(row)

conn.close()
print("✅ All tables exported with formatted dates to CSV")
