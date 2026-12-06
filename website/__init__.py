import hmac
import os
import secrets

from flask import Flask, abort, request, session

from .db import ROOT_DIR


def _is_deployment():
    return os.getenv("FLASK_ENV") == "deployment" or "DYNO" in os.environ


def create_app(test_config=None):
    app = Flask(__name__)

    secret = os.getenv("SECRET_KEY")
    if not secret:
        if _is_deployment() and not test_config:
            raise RuntimeError("SECRET_KEY must be set in deployment")
        secret = secrets.token_hex(32)  # dev only: sessions reset on restart

    app.config.update(
        SECRET_KEY=secret,
        MAX_CONTENT_LENGTH=16 * 1024 * 1024,  # 16 MB
        UPLOAD_DIR=os.path.join(ROOT_DIR, "uploads"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=_is_deployment(),
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.config["UPLOAD_DIR"], exist_ok=True)

    # ---- CSRF protection for every state-changing request -------------------
    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token") or ""
            expected = session.get("_csrf")
            if not expected or not hmac.compare_digest(sent, expected):
                abort(400, "Missing or invalid CSRF token. Reload the page and try again.")

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        return resp

    @app.errorhandler(413)
    def too_large(_err):
        return "File is larger than the 16 MB limit.", 413

    from .auth import auth
    from .views import views

    app.register_blueprint(views, url_prefix="/")
    app.register_blueprint(auth, url_prefix="/")
    return app
