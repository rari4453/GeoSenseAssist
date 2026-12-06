import re

import mysql.connector
from flask import Blueprint, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import db

auth = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
# Same rule the signup page enforces in the browser: 8+ chars, upper, lower, digit, special.
PASSWORD_RE = re.compile(r"^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[#?!@$%^&*\-]).{8,}$")


def _signup_error(message, status=400):
    return render_template("signup.html", error=message), status


@auth.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""

        try:
            with db.connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT password FROM users_table WHERE email = %s", (email,))
                user = cursor.fetchone()
                cursor.close()
        except mysql.connector.Error as err:
            print("MySQL error during login:", err)
            return "Database unavailable, please try again later.", 503

        if user and check_password_hash(user[0], password):
            session.clear()  # new session on login (prevents session fixation)
            session["user_email"] = email
            return redirect(url_for("views.home"))
        return render_template("login.html", login_failed=True), 401

    return render_template("login.html")


@auth.route("/logout")
def logout():
    session.clear()
    return render_template("logout.html")


@auth.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        if not EMAIL_RE.match(email) or len(email) > 255:
            return _signup_error("Please enter a valid email address.")
        if password != confirm_password:
            return _signup_error("Passwords do not match.")
        if not PASSWORD_RE.match(password):
            return _signup_error(
                "Password must be 8+ characters with upper and lowercase letters, "
                "a number, and a special character."
            )

        try:
            with db.connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1 FROM users_table WHERE email = %s", (email,))
                if cursor.fetchone():
                    cursor.close()
                    return _signup_error("An account with that email already exists.", 409)
                cursor.execute(
                    "INSERT INTO users_table (email, password) VALUES (%s, %s)",
                    (email, generate_password_hash(password)),
                )
                conn.commit()
                cursor.close()
        except mysql.connector.IntegrityError:
            return _signup_error("An account with that email already exists.", 409)
        except mysql.connector.Error as err:
            print("MySQL error during signup:", err)
            return "Database unavailable, please try again later.", 503

        session.clear()
        session["user_email"] = email  # log the new user in
        return redirect(url_for("views.home"))

    return render_template("signup.html")
