"""Adding students: any column order, headings, checks, seats and one save for the whole class."""
import pytest

from core import college as C
from tests.test_payment_flow import FakeDB, _signed, env  # noqa: F401
from core import billing, institution as I


@pytest.mark.parametrize("text", [
    "Riya Sharma\triya@example.com\t21BMLT045\tBMLT 2nd year",
    "21BMLT045\tRiya Sharma\tRIYA@example.com\tBMLT 2nd year",
    "Student Name,Phone,Email ID,Roll No,Class\nRiya Sharma,9876543210,riya@example.com,21BMLT045,BMLT 2nd year",
    '"Riya Sharma",riya@example.com,21BMLT045,"BMLT 2nd year"',
])
def test_any_column_order(text):
    rows, errors = C.parse_people(text)
    assert errors == [] and rows == [{"full_name": "Riya Sharma", "email": "riya@example.com", "roll_no": "21BMLT045", "class_name": "BMLT 2nd year"}]


def test_short_lines_and_problems():
    rows, errors = C.parse_people("riya@example.com 45\naman@example.com, 46\nno email here 12\nRavi Kumar ravi@example.com 47")
    assert [(r["email"], r["roll_no"]) for r in rows] == [("riya@example.com", "45"), ("aman@example.com", "46"), ("ravi@example.com", "47")]
    assert len(errors) == 1 and "Line 3" in errors[0]


@pytest.fixture
def clg(monkeypatch):
    monkeypatch.setattr(C, "require_manager", lambda *a, **k: "admin")  # who may do it is tested in test_college_brand.py
    db = FakeDB()
    db.tables["college_members"] = [{"id": "m0", "college_id": "c1", "email": "old@x.in", "role": "student", "roll_no": "1"},
                                    {"id": "m1", "college_id": "c2", "email": "other@x.in", "role": "student", "roll_no": "9"}]
    granted = []
    monkeypatch.setattr(C, "_db", lambda: db)
    monkeypatch.setattr(C, "_users_by_email", lambda: {"has@x.in": {"id": "u1", "name": "Has Account"}})
    monkeypatch.setattr(C, "_grant_college_plan", lambda uid, c: granted.append(uid))
    monkeypatch.setattr(C, "clear_caches", lambda: None)
    college = {"id": "c1", "name": "ABC", "seat_limit": 4, "status": "active", "valid_until": "2099-01-01T00:00:00+00:00"}
    return db, granted, college


def _p(email, roll):
    return {"email": email, "roll_no": roll}


def test_add_people(clg):
    db, granted, college = clg
    out = C.add_people(college, [_p("Has@x.in", "2"), _p("new@x.in", "3"), _p("new@x.in", "4"), _p("other@x.in", "5"), _p("dup@x.in", "1"),
                                 _p("bad", "6"), _p("noroll@x.in", ""), _p("four@x.in", "7"), _p("five@x.in", "8")], by="dean@x.in")
    assert out["added"] == ["has@x.in"] and out["invited"] == ["new@x.in", "four@x.in"] and granted == ["u1"]
    assert len(out["errors"]) == 6 and "seats are used" in out["errors"][-1]
    assert sum(m["college_id"] == "c1" for m in db.tables["college_members"]) == 4


def test_ended_plan_cannot_add(clg):
    with pytest.raises(C.CollegeError):
        C.add_people(dict(clg[2], valid_until="2020-01-01T00:00:00+00:00"), [_p("a@x.in", "1")])


def test_payment_return_opens_the_same_agreement_only_when_signed(env):
    db, rzp, _n, _s, monkeypatch = env
    c = _signed()
    I.start_payment(c["id"])
    assert rzp.created[-1]["callback_url"].endswith("/institutional")
    link = db.tables["college_plan_orders"][-1]["payment_link_id"]
    rzp.pay(link)
    good = {"razorpay_payment_link_id": link, "razorpay_signature": "x"}
    monkeypatch.setattr(billing, "signature_ok", lambda p: False)
    assert I.paid_return(good) == ("invalid", None) and I.paid_return({"razorpay_payment_link_id": link}) == ("invalid", None)
    monkeypatch.setattr(billing, "signature_ok", lambda p: True)
    result, contract = I.paid_return(good)
    assert result == "activated" and contract["id"] == c["id"]
