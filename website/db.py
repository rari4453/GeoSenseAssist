"""Shared MySQL connection helper (single place that reads DB settings)."""
import os
from contextlib import contextmanager

import mysql.connector
from dotenv import load_dotenv

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(ROOT_DIR, ".env"))


def _settings(include_database=True):
    cfg = {
        "host": os.getenv("MYSQLHOST"),
        "user": os.getenv("MYSQLUSER"),
        "password": os.getenv("MYSQLPASSWORD"),
        "port": int(os.getenv("MYSQLPORT") or 3306),
    }
    if include_database:
        cfg["database"] = os.getenv("MYSQL_DATABASE")
    return cfg


def get_connection(include_database=True):
    """Open a new MySQL connection. Raises mysql.connector.Error on failure."""
    return mysql.connector.connect(**_settings(include_database))


@contextmanager
def connection():
    """Yield a connection and always close it."""
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()
