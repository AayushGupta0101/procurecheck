"""Configurable rule engine. Returns Match / Mismatch / Missing with a detail string."""
import json
import re
from pathlib import Path
from .normalize import normalize_value, norm_incoterm

RULES_PATH = Path(__file__).resolve().parents[1] / "data" / "rules.json"


def load_rules(path=RULES_PATH):
    return json.loads(Path(path).read_text())["rules"]


def expected_for(rule, po_cell):
    if "expected" in rule:
        return normalize_value(rule["field"], rule["expected"])
    if po_cell and po_cell.get("value") is not None:
        return po_cell["value"]
    return None


def _nums(v):
    return [int(n) for n in re.findall(r"\d+", str(v))]


def evaluate(rule, expected, cell):
    if cell is None or cell.get("value") is None:
        return "Missing", (cell or {}).get("note") or "Not stated in document"
    v, t = cell["value"], rule["type"]
    if t == "allowed_list":
        allowed = [norm_incoterm(a) for a in rule["allowed"]]
        ok = v in allowed
        return ("Match" if ok else "Mismatch"), f"{v} vs allowed {', '.join(allowed)}"
    if expected is None:
        return "Missing", "No requirement available to compare against"
    if t == "exact":
        ok = round(v, 2) == round(expected, 2) if isinstance(v, (int, float)) else v == expected
        return ("Match" if ok else "Mismatch"), f"{v} vs required {expected}"
    if t == "tolerance":
        pct = (v - expected) / expected * 100
        return ("Match" if abs(pct) <= rule["tolerance_pct"] else "Mismatch"), \
            f"{v} vs required {expected} ({pct:+.2f}%, tolerance +/-{rule['tolerance_pct']}%)"
    if t == "on_or_before":
        return ("Match" if v <= expected else "Mismatch"), f"{v} vs deadline {expected}"
    if t == "min":
        ok = all(a >= b for a, b in zip(_nums(v), _nums(expected)))
        return ("Match" if ok else "Mismatch"), f"{v} vs minimum {expected}"
    raise ValueError(f"Unknown rule type {t}")
