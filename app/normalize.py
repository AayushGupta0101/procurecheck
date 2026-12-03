"""Deterministic normalization. No AI is used in this file."""
import re
from datetime import datetime

TO_METRES = {
    "m": 1.0, "metre": 1.0, "metres": 1.0, "meter": 1.0, "meters": 1.0, "mtr": 1.0,
    "ft": 0.3048, "feet": 0.3048, "foot": 0.3048,
    "yd": 0.9144, "yard": 0.9144, "yards": 0.9144,
    "km": 1000.0, "in": 0.0254, "inch": 0.0254, "inches": 0.0254,
}
AWG_TO_MM2 = {10: 5.26, 12: 3.31, 14: 2.08, 16: 1.31, 18: 0.823, 20: 0.518}
MATERIALS = {"copper": "copper", "cu": "copper", "aluminium": "aluminium",
             "aluminum": "aluminium", "al": "aluminium"}
FIELD_MAP = {"material": "material", "size": "size_mm2", "quantity": "quantity_m",
             "delivery_date": "delivery_date", "incoterm": "incoterm",
             "voltage": "voltage", "standard": "standard"}


def to_float(x):
    try:
        return float(str(x).replace(",", "").strip())
    except (ValueError, TypeError):
        return None


def length_to_m(value, unit):
    v, u = to_float(value), str(unit or "").lower().strip(". ")
    if v is None or u not in TO_METRES:
        return None, f"Unknown or missing unit '{unit}'"
    m = round(v * TO_METRES[u], 2)
    note = "" if u in ("m", "metre", "metres", "meter", "meters", "mtr") else f"{v:g} {u} x {TO_METRES[u]} = {m} m"
    return m, note


def size_to_mm2(value, unit):
    v, u = to_float(value), re.sub(r"[\s.]", "", str(unit or "").lower())
    if v is None:
        return None, "Unreadable size"
    if u in ("mm2", "mm²", "sqmm", "squaremm"):
        return v, ""
    if u == "awg" and int(v) in AWG_TO_MM2:
        return AWG_TO_MM2[int(v)], f"AWG {int(v)} = {AWG_TO_MM2[int(v)]} mm2 (lookup table)"
    return None, f"Unknown size unit '{unit}'"


def norm_material(s):
    return MATERIALS.get(str(s).strip().lower().rstrip("."))


def norm_incoterm(s):
    t = str(s).upper()
    if re.search(r"\bEX[\s\-]?WORKS?\b", t):
        return "EXW"
    m = re.search(r"\b(EXW|FCA|FAS|FOB|CFR|CIF|CPT|CIP|DAP|DPU|DDP)\b", t)
    return m.group(1) if m else None


def norm_standard(s):
    m = re.search(r"IS\s*-?\s*(\d+)", str(s).upper())
    return f"IS {m.group(1)}" if m else None


def norm_voltage(s):
    n = re.findall(r"\d+", str(s))
    return f"{n[0]}/{n[1]} V" if len(n) >= 2 else None


DATE_FORMATS = ("%d %b %Y", "%d %B %Y", "%b %d %Y", "%B %d %Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y")
DATE_PATTERNS = (r"\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}\.?,?\s+\d{4}",
                 r"[A-Za-z]{3,9}\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4}",
                 r"\d{4}-\d{2}-\d{2}", r"\d{1,2}[/-]\d{1,2}[/-]\d{4}")


def norm_date(s):
    """Finds a date inside text such as 'by 15 Nov 2026' and returns ISO yyyy-mm-dd (or None)."""
    for pat in DATE_PATTERNS:
        m = re.search(pat, str(s))
        if not m:
            continue
        t = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", m.group(0).replace(".", "").replace(",", ""))
        for fmt in DATE_FORMATS:
            try:
                return datetime.strptime(t, fmt).date().isoformat()
            except ValueError:
                pass
    return None


VALUE_NORMALIZERS = {"material": norm_material, "incoterm": norm_incoterm, "standard": norm_standard,
                     "voltage": norm_voltage, "delivery_date": norm_date}


def normalize_value(field, raw):
    return VALUE_NORMALIZERS[field](raw)


def normalize_doc(extracted, source):
    """extracted: {field: {"value","unit","quote"} | None} -> {norm_field: cell | None}"""
    out = {}
    for src_field, field in FIELD_MAP.items():
        c = (extracted or {}).get(src_field)
        if not c or c.get("value") in (None, ""):
            out[field] = None
            continue
        raw, note = c["value"], ""
        if field == "quantity_m":
            val, note = length_to_m(raw, c.get("unit"))
            raw = f"{raw} {c.get('unit', '')}".strip()
        elif field == "size_mm2":
            val, note = size_to_mm2(raw, c.get("unit"))
            raw = f"{raw} {c.get('unit', '')}".strip()
        else:
            val = normalize_value(field, raw)
            if val is None:
                note = "Could not normalize value"
        out[field] = {"value": val, "raw": str(raw), "quote": c.get("quote", ""),
                      "source": source, "note": note}
    return out