import os
import tempfile

import mysql.connector
import requests
from flask import (Blueprint, current_app, redirect, render_template, request,
                   send_from_directory, session, url_for)

import generateQuiz
from gemini_client import GeminiError

from . import buttonsFunctionality, db
from .buttonsFunctionality import UploadError

views = Blueprint("views", __name__)

MAX_IMAGE_BYTES = 16 * 1024 * 1024


@views.route("/")
def home():
    return render_template("website.html"), 200


@views.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(current_app.config["UPLOAD_DIR"], filename)


def _handle_upload(kind, template):
    education_level = request.form.get("educationLevel", "elementarylevel")
    try:
        filename, analysis = buttonsFunctionality.analyze_and_store(
            request.files.get("fileUpload"), kind, education_level, session.get("user_email")
        )
    except UploadError as err:
        return str(err), 400
    except GeminiError as err:
        print("Gemini error:", err)
        return "The analysis service is unavailable right now. Please try again later.", 502
    return render_template(template, filename=filename, result=analysis)


@views.route("/upload_shapes", methods=["POST"])
def upload_shapes():
    return _handle_upload("Shape", "shapes.html")


@views.route("/upload_graphs", methods=["POST"])
def upload_graphs():
    return _handle_upload("Graph", "graphs.html")


@views.route("/upload_equations", methods=["POST"])
def upload_equation():
    return _handle_upload("Equation", "equations.html")


def fetch_user_images():
    email = session.get("user_email")
    if not email:
        return []
    try:
        with db.connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT image_url FROM history_table WHERE email = %s "
                "ORDER BY created_at DESC LIMIT 5",
                (email,),
            )
            rows = cursor.fetchall()
            cursor.close()
    except mysql.connector.Error as err:
        print("MySQL error:", err)
        return []
    return [row[0] for row in rows if row[0]]


def _quiz_from_history_image(url):
    """Download one of the user's own history images and build a quiz from it."""
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    if len(response.content) > MAX_IMAGE_BYTES:
        raise UploadError("Image is too large.")
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
    try:
        tmp.write(response.content)
        tmp.close()
        return generateQuiz.generate_quiz_from_image(tmp.name)
    finally:
        os.remove(tmp.name)


@views.route("/quiz", methods=["GET", "POST"])
def quiz_page():
    if request.method == "GET":
        return render_template("quiz.html", user_images=fetch_user_images())

    selected_url = request.form.get("selected_history_image")
    user_images = fetch_user_images()
    try:
        if selected_url:
            if "user_email" not in session:
                return redirect(url_for("auth.login"))
            # Only fetch URLs the server itself stored for this user (blocks SSRF).
            if selected_url not in user_images:
                return "Invalid image selection.", 400
            quiz_data = _quiz_from_history_image(selected_url)
        else:
            _, path = buttonsFunctionality.save_upload(request.files.get("fileUpload"))
            quiz_data = generateQuiz.generate_quiz_from_image(path)
    except UploadError as err:
        return str(err), 400
    except requests.RequestException as err:
        print("Image download failed:", err)
        return "Failed to download selected image.", 502
    except GeminiError as err:
        print("Gemini error:", err)
        return "The quiz service is unavailable right now. Please try again later.", 502

    # Keep the cookie small: only what grading needs (no raw text or options).
    session["quiz_data"] = [
        {"text": q["text"], "correct_answer": q["correct_answer"]} for q in quiz_data["questions"]
    ]
    return render_template(
        "quiz.html",
        quiz_text=quiz_data["raw_text"],
        quiz_lines=clean_quiz_text(quiz_data["raw_text"]),
        user_images=user_images,
    )


@views.route("/submit", methods=["POST"])
def submit():
    submitted_answers = request.form.to_dict()
    questions = session.get("quiz_data") or []

    score = 0
    results = []
    for i, question in enumerate(questions):
        user_answer = submitted_answers.get(f"q{i}", "").upper()
        is_correct = bool(question["correct_answer"]) and user_answer == question["correct_answer"]
        score += is_correct
        results.append({
            "question": question["text"],
            "user_answer": user_answer,
            "correct_answer": question["correct_answer"],
            "is_correct": is_correct,
        })

    total = len(questions)
    return render_template(
        "submit-quiz.html",
        answers=submitted_answers,
        results=results,
        score=score,
        total_questions=total,
        percentage=(score / total * 100) if total else 0,
    )


@views.route("/history")
def submission_history():
    email = session.get("user_email")
    if email is None:
        return redirect(url_for("auth.login"))
    try:
        with db.connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT created_at, analysis_type, analysis, image_url FROM history_table "
                "WHERE email = %s ORDER BY created_at DESC LIMIT 5",
                (email,),
            )
            rows = [(r[0], r[1], r[2], r[3].strip() if r[3] else None) for r in cursor.fetchall()]
            cursor.close()
    except mysql.connector.Error as err:
        print("MySQL error:", err)
        return "Database unavailable, please try again later.", 503
    return render_template("history.html", entries=rows)


def clean_quiz_text(quiz_text):
    """Split the quiz so each question and each option sits on its own line."""
    lines = []
    for raw_line in quiz_text.split("\n"):
        raw_line = raw_line.strip()
        if raw_line.startswith(("A.", "B.", "C.", "D.")):
            buffer = ""
            for part in raw_line.split(" "):  # options are sometimes clumped on one line
                if part in ("A.", "B.", "C.", "D."):
                    if buffer:
                        lines.append(buffer.strip())
                    buffer = part
                else:
                    buffer += " " + part
            if buffer:
                lines.append(buffer.strip())
        elif raw_line:
            lines.append(raw_line)
    return lines
