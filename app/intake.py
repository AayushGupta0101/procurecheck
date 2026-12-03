"""Multimodal intake: PDF/text, label photo, voice note -> plain text."""
import io
from pathlib import Path
from . import nexus

IMAGE = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
AUDIO = {".mp3", ".wav", ".m4a", ".ogg"}


def read_document(name, data, use_ai=True):
    ext = Path(name).suffix.lower()
    if ext == ".pdf":
        import pdfplumber
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            return "\n".join((p.extract_text() or "") for p in pdf.pages)
    if ext in IMAGE:
        if not use_ai:
            raise RuntimeError("Label photos need Nexus AI vision. Enable AI mode.")
        return nexus.vision_text(data, IMAGE[ext])
    if ext in AUDIO:
        if not use_ai:
            raise RuntimeError("Voice notes need Nexus AI (whisper-1). Enable AI mode.")
        return nexus.transcribe(data, name)
    return data.decode("utf-8", errors="replace")
