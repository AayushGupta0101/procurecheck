"""Builds the Match / Mismatch / Missing comparison matrix with source evidence."""
from .rules import expected_for, evaluate

LABEL_FIELDS = {"material", "size_mm2", "voltage", "standard"}  # things a product label can show
DOC_ORDER = ["quotation", "label"]


def overall(statuses):
    if "Mismatch" in statuses:
        return "Mismatch"
    if "Missing" in statuses:
        return "Missing"
    return "Match"


def build(normalized, rules):
    po = normalized["po"]
    rows = []
    for rule in rules:
        f = rule["field"]
        expected = expected_for(rule, po.get(f))
        cells = {}
        for doc in DOC_ORDER:
            if doc not in normalized or (doc == "label" and f not in LABEL_FIELDS):
                continue
            cell = normalized[doc].get(f)
            status, detail = evaluate(rule, expected, cell)
            cells[doc] = {"status": status, "detail": detail,
                          "value": cell["value"] if cell else None,
                          "raw": cell["raw"] if cell else None,
                          "quote": cell["quote"] if cell else "",
                          "note": cell["note"] if cell else "",
                          "source": doc}
        po_cell = po.get(f)
        rows.append({"rule_id": rule["id"], "field": f, "severity": rule.get("severity", ""),
                     "requirement": expected if expected is not None else rule.get("allowed"),
                     "po_quote": po_cell["quote"] if po_cell else "",
                     "cells": cells,
                     "result": overall([c["status"] for c in cells.values()])})
    return rows
