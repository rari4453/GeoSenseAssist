import io

import pytest

import generateQuiz
import ImageDetection
import website.buttonsFunctionality as bf
import website.views as views_mod
from gemini_client import GeminiError
from tests.conftest import png_bytes
from website import create_app


# ---------------------------------------------------------------- basics ----
def test_home_ok(client):
    assert client.get("/").status_code == 200


def test_history_requires_login(client):
    r = client.get("/history")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_post_without_csrf_token_rejected(app):
    r = app.test_client().post("/login", data={"email": "a@b.co", "password": "x"})
    assert r.status_code == 400


def test_security_headers(client):
    assert client.get("/").headers["X-Content-Type-Options"] == "nosniff"


def test_secret_key_required_in_deployment(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("FLASK_ENV", "deployment")
    with pytest.raises(RuntimeError):
        create_app()


# ------------------------------------------------------------------ auth ----
def test_signup_login_logout(client):
    r = client.signup()
    assert r.status_code == 302
    with client.c.session_transaction() as s:
        assert s["user_email"] == "a@example.com"  # signup logs the user in

    client.get("/logout")
    bad = client.post("/login", {"email": "a@example.com", "password": "nope"})
    assert bad.status_code == 401
    good = client.post("/login", {"email": "a@example.com", "password": "Passw0rd!x"})
    assert good.status_code == 302


def test_signup_validation(client):
    assert client.signup(email="not-an-email").status_code == 400
    assert client.signup(password="weak").status_code == 400
    r = client.post("/signup", {"email": "a@example.com", "password": "Passw0rd!x", "confirm_password": "Other0rd!x"})
    assert r.status_code == 400 and b"do not match" in r.data


def test_duplicate_signup(client, make_client):
    assert client.signup().status_code == 302
    assert make_client().signup().status_code == 409


def test_passwords_are_hashed(client, sqlite_db):
    client.signup()
    stored = sqlite_db.execute("SELECT password FROM users_table").fetchone()[0]
    assert stored != "Passw0rd!x" and stored.startswith(("scrypt:", "pbkdf2:"))


# --------------------------------------------------------------- uploads ----
@pytest.fixture
def fake_ai(monkeypatch):
    calls = []

    def fake_analyze(path, kind, level):
        calls.append((kind, level))
        return kind, f"A fake {kind.lower()} analysis"

    monkeypatch.setattr(bf.ImageDetection, "analyze_image", fake_analyze)
    monkeypatch.setattr(bf, "upload_image_to_cloudinary", lambda p: "https://res.example.com/img.png")
    return calls


def upload(client, route, name="x.png", content=None):
    return client.post(route, {"educationLevel": "highschool",
                               "fileUpload": (content or png_bytes(), name)},
                       content_type="multipart/form-data")


@pytest.mark.parametrize("route,kind,template_marker", [
    ("/upload_shapes", "Shape", b"Uploaded File"),
    ("/upload_graphs", "Graph", b"Uploaded Graph File"),
    ("/upload_equations", "Equation", b"Uploaded File"),
])
def test_upload_routes_render_and_save_history(client, sqlite_db, fake_ai, route, kind, template_marker):
    client.signup()
    r = upload(client, route)
    assert r.status_code == 200
    assert template_marker in r.data and b"fake" in r.data
    row = sqlite_db.execute("SELECT email, analysis_type, image_url FROM history_table").fetchone()
    assert row == ("a@example.com", kind, "https://res.example.com/img.png")
    assert fake_ai == [(kind, "highschool")]


def test_anonymous_upload_works_but_stores_no_history(client, sqlite_db, fake_ai):
    assert upload(client, "/upload_shapes").status_code == 200
    assert sqlite_db.execute("SELECT COUNT(*) FROM history_table").fetchone()[0] == 0


def test_history_is_per_user(make_client, sqlite_db, fake_ai):
    """Regression: the old global primary key mixed users up."""
    alice, bob = make_client(), make_client()
    alice.signup("alice@example.com")
    bob.signup("bob@example.com")
    upload(alice, "/upload_shapes")
    upload(bob, "/upload_graphs")
    upload(alice, "/upload_equations")
    rows = sqlite_db.execute("SELECT email, analysis_type FROM history_table ORDER BY rowid").fetchall()
    assert rows == [("alice@example.com", "Shape"), ("bob@example.com", "Graph"),
                    ("alice@example.com", "Equation")]
    assert b"fake graph" not in alice.get("/history").data
    assert b"fake shape" not in bob.get("/history").data
    assert b"fake shape" in alice.get("/history").data


def test_upload_rejects_bad_files(client, fake_ai):
    assert upload(client, "/upload_shapes", "evil.php", io.BytesIO(b"<?php ?>")).status_code == 400
    assert upload(client, "/upload_shapes", "fake.png", io.BytesIO(b"not an image")).status_code == 400
    r = client.post("/upload_shapes", {}, content_type="multipart/form-data")
    assert r.status_code == 400  # no file at all (used to be a KeyError / 500)
    assert fake_ai == []


def test_upload_gemini_failure_is_a_502(client, monkeypatch):
    def boom(*a):
        raise GeminiError("down")
    monkeypatch.setattr(bf.ImageDetection, "analyze_image", boom)
    assert upload(client, "/upload_shapes").status_code == 502


def test_uploaded_files_get_unique_names(client, fake_ai, app):
    upload(client, "/upload_shapes", "same.png")
    upload(client, "/upload_shapes", "same.png")
    import os
    assert len(os.listdir(app.config["UPLOAD_DIR"])) == 2


# ------------------------------------------------------------------ quiz ----
QUIZ = """1. What is 2+2?
A. 3
B. 4
C. 5
D. 6
Answer: B
2. What is 3*3?
A. 6
B. 9
C. 12
D. 3
Answer: B
"""


def test_parse_quiz():
    qs = generateQuiz.parse_quiz(QUIZ)
    assert len(qs) == 2
    assert qs[0]["correct_answer"] == "B" and len(qs[0]["options"]) == 4
    assert generateQuiz.parse_quiz("This image is not math-related.") == []
    assert generateQuiz.parse_quiz("A. stray option\nAnswer: A") == []  # no crash


def test_quiz_upload_and_scoring(client, monkeypatch):
    monkeypatch.setattr(generateQuiz, "generate_quiz_from_image",
                        lambda path: {"raw_text": QUIZ, "questions": generateQuiz.parse_quiz(QUIZ)})
    r = client.post("/quiz", {"fileUpload": (png_bytes(), "m.png")}, content_type="multipart/form-data")
    assert r.status_code == 200 and b"What is 2+2?" in r.data
    r = client.post("/submit", {"q0": "B", "q1": "A"})
    assert r.status_code == 200 and b"Score: 1/2" in r.data


def test_quiz_rejects_non_history_url_ssrf(client, monkeypatch):
    client.signup()

    def should_not_run(*a, **k):
        raise AssertionError("must not fetch arbitrary URLs")

    monkeypatch.setattr(views_mod.requests, "get", should_not_run)
    r = client.post("/quiz", {"selected_history_image": "http://169.254.169.254/latest/meta-data/"})
    assert r.status_code == 400


def test_quiz_from_own_history_image(client, sqlite_db, monkeypatch):
    client.signup()
    sqlite_db.execute("INSERT INTO history_table (email, analysis_type, analysis, image_url) "
                      "VALUES ('a@example.com', 'Shape', 'x', 'https://res.example.com/a.jpg')")

    class Resp:
        content = png_bytes().read()

        def raise_for_status(self):
            pass

    seen = {}
    monkeypatch.setattr(views_mod.requests, "get", lambda url, timeout: seen.setdefault("url", url) and Resp())
    monkeypatch.setattr(generateQuiz, "generate_quiz_from_image",
                        lambda p: {"raw_text": QUIZ, "questions": generateQuiz.parse_quiz(QUIZ)})
    r = client.post("/quiz", {"selected_history_image": "https://res.example.com/a.jpg"})
    assert r.status_code == 200 and seen["url"] == "https://res.example.com/a.jpg"


def test_quiz_history_image_requires_login(client):
    r = client.post("/quiz", {"selected_history_image": "https://x.example/a.jpg"})
    assert r.status_code == 302 and "/login" in r.headers["Location"]


# ----------------------------------------------------- Gemini wrapper logic ----
def test_analyze_image_parses_json_and_prompt(monkeypatch, tmp_path):
    p = tmp_path / "a.png"
    png_bytes().seek(0)
    p.write_bytes(png_bytes().read())
    seen = {}

    def fake_generate(contents, json_output=False):
        seen["prompt"] = contents[1]
        return '{"type": "graph", "analysis": "A line going up."}'

    monkeypatch.setattr(ImageDetection.gemini_client, "generate", fake_generate)
    kind, text = ImageDetection.analyze_image(str(p), "Shape", "highschool")
    assert (kind, text) == ("Graph", "A line going up.")
    assert "education level: highschool" in seen["prompt"]  # old prompt had no space


def test_analyze_image_falls_back_on_plain_text(monkeypatch, tmp_path):
    p = tmp_path / "a.png"
    p.write_bytes(png_bytes().read())
    monkeypatch.setattr(ImageDetection.gemini_client, "generate", lambda c, json_output=False: "A red square.")
    assert ImageDetection.analyze_image(str(p), "Shape", "x") == ("Shape", "A red square.")


def test_analyze_image_truncates_and_rejects_empty(monkeypatch, tmp_path):
    p = tmp_path / "a.png"
    p.write_bytes(png_bytes().read())
    monkeypatch.setattr(ImageDetection.gemini_client, "generate",
                        lambda c, json_output=False: '{"type": "Shape", "analysis": "' + "x" * 2000 + '"}')
    assert len(ImageDetection.analyze_image(str(p), "Shape", "x")[1]) == 999
    monkeypatch.setattr(ImageDetection.gemini_client, "generate", lambda c, json_output=False: "")
    with pytest.raises(GeminiError):
        ImageDetection.analyze_image(str(p), "Shape", "x")


def test_gemini_requires_api_key(monkeypatch):
    import gemini_client
    monkeypatch.setattr(gemini_client, "_client", None)
    monkeypatch.delenv("API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(GeminiError):
        gemini_client.generate(["hi"])
