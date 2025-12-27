import os
from typing import Optional

from openai import OpenAI


def get_client() -> OpenAI:
    """Return an OpenAI client, ensuring API key exists."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("Please set the OPENAI_API_KEY environment variable")
    return OpenAI(api_key=api_key)


def transcribe_file(filepath: str, model: Optional[str] = None) -> str:
    """Transcribe an audio/video file and return the text transcript.

    The model can be provided via argument or environment variable
    OPENAI_TRANSCRIBE_MODEL. Defaults to 'whisper-1' if unset.
    """
    selected_model = (
        model
        or os.getenv("OPENAI_TRANSCRIBE_MODEL")
        or "whisper-1"  # Set to 'wispr-1' if targeting Wispr One specifically
    )

    client = get_client()

    # OpenAI Python SDK expects a file-like object for transcriptions
    with open(filepath, "rb") as f:
        resp = client.audio.transcriptions.create(
            model=selected_model,
            file=f,
        )

    # Response object typically has a `.text` field
    text = getattr(resp, "text", None)
    if not text:
        # Some SDKs may return different shapes; try a couple of common fields
        text = getattr(resp, "content", None) or getattr(resp, "data", None) or ""
        if isinstance(text, dict) and "text" in text:
            text = text["text"]
        elif isinstance(text, (list, tuple)) and text and isinstance(text[0], dict) and "text" in text[0]:
            text = text[0]["text"]

    if not text:
        raise RuntimeError("Transcription response did not include text")

    return text


# Note: No model listing is exposed in the simplified version.
