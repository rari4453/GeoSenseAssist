"""Generate a 5-question multiple-choice quiz from an image of math content."""
import re

from PIL import Image

import gemini_client

PROMPT = """
Carefully analyze the uploaded image.

If the image is math-related,
generate a 5-question multiple-choice quiz based solely on the math content in the image.

Each question must have:
- A clear math-related question
- 4 answer options labeled A-D
- The correct answer indicated like this:
Answer: A

Format exactly like this:

1. Question text?
A. Option A
B. Option B
C. Option C
D. Option D
Answer: A

(repeat for all questions)

If the image is not math-related, respond with: "This image is not math-related."
"""

_QUESTION_RE = re.compile(r"^\d+\.")
_OPTION_RE = re.compile(r"^[A-D]\.")
_ANSWER_RE = re.compile(r"^Answer:\s*([A-D])", re.IGNORECASE)


def parse_quiz(text):
    """Parse the model's text into a list of question dicts (never raises)."""
    questions = []
    current = None
    for line in text.split("\n"):
        line = line.strip().lstrip("*# ").rstrip("*")
        if _QUESTION_RE.match(line):
            current = {"text": line, "options": [], "correct_answer": None}
            questions.append(current)
        elif current is not None and _OPTION_RE.match(line):
            current["options"].append(line)
        elif current is not None:
            match = _ANSWER_RE.match(line)
            if match:
                current["correct_answer"] = match.group(1).upper()
    return questions


def generate_quiz_from_image(image_path):
    with Image.open(image_path) as img:
        img.load()
        raw_text = gemini_client.generate([PROMPT, img])
    return {"raw_text": raw_text, "questions": parse_quiz(raw_text)}
