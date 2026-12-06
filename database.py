"""Create the database and tables. Safe to run more than once: python database.py"""
import re

import mysql.connector

from website import db

USERS_SQL = """
CREATE TABLE IF NOT EXISTS users_table (
    email VARCHAR(255) PRIMARY KEY,
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""

# History links to users_table(email); each user's history is deleted with the user.
HISTORY_SQL = """
CREATE TABLE IF NOT EXISTS history_table (
    email VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    analysis_type VARCHAR(255),
    analysis VARCHAR(1000),
    image_url VARCHAR(1000),
    INDEX idx_history_email_created (email, created_at),
    FOREIGN KEY (email) REFERENCES users_table(email) ON DELETE CASCADE
)
"""


def init_db():
    name = db._settings()["database"]
    if not name or not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise SystemExit("MYSQL_DATABASE must be set and contain only letters, digits or _")

    # Hosted databases usually already exist and the user may not be allowed to
    # create one, so a failure here is not fatal.
    try:
        conn = db.get_connection(include_database=False)
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{name}`")
        cursor.close()
        conn.close()
        print(f"Database '{name}' exists.")
    except mysql.connector.Error as err:
        print(f"Skipping CREATE DATABASE ({err}); trying the existing database.")

    conn = db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(USERS_SQL)
        cursor.execute(HISTORY_SQL)
        conn.commit()
        cursor.close()
        print("Tables users_table and history_table are ready.")
    finally:
        conn.close()


if __name__ == "__main__":
    try:
        init_db()
    except mysql.connector.Error as err:
        raise SystemExit(f"MySQL error: {err}")
