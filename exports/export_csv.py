'''
import sqlite3
import csv
from pathlib import Path

DB_PATH = Path("db/database2.sqlite")
EXPORT_DIR = Path("exports")
EXPORT_DIR.mkdir(exist_ok=True)

# Conecta à base de dados
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Lista todas as tabelas na base de dados
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = [t[0] for t in cursor.fetchall()]

for table in tables:
    cursor.execute(f"SELECT * FROM {table}")
    rows = cursor.fetchall()

    # Pega os nomes das colunas
    col_names = [desc[0] for desc in cursor.description]

    # Cria CSV
    csv_path = EXPORT_DIR / f"{table}2.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(col_names)  # cabeçalho
        writer.writerows(rows)      # dados

    print(f"✅ Exportado {table} -> {csv_path}")

conn.close()
print("🎉 Exportação concluída")

'''


import sqlite3
import csv
from pathlib import Path
from datetime import datetime

DB_PATH = Path("db/database2.sqlite")

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

tables = ["raw_emails", "email_events", "applications"]

for table in tables:
    cursor.execute(f"SELECT * FROM {table}")
    rows = cursor.fetchall()
    columns = [description[0] for description in cursor.description]

    with open(f"{table}2.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=';', quotechar='"', quoting=csv.QUOTE_ALL)
        writer.writerow(columns)

        for row in rows:
            row = list(row)
            if 'date' in columns:
                idx = columns.index('date')
                value = row[idx]
                if value:
                    # Converte ISO 8601 para dd/mm/yyyy
                    try:
                        dt = datetime.fromisoformat(value)
                        row[idx] = dt.strftime("%d/%m/%Y")
                    except ValueError:
                        # Se não for uma data válida, mantém como está
                        pass
            writer.writerow(row)

conn.close()
print("✅ All tables exported with formatted dates to CSV")
