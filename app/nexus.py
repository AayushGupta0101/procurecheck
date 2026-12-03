"""All AI calls go through Nexus AI only. Assumes an OpenAI-compatible endpoint:
adjust base URL / model names in .env if your Nexus docs differ."""
import base64
import io
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

MODELS = {
    "vision": os.getenv("NEXUS_VISION_MODEL", "gemini-3.1-flash-lite"),
    "extract": os.getenv("NEXUS_EXTRACT_MODEL", "claude-haiku-5-5"),
    "report": os.getenv("NEXUS_REPORT_MODEL", "gpt-5-nano"),
    "stt": os.getenv("NEXUS_STT_MODEL", "whisper-1"),
    "tts": os.getenv("NEXUS_TTS_MODEL", "polly-standard"),
}


def available():
    return bool(os.getenv("NEXUS_API_KEY") and os.getenv("NEXUS_BASE_URL"))


def _client():
    from openai import OpenAI  # used only as an HTTP client pointed at Nexus
    return OpenAI(api_key=os.environ["NEXUS_API_KEY"], base_url=os.environ["NEXUS_BASE_URL"])


def chat(model_key, system, user):
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    try:
        r = _client().chat.completions.create(model=MODELS[model_key], messages=msgs, temperature=0)
    except Exception as e:
        if "temperature" not in str(e).lower():
            raise
        r = _client().chat.completions.create(model=MODELS[model_key], messages=msgs)
    return r.choices[0].message.content


def vision_text(image_bytes, mime="image/jpeg"):
    b64 = base64.b64encode(image_bytes).decode()
    r = _client().chat.completions.create(
        model=MODELS["vision"],
        messages=[{"role": "user", "content": [
            {"type": "text", "text": "Transcribe ALL text visible on this product label exactly as printed, "
                                     "one item per line. Do not add, infer or correct anything."},
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}]}])
    return r.choices[0].message.content


def transcribe(audio_bytes, filename="note.mp3"):
    f = io.BytesIO(audio_bytes)
    f.name = filename
    return _client().audio.transcriptions.create(model=MODELS["stt"], file=f).text


def speak(text):
    r = _client().audio.speech.create(model=MODELS["tts"], voice=os.getenv("NEXUS_TTS_VOICE", "Joanna"),
                                      input=text)
    return r.read() if hasattr(r, "read") else r.content