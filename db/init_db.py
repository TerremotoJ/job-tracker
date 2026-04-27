from db import DB_PATH, connect

conn = connect()
conn.close()

print(f"Database ready at {DB_PATH}")
