import base64
from app import nexus

TEXT_MODELS = ["claude-haiku-5-5", "gpt-5-nano", "gpt-6-luna", "nova-micro",
               "llama3-8b-instruct", "gemma-4-e2b", "gemini-3.1-flash-lite"]
VISION_MODELS = ["gemini-3.1-flash-lite-image", "gemini-3.1-flash-lite", "gpt-6-luna", "gemma-4-e2b"]
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


def short(e):
    return str(e).replace("\n", " ")[:110]


print("== TEXT ==")
for m in TEXT_MODELS:
    nexus.MODELS["extract"] = m
    try:
        print("OK    ", m, "->", nexus.chat("extract", "Reply with OK", "ping")[:20].strip())
    except Exception as e:
        print("FAILED", m, "|", short(e))

print("\n== VISION ==")
for m in VISION_MODELS:
    nexus.MODELS["vision"] = m
    try:
        nexus.vision_text(PNG, "image/png")
        print("OK    ", m)
    except Exception as e:
        print("FAILED", m, "|", short(e))

print("\n== SPEECH ==")
try:
    audio = nexus.speak("Delivery by the fifteenth of November.")
    print("OK     polly-standard (", len(audio), "bytes )")
    try:
        print("OK     whisper-1 ->", nexus.transcribe(audio, "test.mp3"))
    except Exception as e:
        print("FAILED whisper-1 |", short(e))
except Exception as e:
    print("FAILED polly-standard |", short(e))
