"""Discrepancy report (deterministic) + short spoken briefing (gpt-5-nano, with safe fallback)."""
import json
from . import nexus, safety

BRIEF_SYSTEM = ("You write a spoken briefing (max 90 words) for an engineering approver from a JSON "
                "comparison matrix. State only the mismatches and missing fields using the given values. "
                "Do NOT approve, reject, or recommend anything. Do NOT add facts not in the JSON.")


def _issues(rows):
    return [r for r in rows if r["result"] != "Match"]


def deterministic_briefing(rows):
    bad = [r for r in rows if r["result"] == "Mismatch"]
    miss = [r for r in rows if r["result"] == "Missing"]
    if not bad and not miss:
        return "All checked fields match the purchase order requirements."
    parts = []
    for r in bad:
        d = "; ".join(c["detail"] for c in r["cells"].values() if c["status"] == "Mismatch")
        parts.append(f"{r['field']}: {d}")
    s = ""
    if bad:
        s += "Mismatches found. " + ". ".join(parts) + ". "
    if miss:
        s += "Missing information: " + ", ".join(r["field"] for r in miss) + ". "
    return s.strip()


def briefing(rows, use_ai=False):
    text = deterministic_briefing(rows)
    if use_ai:
        slim = [{"field": r["field"], "result": r["result"], "requirement": r["requirement"],
                 "cells": {d: {"status": c["status"], "detail": c["detail"]} for d, c in r["cells"].items()}}
                for r in rows]
        try:
            text = nexus.chat("report", BRIEF_SYSTEM, json.dumps(slim))
        except Exception:
            pass
    clean, _ = safety.enforce(text)
    return clean


def markdown_report(result, voice_text="", spoken=""):
    rows = result["matrix"]
    L = ["# ProcureCheck Discrepancy Report", "",
         "| Field | Requirement (PO) | Quotation | Label | Result |", "|---|---|---|---|---|"]
    for r in rows:
        def cell(d):
            c = r["cells"].get(d)
            return "n/a" if c is None else f"{c['raw'] or '—'} ({c['status']})"
        L.append(f"| {r['field']} | {r['requirement'] if r['requirement'] is not None else '—'} | "
                 f"{cell('quotation')} | {cell('label')} | **{r['result']}** |")
    L += ["", "## Evidence"]
    for r in _issues(rows):
        L.append(f"### {r['field']} — {r['result']} ({r['severity']})")
        if r["po_quote"]:
            L.append(f"- PO: “{r['po_quote']}”")
        for d, c in r["cells"].items():
            if c["status"] == "Missing":
                L.append(f"- {d}: not stated ({c['detail']})")
            else:
                note = f" [{c['note']}]" if c["note"] else ""
                L.append(f"- {d}: “{c['quote']}” → {c['detail']}{note}")
    if voice_text:
        L += ["", "## Engineering voice note (transcript)", f"> {voice_text.strip()}"]
    if spoken:
        L += ["", "## Briefing", spoken]
    if safety.DISCLAIMER not in spoken:
        L += ["", f"_{safety.DISCLAIMER}_"]
    return "\n".join(L)
