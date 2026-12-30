"""End-to-end checks of the payment flow with a fake Razorpay and a fake Supabase (no network)."""
import datetime as dt
import uuid

import pytest
import requests

from core import billing, country_pricing, institution


# ------------------------------------------------------------------ fakes
class _Query:
    def __init__(self, db, table):
        self.db, self.table, self.filters, self.action, self.values = db, table, [], "select", None
        self._limit = None

    def select(self, *_a, **_k):
        return self

    def insert(self, values, **_k):
        self.action, self.values = "insert", values
        return self

    def update(self, values):
        self.action, self.values = "update", values
        return self

    def eq(self, key, value):
        self.filters.append(lambda r: r.get(key) == value)
        return self

    def gte(self, key, value):
        self.filters.append(lambda r: str(r.get(key) or "") >= value)
        return self

    def lte(self, key, value):
        self.filters.append(lambda r: str(r.get(key) or "") <= value)
        return self

    def in_(self, key, values):
        self.filters.append(lambda r: r.get(key) in values)
        return self

    def is_(self, key, value):
        self.filters.append(lambda r: r.get(key) is None if value == "null" else True)
        return self

    def order(self, *_a, **_k):
        return self

    def limit(self, n):
        self._limit = n
        return self

    def execute(self):
        rows = self.db.tables.setdefault(self.table, [])
        if self.action == "insert" and isinstance(self.values, list):
            rows.extend({"id": str(uuid.uuid4()), "created_at": dt.datetime.now(dt.timezone.utc).isoformat(), **v} for v in self.values)
            return _Result(list(self.values))
        if self.action == "insert":
            row = dict(self.values)
            row.setdefault("id", str(uuid.uuid4()))
            if self.table == "institution_contracts":
                row.setdefault("contract_no", f"ORN-INST-2027-{len(rows) + 1:04d}")
            row.setdefault("created_at", dt.datetime.now(dt.timezone.utc).isoformat())
            rows.append(row)
            return _Result([row])
        hits = [r for r in rows if all(f(r) for f in self.filters)]
        if self.action == "update":
            for r in hits:
                r.update(self.values)
            return _Result([dict(r) for r in hits])
        return _Result([dict(r) for r in hits[: self._limit or None]])


class _Result:
    def __init__(self, data):
        self.data = data


class _Rpc:
    def __init__(self, data):
        self.data = data

    def execute(self):
        if isinstance(self.data, Exception):
            raise self.data
        return _Result(self.data)


class FakeDB:
    def __init__(self):
        self.tables = {"payments": [], "college_plan_orders": [], "subscriptions": [],
                       "institution_contracts": []}
        self.rpc_calls = []
        self.college_fails = None

    def table(self, name):
        return _Query(self, name)

    def rpc(self, name, args):
        self.rpc_calls.append((name, args))
        if name == "orinnco_activate_payment":
            pay = next(p for p in self.tables["payments"] if p["payment_link_id"] == args["p_payment_link_id"])
            if pay["status"] == "paid":
                return _Rpc("already")
            pay.update(status="paid", razorpay_payment_id=args["p_razorpay_payment_id"])
            self.tables["subscriptions"].append({"user_id": pay["user_id"], "plan": args["p_bought_plan"]})
            return _Rpc("paid")
        if name == "orinnco_activate_college_order":
            if self.college_fails:
                return _Rpc(self.college_fails)
            order = next(o for o in self.tables["college_plan_orders"] if o["id"] == args["p_order_id"])
            order.update(status="activated", college_id="college-1")
            for c in self.tables["institution_contracts"]:
                if c["id"] == order.get("contract_id") and order.get("extra_seats"):
                    c["added_seats"] += order["extra_seats"]
                    continue
                if c["id"] == order.get("contract_id"):
                    start = billing._parse_time(c.get("paid_until")) or dt.datetime.now(dt.timezone.utc)
                    c.update(status="active", college_id="college-1", reminder_key=None,
                             years_paid=c["years_paid"] + -(-order["term_days"] // 365),
                             paid_until=(start + dt.timedelta(days=order["term_days"])).isoformat())
            return _Rpc("college-1")
        raise AssertionError(name)


class FakeRazorpay:
    def __init__(self):
        self.links, self.created, self.refuse_currency, self.gets = {}, [], set(), 0

    def __call__(self, method, path, **kwargs):
        if method == "POST":
            body = kwargs.get("json") or {}
            if body.get("currency") in self.refuse_currency:
                resp = requests.Response()
                resp.status_code = 400
                raise requests.HTTPError("Currency is not supported", response=resp)
            if path.endswith("/cancel"):
                self.links[path.split("/")[2]]["status"] = "cancelled"
                return {}
            link_id = "plink_" + uuid.uuid4().hex[:14]
            self.created.append(body)
            self.links[link_id] = {"id": link_id, "status": "created", "currency": body["currency"],
                                   "amount": body["amount"], "amount_paid": 0, "payments": []}
            return {"id": link_id, "short_url": "https://rzp.io/" + link_id}
        self.gets += 1
        return dict(self.links[path.rsplit("/", 1)[1]])

    def pay(self, link_id, amount=None, failed_first=True):
        link = self.links[link_id]
        link.update(status="paid", amount_paid=link["amount"] if amount is None else amount)
        link["payments"] = ([{"payment_id": "pay_failed", "status": "failed"}] if failed_first else []) + \
                           [{"payment_id": "pay_ok", "status": "captured"}]


@pytest.fixture
def env(monkeypatch):
    db, rzp, notes = FakeDB(), FakeRazorpay(), []
    session = {"sb_user": {"id": "user-1", "email": "student@example.com"}}
    monkeypatch.setattr(billing.st, "session_state", session)
    monkeypatch.setattr(billing, "service_client", lambda: db)
    monkeypatch.setattr(billing, "_razorpay", rzp)
    monkeypatch.setattr(billing, "payment_option_added", lambda: True)
    monkeypatch.setattr(billing, "_notify_owner", lambda subject, body: notes.append((subject, body)) or True)
    monkeypatch.setattr(billing, "_send_branded_invoice_email", lambda _db, _p: False)
    india = {"country": "IN", "currency": "INR", "rate": 1.0}
    monkeypatch.setattr(country_pricing, "pricing_context", lambda: dict(india))
    country_pricing._foreign_currency_state()["paused_until"] = 0.0
    return db, rzp, notes, session, monkeypatch


def _signed(**extra):
    """An institution that applied, was approved and accepted its agreement."""
    data = {"institution_name": "Test College", "institution_type": "Private", "contact_name": "Buyer", "designation": "Principal",
            "contact_email": "buyer@clg.in", "admin_name": "Dr Dean", "admin_email": "dean@clg.in",
            "phone": "+91 98765 43210", "seats": 50, "months": 12, "model": "annual"}
    c = institution.submit_application(dict(data, **extra))
    c, _ = institution.approve(c, "owner@orinnco")
    return institution.accept(c, "Dr Asha Rao", "Principal", c)


def _college_order(db, **extra):
    institution.start_payment(_signed(**extra)["id"])
    return db.tables["college_plan_orders"][-1]


# ------------------------------------------------------------------ individual plans
def test_student_checkout_and_return_switches_plan_on(env):
    db, rzp, _notes, session, _ = env
    url = billing.create_checkout("student_year")
    assert url.startswith("https://rzp.io/")
    body = rzp.created[-1]
    assert (body["amount"], body["currency"]) == (100100, "INR")
    pay = db.tables["payments"][-1]
    assert pay["status"] == "created" and pay["amount_minor"] == 100100

    assert billing.confirm_payment_link(pay["payment_link_id"]) == "created"
    rzp.pay(pay["payment_link_id"])
    assert billing.confirm_payment_link(pay["payment_link_id"]) == "paid"
    assert pay["status"] == "paid" and pay["razorpay_payment_id"] == "pay_ok"  # not the failed attempt
    gets = rzp.gets
    assert billing.confirm_payment_link(pay["payment_link_id"]) == "already"
    assert rzp.gets == gets  # an already-paid row needs no Razorpay call


def test_partial_and_wrong_currency_are_not_activated(env):
    db, rzp, *_ = env
    billing.create_checkout("researcher_year")
    pay = db.tables["payments"][-1]
    rzp.pay(pay["payment_link_id"], amount=100)
    assert billing.confirm_payment_link(pay["payment_link_id"]) == "partially_paid"
    rzp.links[pay["payment_link_id"]].update(amount_paid=111100, currency="USD")
    assert billing.confirm_payment_link(pay["payment_link_id"]) == "currency_mismatch"
    assert pay["status"] == "created"


def test_college_link_is_not_looked_up_as_individual_payment(env):
    _db, rzp, *_ = env
    assert billing.confirm_payment_link("plink_unknown123") == "unknown"
    assert rzp.gets == 0


def test_foreign_currency_refused_falls_back_to_inr(env):
    db, rzp, _notes, session, monkeypatch = env
    usd = {"country": "US", "currency": "USD", "rate": 0.012}
    monkeypatch.setattr(country_pricing, "pricing_context", lambda: dict(usd))
    rzp.refuse_currency.add("USD")
    billing.create_checkout("student_year")
    assert rzp.created[-1]["currency"] == "INR" and rzp.created[-1]["amount"] == 108200
    assert db.tables["payments"][-1]["currency"] == "INR"
    assert "INR" in session["checkout_currency_note"]
    assert not country_pricing.foreign_currency_enabled()  # prices now show in INR too
    country_pricing._foreign_currency_state()["paused_until"] = 0.0


def test_foreign_currency_works_when_razorpay_accepts_it(env):
    db, rzp, _notes, _session, monkeypatch = env
    lk = {"country": "LK", "currency": "LKR", "rate": 3.5}
    monkeypatch.setattr(country_pricing, "pricing_context", lambda: dict(lk))
    billing.create_checkout("student_year")
    assert (rzp.created[-1]["currency"], rzp.created[-1]["amount"]) == ("LKR", 379000)
    assert country_pricing.foreign_currency_enabled()


def test_server_error_is_not_retried_in_inr(env):
    _db, rzp, _notes, _session, monkeypatch = env

    def broken(*_a, **_k):
        resp = requests.Response()
        resp.status_code = 500
        raise requests.HTTPError("down", response=resp)

    monkeypatch.setattr(billing, "_razorpay", broken)
    with pytest.raises(requests.HTTPError):
        billing.create_checkout("student_year")


def test_owner_switch_keeps_everyone_on_inr(monkeypatch):
    monkeypatch.setenv("INTERNATIONAL_PRICING", "false")
    assert country_pricing.pricing_context() == {"country": "IN", "currency": "INR", "rate": 1.0}


def test_pending_payment_is_found_once_per_sign_in(env):
    db, rzp, _notes, session, _ = env
    billing.create_checkout("student_year")
    pay = db.tables["payments"][-1]
    rzp.pay(pay["payment_link_id"])
    assert billing.auto_check_pending_payments() == 1
    assert pay["status"] == "paid" and session["payment_auto_activated"] == 1
    gets = rzp.gets
    assert billing.auto_check_pending_payments() == 0 and rzp.gets == gets  # not again in this session


# ------------------------------------------------------------------ colleges
def test_college_payment_activates_college_and_tells_owner(env):
    db, rzp, notes, *_ = env
    order = _college_order(db)
    notes.clear()
    assert rzp.created[-1]["amount"] == 50 * 1111 * 100 and rzp.created[-1]["currency"] == "INR"
    assert rzp.created[-1]["customer"]["contact"] == "+919876543210"
    assert billing.confirm_college_payment_link(order["payment_link_id"]) == "created"
    rzp.pay(order["payment_link_id"])
    assert billing.confirm_college_payment_link(order["payment_link_id"]) == "activated"
    assert order["status"] == "activated"
    assert len(notes) == 1 and "activated" in notes[0][0]
    assert billing.confirm_college_payment_link(order["payment_link_id"]) == "activated"
    assert len(notes) == 1  # the owner is told once


def test_college_activation_failure_waits_for_owner_and_retries(env):
    db, rzp, notes, *_ = env
    db.college_fails = RuntimeError("The Dean email is already a student in another ORINNCO college")
    order = _college_order(db)
    rzp.pay(order["payment_link_id"])
    assert billing.confirm_college_payment_link(order["payment_link_id"]) == "paid"
    assert order["status"] == "paid"
    assert "NEEDS ACTIVATION" in notes[-1][0] and "already a student" in notes[-1][1]
    db.college_fails = None  # the owner fixed it
    assert billing.confirm_college_payment_link(order["payment_link_id"]) == "activated"


def test_expired_college_link_is_cancelled(env):
    db, rzp, *_ = env
    order = _college_order(db)
    rzp.links[order["payment_link_id"]]["status"] = "expired"
    assert billing.confirm_college_payment_link(order["payment_link_id"]) == "expired"
    assert order["status"] == "cancelled"


def test_owner_recheck_switches_on_everything_paid(env):
    db, rzp, *_ = env
    billing.create_checkout("student_year")
    _college_order(db)
    for row in db.tables["payments"] + db.tables["college_plan_orders"]:
        rzp.pay(row["payment_link_id"])
    result = billing.recheck_all_pending(days=30)
    assert result["plans_activated"] == 1 and result["colleges_activated"] == 1 and result["errors"] == 0


def test_college_seat_costs_one_researcher_plan():
    lk = {"country": "LK", "currency": "LKR", "rate": 3.5}
    india = {"country": "IN", "currency": "INR", "rate": 1.0}
    assert billing.college_seat_price(lk) == billing.local_plan_price("researcher_year", lk)
    assert billing.college_seat_price(india) == 1111
    assert billing.local_plan_price("student_year", india) == 1001


def test_invoice_amounts_use_checkout_exponents():
    from core.invoices import _money

    assert _money(4990, "CLP") == "CLP 4,990"
    assert _money(1500, "JOD") == "JOD 1.500"
    assert _money(9900, "INR") == "INR 99.00"


def test_invoice_email_sends_once_and_resend_really_sends(env):
    db, rzp, _notes, session, monkeypatch = env
    monkeypatch.undo()  # use the real invoice sender with a fake SMTP
    monkeypatch.setattr(billing.st, "session_state", session)
    monkeypatch.setattr(billing, "service_client", lambda: db)
    sent = []
    monkeypatch.setattr(billing, "mail_ready", lambda: True)
    monkeypatch.setattr(billing, "_deliver", lambda to, subject, text, html=None, attachment=None:
                        sent.append(to) or attachment[1].startswith(b"%PDF"))
    pay = {"id": "p1", "user_id": "user-1", "email": "student@example.com", "plan_id": "student_year",
           "amount_paise": 9900, "amount_minor": 9900, "currency": "INR", "status": "paid",
           "reference_id": "r1", "invoice_email_sent_at": None}
    db.tables["payments"].append(pay)
    assert billing._send_branded_invoice_email(db, dict(pay)) and sent == ["student@example.com"]
    assert pay["invoice_email_sent_at"]
    assert billing._send_branded_invoice_email(db, dict(pay)) and len(sent) == 1  # automatic: only once
    assert billing.email_my_paid_invoice("p1") and len(sent) == 2               # user asked: sent again
    assert billing.email_my_paid_invoice("p1") and len(sent) == 2               # not twice in a minute
