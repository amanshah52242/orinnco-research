from core import exam_prep as E
from core.labdata import BY_ID, MACHINES


def test_every_machine_gets_clean_viva_questions():
    for m in MACHINES:
        qs = E.viva_questions(m, 3)
        assert len(qs) >= 5, m["id"]
        for q in qs:
            assert len(q["options"]) == 4
            assert len({o.lower() for o in q["options"]}) == 4
            assert 0 <= q["answer"] < 4


def test_viva_grading_and_weak_tags():
    qs = E.viva_questions(BY_ID["autoclave"], 1)
    picks = [q["answer"] for q in qs]
    assert E.grade_viva(qs, picks) == (100, [])
    picks[0] = (picks[0] + 1) % 4
    score, weak = E.grade_viva(qs, picks)
    assert score < 100 and weak == [qs[0]["tag"]]


def test_exam_scoring():
    steps = ["a", "b", "c", "d"]
    assert E.grade_exam(steps, steps, ["x", "y"], ["x", "y"], "good", 60)[0] == 100
    score, parts, weak = E.grade_exam(steps, ["b", "a", "c", "d"], ["x", "y"], ["x"], "warn", E.EXAM_SECONDS + 5)
    assert parts["Time"] == 0 and parts["Machine settings"] == 18 and set(weak) == {"ppe", "procedure", "settings", "time"}
    assert E.lcs("abcd", "acbd") == 3


def test_weak_report_lists_machines_below_pass():
    att = [{"kind": "exam", "mid": "autoclave", "score": 55, "weak": ["settings"], "at": ""},
           {"kind": "viva", "mid": "autoclave", "score": 90, "weak": [], "at": ""},
           {"kind": "exam", "mid": "ph-meter", "score": 95, "weak": [], "at": ""}]
    machines, tags, todo = E.weak_report(att)
    assert [mid for mid, _ in todo] == ["autoclave"]
    assert tags[0] == ("settings", 1) and machines["ph-meter"]["best_exam"] == 95


def test_lab_record_pdf_with_and_without_a_run():
    from core import labtools_sim as sim
    from core.lab_record import lab_record_pdf
    from core.labtools_practical import practical
    label, vm, setup, pr = E._variant(BY_ID["laboratory-centrifuge"])
    assert lab_record_pdf(vm, pr).startswith(b"%PDF")
    sample = setup["samples"][0]
    values = {p["key"]: p["default"] for p in setup["params"]}
    run = dict(res=sim.run_test(vm, sample, values, 1), sample=sample, values=values, skipped=[], time="2026-12-24 10:00")
    pdf = lab_record_pdf(vm, practical(vm, setup, sample), run, ["Speed: 3000 rpm"], "Riya", "ABC College", "", "12")
    assert pdf.startswith(b"%PDF") and len(pdf) > 3000
