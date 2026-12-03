"""Specification extraction. LLM path (Nexus claude-haiku-5-5) + offline regex fallback.
Both return {field: {"value","unit","quote"} | None}. Missing -> None, never guessed."""
import json
import re
from . import nexus
from .normalize import VALUE_NORMALIZERS

FIELDS = ["material", "size", "quantity", "delivery_date", "incoterm", "voltage", "standard"]

SYSTEM = """You extract procurement specs from document text. Return ONLY a JSON object with keys:
material, size, quantity, delivery_date, incoterm, voltage, standard.
Each key is null if NOT explicitly stated. NEVER guess or infer. Otherwise an object:
{"value": <as written>, "unit": <unit as written or null>, "quote": <exact substring copied from the text>}.
size: value is the number, unit like "mm2", "sq mm" or "AWG". quantity: number + length unit as written (m, ft, ...).
delivery_date: as written. incoterm: ONLY the 3-letter trade term (DAP, DDP, EXW, FOB...) or "Ex-Works", no place names. material: ONLY the conductor metal (copper or aluminium / Cu / Al); words like "cable" or "wire" are NOT a material, use null. voltage e.g. "450/750 V". standard e.g. "IS 694"."""


def _ws(s):
    return re.sub(r"\s+", " ", s).lower()


def _quote_from_text(value, unit, text):
    """If the model gave a value but no usable quote, accept it only when the value literally
    appears in the source text as a whole token (preferring value+unit); the quote then
    becomes the source line containing it."""
    v = str(value).strip()
    if not v:
        return None
    cands = ([f"{v} {unit}".strip(), f"{v}{unit}".strip()] if unit else []) + [v]
    for cand in cands:
        m = re.search(r"(?<![\w.,/\-])" + re.escape(cand) + r"(?![\w.,/])", text, re.I)
        if m:
            s = text.rfind("\n", 0, m.start()) + 1
            e = text.find("\n", m.end())
            return text[s:(e if e != -1 else len(text))].strip()
    return None


def _alias_quote(field, value, text):
    """The model may normalize a value (e.g. 'EXW' for 'EX-Works'). Accept it only if the plain
    regex extractor finds the same normalized value in the text; its source line is the evidence."""
    norm = VALUE_NORMALIZERS.get(field)
    if not norm:
        return None
    off = extract_offline(text).get(field)
    if off and norm(off["value"]) is not None and norm(off["value"]) == norm(value):
        return off["quote"]
    return None


def verify_quotes(result, text):
    """Safety: keep a field only if its evidence is literally present in the source text."""
    t = _ws(text)
    for f in FIELDS:
        c = result.get(f)
        if isinstance(c, (str, int, float)) and not isinstance(c, bool):
            c = {"value": c, "unit": None, "quote": ""}
        if not isinstance(c, dict) or c.get("value") in (None, "", "null"):
            result[f] = None
            continue
        q = str(c.get("quote") or "")
        if not q or _ws(q) not in t:
            q = _quote_from_text(c["value"], c.get("unit"), text) or _alias_quote(f, c["value"], text)
        if not q:
            result[f] = None
            continue
        c["quote"] = q
        result[f] = c
    return result


def _parse_json(raw):
    raw = re.sub(r"```(?:json)?", "", raw)
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return {}
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return {}


def extract_llm(text, debug=False):
    raw = nexus.chat("extract", SYSTEM, text)
    data = _parse_json(raw)
    if debug:
        print("RAW MODEL OUTPUT:\n", raw, "\nPARSED KEYS:", list(data))
    return verify_quotes({f: data.get(f) for f in FIELDS}, text)


def _line(text, m):
    s = text.rfind("\n", 0, m.start()) + 1
    e = text.find("\n", m.end())
    return text[s:(e if e != -1 else len(text))].strip()


def extract_offline(text):
    out = {f: None for f in FIELDS}

    def put(field, m, value, unit=None):
        out[field] = {"value": value, "unit": unit, "quote": _line(text, m)}

    m = re.search(r"\b(copper|aluminium|aluminum)\b", text, re.I) or re.search(r"\b(Cu|Al)\b", text)
    if m:
        put("material", m, m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\s*(mm²|mm2|sq\.?\s*mm|square\s*mm)", text, re.I)
    if m:
        put("size", m, m.group(1), m.group(2))
    else:
        m = re.search(r"AWG\s*(\d+)", text, re.I)
        if m:
            put("size", m, m.group(1), "AWG")
    m = re.search(r"(?:Qty|Quantity)\s*[:\-]?\s*([\d,]+(?:\.\d+)?)\s*"
                  r"(metres|meters|metre|meter|mtr|feet|ft|yards|yd|km|m)\b", text, re.I)
    if m:
        put("quantity", m, m.group(1), m.group(2))
    m = re.search(r"Deliver\w*[^\n]*?(\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}\.?\s+\d{4})", text, re.I)
    if m:
        put("delivery_date", m, m.group(1))
    m = re.search(r"\b(EX[\s\-]?Works|EXW|DAP|DDP|FOB|CIF|FCA)\b", text, re.I)
    if m:
        put("incoterm", m, m.group(1))
    m = re.search(r"(\d{3}\s*/\s*\d{3,4}\s*V)", text, re.I)
    if m:
        put("voltage", m, m.group(1))
    m = re.search(r"\b(IS\s?-?\d{3,5})\b", text)
    if m:
        put("standard", m, m.group(1))
    return out