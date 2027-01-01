"""A five-year agreement paid every year: told when a year is complete, paused when late, on again when paid."""
import datetime as dt

import pytest

from core import billing, college, institution as I
from tests.test_payment_flow import _signed, env  # noqa: F401  (fixture)


@pytest.fixture
def five(env):  # noqa: F811
    """Year 1 of 5 is paid. Gives (db, razorpay, agreement row, sent emails, bell messages, function that moves the due date)."""
    db, rzp, *_, monkeypatch = env
    mails, bells = [], []
    monkeypatch.setattr(billing, "mail_ready", lambda: True)
    monkeypatch.setattr(billing, "_deliver", lambda to, subject, *_a, **_k: mails.append(subject))
    monkeypatch.setattr(college, "notify_college", lambda cid, title, msg, **k: bells.append((cid, title, k["role"])))
    c = _signed(months=60, seats=100)
    db.tables["colleges"] = [{"id": "college-1", "contract_id": c["id"], "status": "active"}]
    I.start_payment(c["id"])
    order = db.tables["college_plan_orders"][-1]
    rzp.pay(order["payment_link_id"])
    billing.confirm_college_payment_link(order["payment_link_id"])
    row = db.tables["institution_contracts"][0]

    def due_in(days):
        end = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)).isoformat()
        row["paid_until"] = db.tables["colleges"][0]["valid_until"] = end
        if row.get("reminder_key"):   # only time has passed
            row["reminder_key"] = end[:10] + "/" + row["reminder_key"].split("/")[1]
    mails.clear()
    bells.clear()
    return db, rzp, row, mails, bells, due_in


def test_reminders_before_on_and_after_the_due_date(five):
    _db, _r, _row, mails, bells, due_in = five
    for days, count in ((200, 0), (89, 1), (59, 2), (29, 3), (1, 3), (-0.1, 4), (-3, 4), (-8, 5), (-31, 6), (-44, 6), (-60, 6)):
        due_in(days)
        I.send_due_reminders()
        I.send_due_reminders()
        assert (len(mails), len(bells)) == (count, count), days
    assert "yearly payment due" in mails[0] and "access is paused" in mails[3]
    assert {b[2] for b in bells} == {"admin"}


def test_late_payment_pauses_and_paying_starts_it_again(five):
    db, rzp, row, _m, bells, due_in = five
    room = db.tables["colleges"][0]
    due_in(10)
    assert college.college_active(room) and I.payment_alert(room)[2] is False
    due_in(-5)
    assert not college.college_active(room)
    c, pay, paused = I.payment_alert(room)
    assert paused and (pay["number"], pay["of"]) == (2, 5)
    I.start_payment(c["id"])
    assert I.check_open_payments() is False          # not paid yet: still paused
    rzp.pay(db.tables["college_plan_orders"][-1]["payment_link_id"])
    assert I.check_open_payments() is True           # paid, although the browser never came back
    assert billing._parse_time(row["paid_until"]) > dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=350)
    assert bells[-1][1] == "Payment received, access is on"
    room["valid_until"] = row["paid_until"]
    assert college.college_active(room) and I.payment_alert(room) is None


def test_a_college_with_a_newer_agreement_is_not_reminded_about_the_old_one(five):
    db, _r, _row, mails, _b, due_in = five
    db.tables["colleges"][0]["contract_id"] = "newer"
    due_in(-1)
    assert I.send_due_reminders() == 0 and not mails


def test_failed_email_is_tried_again(five, monkeypatch):
    _db, _r, row, _m, bells, due_in = five
    due_in(-1)
    monkeypatch.setattr(billing, "_deliver", lambda *a, **k: (_ for _ in ()).throw(RuntimeError()))
    assert I.send_due_reminders() == 0 and row["reminder_key"] is None and not bells
    monkeypatch.setattr(billing, "_deliver", lambda *a, **k: None)
    assert I.send_due_reminders() == 1 and len(bells) == 1


def test_receipt_agreement_and_certificate_are_emailed_after_payment(five, monkeypatch):
    db, rzp, row, _m, _b, due_in = five
    sent = []
    monkeypatch.setattr(billing, "_deliver", lambda to, subject, text, html=None, files=None: sent.append((to, files)))
    due_in(5)
    I.start_payment(row["id"])
    link = db.tables["college_plan_orders"][-1]["payment_link_id"]
    rzp.pay(link)
    for _ in range(2):   # asking again sends nothing again
        assert billing.confirm_college_payment_link(link) == "activated"
    official = [f for to, f in sent if to == row["contact_email"] and f]
    files = [x for f in official for x in (f if isinstance(f, list) else [f])]
    assert [n.split("_")[1] for n, _ in files] == ["Receipt", "Agreement", "Partner"]
    assert all(data.startswith(b"%PDF") for _, data in files)
