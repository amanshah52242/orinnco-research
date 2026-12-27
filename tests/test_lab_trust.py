"""Exam scorecard, troubleshooting cases, SOP/GLP header and practical certificate rules."""
from core import exam_prep as E
from core import troubleshoot as T
from core.glp import glp_rows, instrument_code
from core.labdata import BY_ID
from core.lab3d import COMMON_JS


def test_exam_metrics_log_every_kind_of_mistake():
    right = ["A", "B", "C", "D"]
    mt = E.exam_metrics(right, ["B", "A", "C"], ["Lab coat (buttoned)", "Nitrile gloves"], ["Lab coat (buttoned)", "Sandals"],
                        ["Speed: you set 500 rpm, the sample needs about 7550 rpm"], 200, 61)
    kinds = [t for t, _ in mt["log"]]
    assert mt["safety"] == 2 and kinds.count("safety_violation") == 2          # missing gloves, sandals
    assert mt["missed"] == 1 and "Missed step: D" in [x for _, x in mt["log"]]
    assert mt["wrong_order"] == 1 and mt["wrong_setting"] == 1
    assert mt["accuracy"] == 61 and mt["seconds"] == 200


def test_exam_metrics_clean_run():
    mt = E.exam_metrics(["A", "B"], ["A", "B"], ["Lab coat (buttoned)"], ["Lab coat (buttoned)"], [], 90, 100)
    assert mt["log"] == [] and mt["safety"] == mt["missed"] == mt["wrong_order"] == 0


def test_wrong_setting_lines():
    params = [{"key": "rpm", "label": "Speed", "unit": "rpm", "lo": 500, "hi": 15000, "step": 50},
              {"key": "mode", "label": "Mode", "type": "select", "options": ["A", "B"]}]
    assert E.wrong_setting_lines(params, {"rpm": 500, "mode": "B"}, {"rpm": 7500, "mode": "B"}, "good") == []
    lines = E.wrong_setting_lines(params, {"rpm": 500, "mode": "A"}, {"rpm": 7500, "mode": "B"}, "bad")
    assert len(lines) == 2 and lines[0].startswith("Speed: you set 500 rpm")
    assert E.wrong_setting_lines(params, {"rpm": 7400, "mode": "B"}, {"rpm": 7500, "mode": "B"}, "warn", "Slightly low") == \
        ["Settings result: Slightly low"]


def test_practical_progress_needs_80_and_no_safety_mistakes():
    att = [{"kind": "exam", "mid": "hplc-system", "score": 90, "safety": 0, "secs": 120},
           {"kind": "exam", "mid": "autoclave", "score": 95, "safety": 1, "secs": 100},      # safety mistake
           {"kind": "exam", "mid": "ph-meter", "score": 70, "safety": 0, "secs": 100},       # below 80
           {"kind": "exam", "mid": "incubator", "score": 88, "safety": None, "secs": None},  # old attempt, no scorecard
           {"kind": "viva", "mid": "fermenter", "score": 100, "safety": None},
           {"kind": "exam", "mid": "hplc-system", "score": 85, "safety": 0, "secs": 90}]
    best = E.practical_progress(att)
    assert list(best) == ["hplc-system"] and best["hplc-system"]["score"] == 90


def test_troubleshoot_cases_cover_the_five_machines():
    for g in ("pcr", "hplc", "uvvis", "centrifuge", "microscope"):
        assert T.CASES[g], g
        for c in T.CASES[g]:
            assert len(c["cause"]) == 4 and len(c["fix"]) == 4 and len(set(c["cause"])) == 4 and c["why"]
    for ids in T.GROUPS.values():
        for mid in ids:
            assert mid in BY_ID, mid
    assert T.has_cases("compound-microscope") and not T.has_cases("fermenter")


def test_glp_rows():
    assert instrument_code("HPLC System") == "HPLC"
    assert instrument_code("Real-Time PCR Machine (qPCR)") == "QPCR"
    assert instrument_code("Refrigerated Centrifuge") == "RC"
    rows = dict(glp_rows("HPLC System", "Exam", "Ananya Singh", "BT-21", "Caffeine"))
    assert rows["Instrument ID"].startswith("ORIN-HPLC-01") and "virtual" in rows["Calibration due date"]
    assert rows["Mode"] == "Exam" and rows["Performed by"] == "Ananya Singh (ID BT-21)" and "Reviewed by (signature, date)" in rows
    uni = dict(glp_rows("HPLC System", student="Ananya Singh", roll="BT-21", template="university"))
    assert "BT-21" in uni["Performed by (name, roll no.)"] and "Marks" in uni


def test_glp_timestamp_is_always_utc():
    for when in ("2026-12-27 10:15 UTC", "2026-12-27 10:15", "2026-12-27T15:45:00+05:30", "2026-12-27T10:15:09.123456+00:00"):
        assert dict(glp_rows("HPLC System", when=when))["Timestamp"] == "2026-12-27 10:15 UTC", when


def test_lab_record_pdf_has_glp_box():
    from core import labtools_sim as sim
    from core.labtools_practical import practical
    from core.labtools_tests import tests_for
    from core.lab_record import lab_record_pdf
    label, vm = tests_for(BY_ID["hplc-system"])[0]
    setup = sim.setup(vm)
    pdf = lab_record_pdf(vm, practical(vm, setup, None), None, None, "A Student", "College", "", "R1", "Exam")
    assert pdf[:4] == b"%PDF" and len(pdf) > 2000


def test_tutor_has_exam_mode():
    for bit in ("texambtn", "tsubmit", "examEnd", "safety_violation", "wrong_order", "wrong_setting", "Missed steps", "Accuracy"):
        assert bit in COMMON_JS, bit


def test_certificate_kinds():
    from core.certificates import cert_kind
    assert cert_kind({"course_id": "practical_verified"}) == "Verified Practical Certificate"
    assert cert_kind({"course_id": "skill_hplc-system"}) == "Lab Skill Certificate"
    assert cert_kind({"course_id": "cell_biology"}) == "Course Quiz Certificate"
