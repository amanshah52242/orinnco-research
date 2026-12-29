"""Institutional agreements: prices, acceptance, yearly payments and reminders (fake Razorpay and Supabase)."""
import datetime as dt
import re
from decimal import Decimal

import pytest

from core import billing, institution as I
from core.institution_pdf import agreement_pdf
from tests.test_payment_flow import _signed, env  # noqa: F401  (fixture)


def _q(*a, **k):
    q = I.quote(*a, **k)
    return q["due"], q["payments"], q["total"]


def test_quotation_matches_the_price_list():
    assert _q(500, 1, "annual", 149) == (74500, 1, 74500)
    assert _q(500, 3, "annual", 149) == (74500, 3, 223500)
    assert _q(500, 3, "advance", 149) == (201150, 1, 201150)
    assert _q(500, 2, "advance", 149) == (137080, 1, 137080)
    assert _q(500, 1, "advance", 149)[2] == 74500  # no discount for one year
    assert _q(100, 1, "annual", 149, tax=18)[0] == 17582
    assert _q(3, 1, "annual", 2.99, "USD")[0] == Decimal("8.97")
    assert _q(3, 3, "advance", 399.5, "JPY")[0] == 3237  # whole yen (annual rounds to 1199)


def test_rupees_use_indian_grouping():
    assert [I.money(x, "INR") for x in (149, 74500, 223500, 12345678.5)] == ["₹149", "₹74,500", "₹2,23,500", "₹1,23,45,678.5"]


def test_price_never_comes_from_the_browser(env):
    c = _signed(rate=1, discount_percent=90, seats=100)
    assert (c["rate"], c["discount_percent"]) == (1111, 0)


@pytest.mark.parametrize("bad", [{"contact_email": "x"}, {"seats": 0}, {"seats": 99999}, {"years": 4}, {"model": "free"},
                                 {"institution_name": " "}])
def test_bad_applications_are_refused(env, bad):
    with pytest.raises(I.ContractError):
        _signed(**bad)


def test_private_link_needs_the_right_key(env):
    c = _signed()
    assert I.by_link(c["contract_no"], c["access_token"])["id"] == c["id"]
    assert I.by_link(c["contract_no"], "wrong") is None and I.by_link(c["contract_no"], None) is None
    assert I.by_link(c["contract_no"], "\u0939") is None


def test_changed_price_cannot_be_accepted_by_mistake(env):
    c = I.submit_application({"institution_name": "ABC", "contact_name": "AB", "designation": "HOD", "contact_email": "a@b.in",
                              "seats": 10, "years": 1, "model": "annual"})
    seen, _ = I.approve(c, "owner")
    I.approve(seen, "owner", rate=200)
    with pytest.raises(I.ContractError, match="updated"):
        I.accept(seen, "Asha Rao", "HOD", seen)
    fresh = I.get(c["id"])
    assert I.accept(fresh, "Asha Rao", "HOD", fresh)["status"] == "signed"
    with pytest.raises(I.ContractError):
        I.approve(fresh, "owner", rate=1)  # an accepted agreement is locked


def test_three_yearly_payments(env):
    db, rzp, *_ = env
    c = _signed(years=3, seats=500)
    url = I.start_payment(c["id"])
    assert I.start_payment(c["id"]) == url and len(rzp.created) == 1  # one live link, not two
    for year in (1, 2, 3):
        order = db.tables["college_plan_orders"][-1]
        assert order["amount_minor"] == 55550000 and order["term_days"] == 365
        rzp.pay(order["payment_link_id"])
        assert billing.confirm_college_payment_link(order["payment_link_id"]) == "activated"
        row = db.tables["institution_contracts"][0]
        assert row["years_paid"] == year
        if year < 3:
            assert not I.next_payment(row)["open"]
            with pytest.raises(I.ContractError):
                I.start_payment(c["id"])
            row["paid_until"] = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=80)).isoformat()
            I.start_payment(c["id"])
    assert I.next_payment(I.get(c["id"])) is None


def test_advance_payment_buys_the_whole_term(env):
    db, rzp, *_ = env
    c = _signed(years=3, seats=500, model="advance")
    I.start_payment(c["id"])
    order = db.tables["college_plan_orders"][-1]
    assert order["amount_minor"] == 149985000 and order["term_days"] == 1095


def test_paid_but_not_returned_is_found_before_a_second_link(env):
    db, rzp, *_ = env
    c = _signed()
    I.start_payment(c["id"])
    rzp.pay(db.tables["college_plan_orders"][-1]["payment_link_id"])
    with pytest.raises(I.ContractError, match="already been received"):
        I.start_payment(c["id"])
    assert I.get(c["id"])["status"] == "active"


def test_bank_transfer_closes_the_online_link(env):
    db, rzp, *_ = env
    c = _signed()
    I.start_payment(c["id"])
    first = db.tables["college_plan_orders"][-1]
    assert I.record_offline(c["id"], "UTR123456")["status"] == "active"
    assert first["status"] == "cancelled" and rzp.links[first["payment_link_id"]]["status"] == "cancelled"
    with pytest.raises(I.ContractError):
        I.record_offline(c["id"], "UTR123456")  # not twice


def test_refused_currency_falls_back_to_rupees_with_the_agreed_price(env):
    db, rzp, _n, _s, monkeypatch = env
    lk = {"country": "LK", "currency": "LKR", "rate": 3.5}
    monkeypatch.setattr(billing.country_pricing, "pricing_context", lambda: dict(lk))
    c = _signed(seats=10)
    assert (c["currency"], c["rate"]) == ("LKR", 4200)
    rzp.refuse_currency.add("LKR")
    I.start_payment(c["id"])
    order = db.tables["college_plan_orders"][-1]
    assert (order["currency"], order["amount_minor"]) == ("INR", 1200000)


def test_reminders_go_out_once_per_stage(env):
    db, _r, _n, _s, monkeypatch = env
    sent = []
    monkeypatch.setattr(billing, "mail_ready", lambda: True)
    monkeypatch.setattr(billing, "_deliver", lambda to, subject, *_a, **_k: sent.append(subject))
    _signed(years=2)
    sent.clear()
    row = db.tables["institution_contracts"][0]
    row.update(status="active", years_paid=1)
    for days, expected in ((100, 0), (85, 1), (70, 1), (59, 2), (20, 3), (5, 3)):
        row["paid_until"] = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)).isoformat()
        if row.get("reminder_key"):  # same end date, only time has passed
            row["reminder_key"] = row["paid_until"][:10] + "/" + row["reminder_key"].split("/")[1]
        I.send_due_reminders()
        assert len(sent) == expected, days
    assert "yearly payment due" in sent[0]


def test_agreement_pdf_and_enquiry_email_check(env):
    c = _signed(years=3, seats=500, model="advance", departments="Biochemistry, BMLS", start_date=dt.date(2027, 1, 15))
    assert agreement_pdf(c, I.contract_quote(c)).startswith(b"%PDF")
    assert re.fullmatch(billing.EMAIL_RE, "principal@college.in")
    src = open(__file__.replace("tests/test_institution.py", "core/college_enquiry_popup.py"), encoding="utf-8").read()
    assert "billing.EMAIL_RE" in src


def _active(db, **extra):
    c = _signed(**extra)
    return I.record_offline(c["id"], "UTR123456")


def test_more_seats_cost_only_the_days_left(env):
    db, rzp, *_ = env
    c = _active(db, years=3, seats=500)
    c = db.tables["institution_contracts"][0]
    c["paid_until"] = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=73, minutes=-5)).isoformat()
    assert I.seat_quote(c, 200)["amount"] == 44440  # 200 x 1111 x 73/365
    url = I.start_payment(c["id"], 200)
    order = db.tables["college_plan_orders"][-1]
    assert (order["amount_minor"], order["extra_seats"], order["seat_limit"], order["term_days"]) == (4444000, 200, 200, 73)
    assert rzp.created[-1]["expire_by"] and I.start_payment(c["id"], 200) == url
    I.start_payment(c["id"], 100)  # changed their mind: the old link is closed
    assert order["status"] == "cancelled"
    order = db.tables["college_plan_orders"][-1]
    rzp.pay(order["payment_link_id"])
    assert billing.confirm_college_payment_link(order["payment_link_id"]) == "activated"
    c = I.get(c["id"])
    assert (c["years_paid"], I.seats_now(c)) == (1, 600)
    assert I.contract_quote(c)["due"] == 600 * 1111 and I.contract_quote(c, signed=True)["due"] == 555500
    assert I.next_payment(c)["amount"] == 600 * 1111
    from core.invoices import college_receipt_pdf
    assert college_receipt_pdf(dict(order, paid_at=None)).startswith(b"%PDF")


def test_seats_cannot_be_added_before_payment(env):
    with pytest.raises(I.ContractError):
        I.start_payment(_signed()["id"], 10)


def test_campuses_are_checked(env):
    good = "City Campus, 20, Dr Meera, meera@clg.in\nNorth, 10, Dr Khan, khan@clg.in"
    c = _signed(seats=50, campuses=good)
    assert [x["seats"] for x in c["campuses"]] == [20, 10]
    assert agreement_pdf(c, I.contract_quote(c, signed=True)).startswith(b"%PDF")
    for bad in ("City Campus, 20, Dr Meera", "City, 50, Dr Meera, m@clg.in", "City, 5, Dr Meera, dean@clg.in",
                "City, 5, Dr A, a@clg.in\ncity, 5, Dr B, b@clg.in"):
        with pytest.raises(I.ContractError):
            _signed(seats=50, campuses=bad)


def test_departments_licence_needs_names(env):
    with pytest.raises(I.ContractError, match="departments"):
        _signed(scope="departments")
    assert _signed(scope="departments", departments="BMLS")["scope"] == "departments"


def test_free_pilot(env):
    db, _r, _n, _s, monkeypatch = env
    from core import college
    data = {"kind": "pilot", "institution_name": "Pilot College", "contact_name": "Asha", "designation": "HOD",
            "contact_email": "a@p.in", "seats": 25}
    with pytest.raises(I.ContractError):
        I.submit_application(dict(data, seats=31))
    c = I.submit_application(data)
    with pytest.raises(I.ContractError, match="already has a pilot"):
        I.submit_application(data)
    with pytest.raises(I.ContractError):
        I.approve(c, "owner")

    def busy(*_a, **_k):
        raise college.CollegeError("a@p.in is already in a college on ORINNCO.")
    monkeypatch.setattr(college, "create_college", busy)
    with pytest.raises(I.ContractError, match="already in a college"):
        I.start_pilot(c, "owner", 28)
    assert I.get(c["id"])["status"] == "submitted"  # can be tried again
    made = {}
    monkeypatch.setattr(college, "create_college", lambda *a, **k: made.update(args=a) or {"id": "col-9"})
    new, _ = I.start_pilot(I.get(c["id"]), "owner", 14)
    assert new["status"] == "active" and new["college_id"] == "col-9" and made["args"][2] == 25
    assert I.next_payment(new) is None and not I.is_partner(new) and I.lookup_partner(new["partner_id"]) is None


def test_partner_certificate_and_public_check(env):
    db, *_ = env
    c = _active(db)
    from core.institution_pdf import partner_certificate_pdf
    assert partner_certificate_pdf(c).startswith(b"%PDF")
    found = I.lookup_partner(c["partner_id"].lower())
    assert found["valid"] and found["name"] == "Test College" and "access_token" not in found
    assert I.lookup_partner("ORN-1A2B3C4D") is None
    db.tables["institution_contracts"][0]["paid_until"] = "2026-01-01T00:00:00+00:00"
    assert not I.lookup_partner(c["partner_id"])["valid"]


def test_yearly_receipts(env):
    db, *_ = env
    _active(db)
    assert I.year_receipts()[1:] == (55550.0, 0)
