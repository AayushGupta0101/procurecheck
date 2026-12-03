from .extract import extract_llm, extract_offline
from .normalize import normalize_doc
from .rules import load_rules
from . import matrix as mx, safety


def run(texts, rules=None, use_ai=False):
    """texts: {"po": str, "quotation": str, "label": str (optional), "voice": str (optional)}"""
    rules = rules or load_rules()
    extracted, normalized = {}, {}
    for name in ("po", "quotation", "label"):
        if name in texts and texts[name]:
            ext = extract_llm(texts[name]) if use_ai else extract_offline(texts[name])
            extracted[name] = ext
            normalized[name] = normalize_doc(ext, name)
    rows = mx.build(normalized, rules)
    return {"extracted": extracted, "normalized": normalized, "matrix": rows,
            "evidence_violations": safety.check_evidence(rows)}
