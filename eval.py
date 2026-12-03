"""Evaluate against data/ground_truth.csv.  python eval.py [--ai]"""
import csv
import sys
from pathlib import Path
from app import pipeline

ROOT = Path(__file__).parent / "data"


def load_case(case):
    d = ROOT / "samples" / f"case_{case}"
    return {n: (d / f"{n}.txt").read_text(encoding="utf-8") for n in ("po", "quotation", "label") if (d / f"{n}.txt").exists()}


def main(use_ai=False):
    truth = list(csv.DictReader(open(ROOT / "ground_truth.csv")))
    cache, tp = {}, {"Mismatch": 0}
    correct = fp = fn = 0
    for t in truth:
        c = t["case"]
        if c not in cache:
            cache[c] = {r["field"]: r["result"] for r in pipeline.run(load_case(c), use_ai=use_ai)["matrix"]}
        pred, exp = cache[c][t["field"]], t["expected_status"]
        correct += pred == exp
        if pred == "Mismatch" and exp == "Mismatch":
            tp["Mismatch"] += 1
        elif pred == "Mismatch":
            fp += 1
        elif exp == "Mismatch":
            fn += 1
        if pred != exp:
            print(f"  WRONG case {c} {t['field']}: predicted {pred}, expected {exp}")
    p = tp["Mismatch"] / max(tp["Mismatch"] + fp, 1)
    r = tp["Mismatch"] / max(tp["Mismatch"] + fn, 1)
    print(f"Field status accuracy : {correct}/{len(truth)} = {correct/len(truth):.1%}")
    print(f"Mismatch precision    : {p:.1%}")
    print(f"Mismatch recall       : {r:.1%}")


if __name__ == "__main__":
    main("--ai" in sys.argv)
