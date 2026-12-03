from app import nexus
for key in ("extract", "report", "vision"):
    try:
        print(key, nexus.MODELS[key], "->", nexus.chat(key, "Reply with OK", "ping")[:40])
    except Exception as e:
        print(key, nexus.MODELS[key], "FAILED:", str(e)[:120])