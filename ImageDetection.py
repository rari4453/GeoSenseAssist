"""Image analysis for shapes, graphs and equations using Gemini."""
import json
import re

from PIL import Image

import gemini_client
from gemini_client import GeminiError  # noqa: F401  (re-exported)

VALID_KINDS = ("Shape", "Graph", "Equation")
MAX_ANALYSIS_CHARS = 999  # history_table.analysis is VARCHAR(1000)


def _clean_level(education_level):
    level = re.sub(r"[^A-Za-z0-9 _-]", "", education_level or "")[:30].strip()
    return level or "elementarylevel"


def _normalize_kind(value, default):
    value = (value or "").strip().strip(".").capitalize()
    return value if value in VALID_KINDS else default


def build_prompt(kind, education_level):
    return (
        f"The attached image should contain a {kind.lower()}. "
        f"Analyze it for a student at this education level: {_clean_level(education_level)}. "
        "The user is blind, so be concise and state only facts. "
        f"Keep the analysis under {MAX_ANALYSIS_CHARS} characters. "
        'Respond ONLY with JSON of the form {"type": "Shape" | "Graph" | "Equation", '
        '"analysis": "<text>"} where "type" is what the image actually contains.'
    )


def analyze_image(image_path, expected_kind, education_level):
    """Return (kind, analysis) for the image at image_path.

    Uses a single Gemini call (the old code made two per upload).
    """
    with Image.open(image_path) as img:
        img.load()
        text = gemini_client.generate(
            [img, build_prompt(expected_kind, education_level)], json_output=True
        )
    try:
        data = json.loads(text)
        analysis = str(data.get("analysis", "")).strip()
        kind = _normalize_kind(data.get("type"), expected_kind)
    except (ValueError, AttributeError):
        analysis, kind = text, expected_kind
    if not analysis:
        raise GeminiError("Gemini returned an empty analysis")
    return kind, analysis[:MAX_ANALYSIS_CHARS]


def analyze_image_geometry(image_path, command):
    """Free-form prompt helper kept for manual testing."""
    with Image.open(image_path) as img:
        img.load()
        return gemini_client.generate([img, command])


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("usage: python ImageDetection.py <image> [Shape|Graph|Equation]")
    else:
        print(analyze_image(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "Shape", "highschool"))
