from time import time

from ai.extractor import extract_event
from db import connect

BATCH_SIZE = 20
MAX_EMAIL_SECONDS = 300  # ⏱️ limit per email


def safe_str(value):
    if value is None:
        return None
    if isinstance(value, list):
        return ", ".join(value)
    return str(value)


def process_emails():
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT message_id, subject, body, date
        FROM raw_emails
        WHERE processed = 0
        ORDER BY date ASC
    """)
    emails = cursor.fetchall()
    total_emails = len(emails)

    if total_emails == 0:
        print("✅ No emails left to process")
        conn.close()
        return

    print(f"🤖 Total emails to process: {total_emails}")
    start_total = time()

    try:
        for i, (message_id, subject, body, email_date) in enumerate(emails, 1):
            start_email = time()

            try:
                full_text = f"Subject: {subject}\n\n{body}"
                print(f"➡️ Processing email {message_id}")
                result = extract_event(full_text)

                # None means the model returned invalid JSON: leave the email for the next run
                if result is None:
                    print(f"⚠️ No usable answer for email {message_id}, will retry next run")
                    continue

                if result.get("is_job_related"):
                    cursor.execute("""
                        INSERT INTO email_events
                        (message_id, company, position, work_type, event_type, confidence, date)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        message_id,
                        safe_str(result.get("company")),
                        safe_str(result.get("position")),
                        safe_str(result.get("work_type")),
                        safe_str(result.get("event_type")),
                        result.get("confidence"),
                        email_date
                    ))

                cursor.execute("""
                    UPDATE raw_emails
                    SET processed = 1
                    WHERE message_id = ?
                """, (message_id,))

            except Exception as e:
                # Not marked processed, so a failed email (e.g. Ollama not running) is retried next run
                print(f"⚠️ Error processing email {message_id}, will retry next run: {e}")
                continue

            elapsed = time() - start_email

            if elapsed > MAX_EMAIL_SECONDS:
                print(f"⏱️ Email {message_id} took {elapsed:.1f}s (possible issue)")

            if i % BATCH_SIZE == 0:
                conn.commit()
                print(f"💾 Intermediate commit ({i}/{total_emails})")

            print(f"✅ [{i}/{total_emails}] {elapsed:.2f}s")

        conn.commit()

    except KeyboardInterrupt:
        conn.commit()
        print("\n⏸️ Interrupted by user — progress saved.")

    finally:
        conn.close()
        total_time = time() - start_total
        print(f"🎉 Total time: {total_time:.2f}s")
        print(f"⏱️ Average time per email: {total_time / total_emails:.2f}s")


if __name__ == "__main__":
    process_emails()
