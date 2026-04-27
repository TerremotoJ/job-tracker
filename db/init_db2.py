import sqlite3
from pathlib import Path

DB_PATH = Path("db/database2.sqlite")

DB_PATH.parent.mkdir(exist_ok=True)

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Tabela de emails brutos
cursor.execute("""
CREATE TABLE IF NOT EXISTS raw_emails (
    message_id TEXT PRIMARY KEY,
    thread_id TEXT,
    sender TEXT,
    subject TEXT,
    date TEXT,
    body TEXT,
    processed INTEGER DEFAULT 0
)
""")

# Tabela de eventos extraídos pela IA
cursor.execute("""
CREATE TABLE IF NOT EXISTS email_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id TEXT,
    company TEXT,
    position TEXT,
    work_type TEXT,
    event_type TEXT,
    confidence REAL,
    date TEXT
)
""")

conn.commit()
conn.close()

print("Base de dados inicializada com sucesso")
