import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st

from app import intake, nexus, pipeline, report

ROOT = Path(__file__).resolve().parents[1] / "data" / "samples"
def show(c):
    if c is None:
        return "n/a"
    if c["value"] is None:
        return f"unreadable: {c['raw']}" if c["raw"] else "not stated"
    return c["raw"]


def num(x):
    return f"{x:g}" if isinstance(x, float) else ("not in PO" if x is None else x)


COLORS = {"Match": "background-color:#d4edda;color:#155724",
          "Mismatch": "background-color:#f8d7da;color:#721c24",
          "Missing": "background-color:#fff3cd;color:#856404"}

st.set_page_config(page_title="ProcureCheck", layout="wide")
st.title("ProcureCheck: PO and Supplier Compliance Verification")
st.caption("Decision support only. The system never approves or rejects a supplier.")

with st.sidebar:
    use_ai = st.checkbox("Use Nexus AI (vision, speech, LLM)", value=nexus.available(),
                         disabled=not nexus.available(),
                         help="Needs NEXUS_API_KEY and NEXUS_BASE_URL. Off = offline regex extraction on text samples.")
    mode = st.radio("Input", ["Sample case", "Upload my own"])
    case = st.selectbox("Sample", ["A", "B", "C", "D", "E"], format_func=lambda c: {
        "A": "A: Cu vs Al, 4 vs 2.5 mm², EXW", "B": "B: all match", "C": "C: hidden feet unit",
        "D": "D: missing info", "E": "E: late delivery"}[c]) if mode == "Sample case" else None

texts = {}
if mode == "Sample case":
    d = ROOT / f"case_{case}"
    texts = {f.stem: f.read_text() for f in d.glob("*.txt")}
else:
    c1, c2 = st.columns(2)
    files = {"po": c1.file_uploader("Purchase order (PDF/TXT)", ["pdf", "txt"]),
             "quotation": c1.file_uploader("Supplier quotation (PDF/TXT)", ["pdf", "txt"]),
             "label": c2.file_uploader("Product label photo", ["jpg", "jpeg", "png", "webp"]),
             "voice": c2.file_uploader("Engineering voice note", ["mp3", "wav", "m4a", "ogg"])}
    for k, f in files.items():
        if f:
            try:
                texts[k] = intake.read_document(f.name, f.getvalue(), use_ai)
            except Exception as e:
                st.error(f"{k}: {e}")

if st.button("Run verification", type="primary"):
    if "po" not in texts or "quotation" not in texts:
        st.error("A purchase order and a quotation are required.")
        st.stop()
    with st.spinner("Extracting and comparing..."):
        try:
            result = pipeline.run(texts, use_ai=use_ai)
        except Exception as e:
            st.error(f"Pipeline failed: {e}")
            st.stop()
    rows = result["matrix"]

    with st.expander("Raw intake text"):
        for k, v in texts.items():
            st.markdown(f"**{k}**")
            st.code(v)

    st.subheader("Comparison matrix")
    df = pd.DataFrame([{
        "Field": r["field"], "PO requirement": num(r["requirement"]),
        "Quotation": show(r["cells"].get("quotation")),
        "Label": show(r["cells"].get("label")),
        "Severity": r["severity"], "Result": r["result"]} for r in rows]).astype(str)
    st.dataframe(df.style.map(lambda v: COLORS.get(v, ""), subset=["Result"]), use_container_width=True)

    st.subheader("Evidence")
    for r in rows:
        if r["result"] == "Match":
            continue
        with st.expander(f"{r['field']}: {r['result']}", expanded=True):
            if r["po_quote"]:
                st.write(f"**PO:** “{r['po_quote']}”")
            for doc, c in r["cells"].items():
                if c["status"] == "Missing":
                    st.write(f"**{doc}:** not stated" + (f" (found “{c['quote']}” but it is not a valid value)" if c["quote"] else ""))
                else:
                    st.write(f"**{doc}:** “{c['quote']}” → {c['detail']}")
                    if c["note"]:
                        st.caption(f"Conversion: {c['note']}")
    if result["evidence_violations"]:
        st.warning(f"Cells without evidence: {result['evidence_violations']}")

    st.subheader("Briefing for the Engineering Approver")
    spoken = report.briefing(rows, use_ai)
    st.write(spoken)
    if use_ai:
        try:
            st.audio(nexus.speak(spoken), format="audio/mp3")
        except Exception as e:
            st.caption(f"Audio unavailable: {e}")
    md = report.markdown_report(result, texts.get("voice", ""), spoken)
    st.download_button("Download discrepancy report (.md)", md, "procurecheck_report.md")