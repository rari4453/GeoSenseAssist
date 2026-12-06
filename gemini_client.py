"""Thin wrapper around the Gemini API (google-genai SDK).

Every call is stateless on purpose: the old code shared one chat session
between all users, which leaked context across requests.
"""
import os

from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


class GeminiError(Exception):
    """Raised when the Gemini API is not configured or a request fails."""


_client = None


def _get_client():
    global _client
    if _client is None:
        api_key = os.getenv("API_KEY") or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise GeminiError("API_KEY is not set")
        from google import genai
        _client = genai.Client(api_key=api_key)
    return _client


def generate(contents, json_output=False):
    """Send `contents` (strings and/or PIL images) to Gemini, return text."""
    from google.genai import types

    config = types.GenerateContentConfig(
        temperature=0.4,
        response_mime_type="application/json" if json_output else "text/plain",
    )
    try:
        response = _get_client().models.generate_content(
            model=MODEL_NAME, contents=contents, config=config
        )
    except GeminiError:
        raise
    except Exception as exc:  # network, quota, bad key, retired model, ...
        raise GeminiError(f"Gemini request failed: {exc}") from exc
    return (response.text or "").strip()
