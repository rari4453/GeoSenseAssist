"""Debug helper: print every row of history_table."""
from website import db

if __name__ == "__main__":
    with db.connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM history_table")
        for row in cursor.fetchall():
            print(row)
        cursor.close()
