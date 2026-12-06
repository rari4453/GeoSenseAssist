import io
import sqlite3

import pytest
from PIL import Image

from website import create_app
from website import db as website_db


class FakeCursor:
    """Runs the app's MySQL-style SQL (%s placeholders) against SQLite."""

    def __init__(self, cur):
        self._cur = cur

    def execute(self, sql, params=()):
        self._cur.execute(sql.replace("%s", "?"), params)

    def fetchone(self):
        return self._cur.fetchone()

    def fetchall(self):
        return self._cur.fetchall()

    def close(self):
        pass


class FakeConn:
    def __init__(self, conn):
        self._conn = conn

    def cursor(self):
        return FakeCursor(self._conn.cursor())

    def commit(self):
        self._conn.commit()

    def close(self):  # shared in-memory DB must stay open between requests
        pass


@pytest.fixture
def sqlite_db(monkeypatch):
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.execute("CREATE TABLE users_table (email TEXT PRIMARY KEY, password TEXT NOT NULL, "
                 "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("CREATE TABLE history_table (email TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, "
                 "analysis_type TEXT, analysis TEXT, image_url TEXT)")
    monkeypatch.setattr(website_db, "get_connection", lambda include_database=True: FakeConn(conn))
    return conn


@pytest.fixture
def app(sqlite_db, tmp_path):
    return create_app({"TESTING": True, "SECRET_KEY": "test", "UPLOAD_DIR": str(tmp_path / "uploads")})


class Client:
    """Test client that keeps the CSRF token for the current session."""

    def __init__(self, app):
        self.c = app.test_client()

    def token(self):
        self.c.get("/")
        with self.c.session_transaction() as sess:
            return sess.setdefault("_csrf", "tok")

    def post(self, url, data=None, **kw):
        data = dict(data or {})
        data.setdefault("csrf_token", self.token())
        return self.c.post(url, data=data, **kw)

    def get(self, url, **kw):
        return self.c.get(url, **kw)

    def signup(self, email="a@example.com", password="Passw0rd!x"):
        return self.post("/signup", {"email": email, "password": password, "confirm_password": password})


@pytest.fixture
def client(app):
    return Client(app)


@pytest.fixture
def make_client(app):
    return lambda: Client(app)


def png_bytes(color="red"):
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), color).save(buf, "PNG")
    buf.seek(0)
    return buf
