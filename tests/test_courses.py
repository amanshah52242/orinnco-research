from core import courses as CO
from core.certificates import certificate_pdf


def test_a_course_for_every_machine_plus_programs_and_tracks():
    from core.labdata import MACHINES
    assert all(("mc_" + m["id"]) in CO.COURSES for m in MACHINES)
    assert len(CO.by_kind("program")) >= 10 and len(CO.by_kind("track")) >= 10
    assert len({c["title"] for c in CO.COURSES.values()}) == len(CO.COURSES)


def test_every_final_test_has_clean_questions():
    for c in CO.COURSES.values():
        qs = CO.quiz(c, 7)
        assert len(qs) >= 6, c["id"]
        for q in qs:
            assert len({o.lower() for o in q["options"]}) == 4


def test_course_certificate_pdf():
    c = CO.get("tr_microbiology")
    pdf = certificate_pdf({"id": "ORN-ABCD1234", "full_name": "Riya", "course_id": c["id"], "course_title": c["title"],
                           "score": 85, "issued_at": "2026-12-24T10:00:00+00:00"})
    assert pdf.startswith(b"%PDF")
