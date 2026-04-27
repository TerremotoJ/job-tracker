import sqlite3
from pathlib import Path

DB_PATH = Path("db/database.sqlite")
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Adiciona coluna para o RFC Message-ID (se ainda não existir)
cursor.execute("""
    ALTER TABLE raw_emails
    ADD COLUMN rfc_message_id TEXT
""")

# Adiciona coluna para link direto no Gmail (opcional)
cursor.execute("""
    ALTER TABLE raw_emails
    ADD COLUMN gmail_link TEXT
""")

conn.commit()
conn.close()
print("✅ Colunas adicionadas sem perder os dados existentes")
