"""Upload handling: validate + save the file, analyze it, store history."""
import os
import uuid

import cloudinary
import cloudinary.uploader
import mysql.connector
from flask import current_app
from PIL import Image, UnidentifiedImageError
from werkzeug.utils import secure_filename

import ImageDetection

from . import db

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


class UploadError(Exception):
    """The uploaded file is missing or not a usable image."""


def save_upload(file_storage):
    """Validate and save an uploaded image. Returns (saved_filename, full_path)."""
    if file_storage is None or not file_storage.filename:
        raise UploadError("No file uploaded.")
    original = secure_filename(file_storage.filename)
    ext = original.rsplit(".", 1)[-1].lower() if "." in original else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise UploadError("Unsupported file type. Upload a PNG, JPG, GIF or WEBP image.")

    saved_name = f"{uuid.uuid4().hex}.{ext}"  # unique: no overwriting or guessing
    full_path = os.path.join(current_app.config["UPLOAD_DIR"], saved_name)
    file_storage.save(full_path)
    try:
        with Image.open(full_path) as img:
            img.verify()
    except (UnidentifiedImageError, OSError, SyntaxError):
        os.remove(full_path)
        raise UploadError("That file is not a valid image.")
    return saved_name, full_path


def upload_image_to_cloudinary(image_path):
    """Return the hosted URL, or None if Cloudinary is not configured / fails."""
    if not (os.getenv("CLOUD_NAME") and os.getenv("IMAGE_API") and os.getenv("IMAGE_SECRET")):
        return None
    try:
        cloudinary.config(
            cloud_name=os.getenv("CLOUD_NAME"),
            api_key=os.getenv("IMAGE_API"),
            api_secret=os.getenv("IMAGE_SECRET"),
            secure=True,
        )
        return cloudinary.uploader.upload(image_path)["secure_url"]
    except Exception as exc:
        print("Cloudinary upload failed:", exc)
        return None


def analyze_and_store(file_storage, kind, education_level, email):
    """Run the full upload flow. Returns (saved_filename, analysis_text).

    History is only stored for logged-in users (email is not None).
    """
    saved_name, full_path = save_upload(file_storage)
    detected_kind, analysis = ImageDetection.analyze_image(full_path, kind, education_level)

    if email:
        url = upload_image_to_cloudinary(full_path)
        try:
            with db.connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO history_table (email, analysis_type, analysis, image_url) "
                    "VALUES (%s, %s, %s, %s)",
                    (email, detected_kind, analysis, url),
                )
                conn.commit()
                cursor.close()
        except mysql.connector.Error as err:
            # The analysis already succeeded; don't lose it because history failed.
            print("Could not save history:", err)
    return saved_name, analysis
