from app.normalize import length_to_m, size_to_mm2, norm_date, norm_incoterm, norm_material
from app.rules import evaluate
from app.safety import enforce
from app import pipeline
from eval import load_case


def test_feet_to_metres():
    assert length_to_m("1,200", "ft")[0] == 365.76


def test_awg_and_sqmm():
    assert size_to_mm2(2.5, "sq mm")[0] == 2.5
    assert size_to_mm2(12, "AWG")[0] == 3.31


def test_normalizers():
    assert norm_date("15th Nov 2026") == "2026-11-15"
    assert norm_incoterm("Ex-Works") == "EXW"
    assert norm_material("Al") == "aluminium"


def test_tolerance_rule():
    rule = {"type": "tolerance", "tolerance_pct": 1}
    assert evaluate(rule, 500, {"value": 365.76})[0] == "Mismatch"
    assert evaluate(rule, 500, {"value": 502})[0] == "Match"


def test_missing_never_guessed():
    assert evaluate({"type": "exact"}, "copper", None)[0] == "Missing"


def test_hidden_unit_case_c():
    rows = {r["field"]: r for r in pipeline.run(load_case("C"))["matrix"]}
    assert rows["quantity_m"]["result"] == "Mismatch"
    assert "-26.85%" in rows["quantity_m"]["cells"]["quotation"]["detail"]


def test_case_a_material_and_incoterm():
    rows = {r["field"]: r for r in pipeline.run(load_case("A"))["matrix"]}
    assert rows["material"]["result"] == "Mismatch"
    assert rows["incoterm"]["result"] == "Mismatch"
    assert rows["standard"]["result"] == "Missing"


def test_safety_strips_verdicts():
    text, flagged = enforce("Size differs. I recommend approval of this supplier.")
    assert flagged and "approval" not in text and "Engineering Approver" in text
