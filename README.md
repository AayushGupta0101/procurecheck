# ProcureCheck: AI-Powered PO and Supplier Compliance Verification

Cross-checks a purchase order, supplier quotation, label photo and engineering voice note.
Outputs a source-linked Match / Mismatch / Missing matrix, a discrepancy report and an audio briefing.

## Pipeline
Intake (PDF text, vision, whisper-1) → LLM extraction (claude-haiku-5-5, JSON, quotes verified against source)
→ **deterministic** unit normalization → configurable rule engine (`data/rules.json`) → matrix
→ report (gpt-5-nano) + audio (polly-standard). All AI inference goes through Nexus AI only.

## Safety
- Fields not found are `null` → **Missing**; values are never guessed.
- Extracted values whose quote is not literally in the source are dropped.
- The report never approves or rejects; verdict sentences are stripped (`app/safety.py`).
- Every report ends with: "Final decision rests with the Engineering Approver."

## Run
```bash
python -m venv venv && venv\Scripts\activate      # Windows  (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env                            # fill NEXUS_API_KEY and NEXUS_BASE_URL
streamlit run app/streamlit_app.py
```
Without keys the app still runs the sample cases A–E in offline mode (regex extraction).

## Test and evaluate
```bash
pytest
python eval.py          # offline
python eval.py --ai     # with Nexus AI extraction
```

## Sample cases (`data/samples`)
A: Cu 4 mm² ordered vs 2.5 mm² Al label, EXW · B: all match · C: quotation in feet (1,200 ft = 365.76 m) ·
D: missing fields · E: late delivery.

## Results
| Metric | Value |
|---|---|
| Field status accuracy | _fill after `python eval.py --ai`_ |
| Mismatch precision / recall | _fill_ |
