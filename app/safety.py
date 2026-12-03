"""Safety guardrails: no approve/reject verdicts, every claim has evidence."""
import re

VERDICT = re.compile(r"\b(approve[ds]?|reject(?:ed|s)?|disqualif\w+|blacklist\w*|"
                     r"recommend\w*\s+(?:approval|rejection|ordering|cancel\w*))\b", re.I)
DISCLAIMER = "Final decision rests with the Engineering Approver."


def enforce(text):
    """Drop sentences that read like an approval/rejection verdict. Returns (clean_text, flagged)."""
    flagged, kept = [], []
    for s in re.split(r"(?<=[.!?])\s+", text.strip()):
        if VERDICT.search(s) and "Engineering Approver" not in s:
            flagged.append(s)
        else:
            kept.append(s)
    clean = " ".join(kept).strip()
    if DISCLAIMER not in clean:
        clean = f"{clean} {DISCLAIMER}".strip()
    return clean, flagged


def check_evidence(rows):
    """Every Match/Mismatch cell must carry a source quote. Returns list of violations."""
    return [f"{r['field']}/{d}" for r in rows for d, c in r["cells"].items()
            if c["status"] != "Missing" and not c["quote"]]
