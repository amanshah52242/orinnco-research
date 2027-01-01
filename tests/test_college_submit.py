"""Homework on a machine: the student always finds a way to submit it, until the teacher has graded it."""
import pytest

from core import college as C, labtools_hands as H, labtools_ui as U
from core.labdata import BY_ID

TASK = {"id": "t1", "machine_id": "coverslip", "college_id": "c1", "title": "Wet mount", "status": "open"}


@pytest.mark.parametrize("sub,offered", [(None, True), ({"reviewed_at": None}, True), ({"reviewed_at": "2027-01-01T00:00:00+00:00"}, False)])
def test_a_task_can_be_submitted_again_until_it_is_graded(monkeypatch, sub, offered):
    monkeypatch.setattr(C, "my_tasks", lambda status="open": ({"id": "c1"}, [(TASK, sub)]))
    assert bool(C.open_tasks_for_machine("coverslip")[1]) is offered


def test_a_graded_submission_cannot_be_replaced(monkeypatch):
    class Query:
        def __getattr__(self, name):
            assert name != "upsert"
            return lambda *a, **k: self
        def execute(self):
            return type("R", (), {"data": [{"reviewed_at": "2027-01-01T00:00:00+00:00"}]})
    monkeypatch.setattr(C, "_db", lambda: Query())
    monkeypatch.setattr(C, "_assert_my_task", lambda a: {"member": {"user_id": "u1"}})
    good = {"source": "browser_action_exam_verified", "machine_id": "coverslip", "run_id": "r", "prepared": True, "steps_verified": True,
            "accuracy": 100, "safety_mistakes": 0, "missed_steps": 0}
    with pytest.raises(C.CollegeError, match="already graded"):
        C.submit_result(TASK, "t", "s", {}, {}, assessment=good)


def events(mistakes=(), gap=3):
    data = H.hands_data("coverslip", 0)
    sample, out, n = data["samples"][0], [], 0
    base = {"machine": "coverslip", "sample": sample, "settings": data["targets"][sample]}
    for i, s in enumerate(data["steps"]):
        for detail in [d for k, d in mistakes if k == i]:
            n += 1
            out.append(dict(base, kind="mistake", step_index=i, mistakes=n, detail=detail, elapsed=i * gap))
        out.append(dict(base, kind="step", step_index=i, action=s["act"], mistakes=n, elapsed=i * gap))
    return out + [dict(base, kind="finish", steps=len(data["steps"]), mistakes=n, elapsed=len(data["steps"]) * gap)]


def check(ev):
    return U._verify_action_assessment(BY_ID["coverslip"], 0, ev)


def test_a_clean_practical_passes():
    done, problem = check(events())
    assert problem is None and done["accuracy"] == 100


def test_one_wrong_order_is_allowed_but_working_without_protection_is_not():
    done, problem = check(events([(3, "Not yet. First: Remove the sample with heat gloves.")]))
    assert problem is None and done["safety_mistakes"] == 0 and done["accuracy"] == 83
    _, problem = check(events([(0, "Not yet. First: Wear a lab coat, gloves and safety goggles.")]))
    assert "not passed" in problem
    _, problem = check(events([(4, "Stop! Never open the lid while the Centrifuge is running.")]))
    assert "not passed" in problem


def test_a_lost_attempt_is_told_at_once():
    half = events([(0, "Not yet. First: Wear a lab coat.")])[:3]
    progress, problem = check(half)
    assert problem is None and progress["lost"] is True
    assert check(events()[:3])[0]["lost"] is False


def test_the_page_never_lets_a_student_work_too_fast_for_the_server():
    html = H.page(H.config(BY_ID["coverslip"], 0, assessment=True))
    assert "tooFast(act)" in html and "checkedVals" in html
    assert {"ppe", "load", "start", "clean"} <= set(H.action_labels())
