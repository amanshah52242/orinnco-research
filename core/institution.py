"""ORINNCO Institutional Partnership: quotations, agreements, yearly payments and renewal reminders.

Flow: the institution applies -> the owner approves (price can be changed) -> the authorised person accepts the
agreement -> payment -> the college dashboard is switched on. Nothing here runs until the page is opened;
the payment and renewal check runs at most once an hour in the background.

Agreements live in the table institution_contracts, payments in college_plan_orders (with contract_id).
"""
import datetime as dt
import hmac
import logging
import math
import re
import secrets
import threading
import uuid
from decimal import ROUND_HALF_UP, Decimal
from urllib.parse import urlencode

import streamlit as st

from core import billing, country_pricing

log = logging.getLogger("orinnco.institution")
TABLE = "institution_contracts"
YEAR_DAYS = 365
MAX_SEATS = 20000
# OWNER: the institution chooses any agreement duration between these two, in months. The price is per year, month by month.
MIN_MONTHS, MAX_MONTHS = 1, 120
# OWNER: discount when everything is paid at once: full years -> percent. Longer agreements get the last one.
# (You can change it for each agreement when you approve it.)
ADVANCE_DISCOUNT = {1: 0, 2: 8, 3: 10}
PAY_EARLY_DAYS = 90          # the next yearly payment opens this many days before the due date
REMINDER_DAYS = (30, 60, 90)
LATE_DAYS = (0, 7, 30)        # reminders on the due date and after it, while the access is paused
PILOT_SEATS = 30            # free pilot: at most this many students, for 2 to 4 weeks
PILOT_DAYS = (14, 21, 28)
MAX_CAMPUSES = 10
MAX_EXTRA_SEATS = 5000
TERMS_VERSION = "2026-12"
TYPES = ["Government", "Government-aided", "Private", "Research institute", "Laboratory", "Other"]
STATUS = {"submitted": "🕓 Waiting for ORINNCO approval", "approved": "✍️ Ready to accept", "signed": "💳 Payment pending",
          "active": "✅ Active", "rejected": "Not approved", "cancelled": "Cancelled"}


class ContractError(ValueError):
    """A problem to show to the person as it is."""


def _db():
    return billing.service_client()


def _now():
    return dt.datetime.now(dt.timezone.utc)


MAX_PER_HOUR = 20  # applications from everybody together


@st.cache_data(ttl=300, show_spinner=False)
def ready():
    """False until the migration has been run and the service key is set."""
    try:
        billing.service_client().table(TABLE).select("id").limit(1).execute()
        return True
    except Exception as exc:
        log.info("institution agreements not ready: %s", exc)
        return False


# ------------------------------------------------------------------ price
def advance_discount(months, model):
    return max((d for years, d in ADVANCE_DISCOUNT.items() if months >= years * 12), default=0) if model == "advance" else 0


def term_months(c):
    return int(c.get("duration_months") or c["duration_years"] * 12)


def term(c):
    return billing.term_text(term_months(c))


def months_days(months):
    """12 months are 365 days; other months are rounded up, in favour of the institution."""
    return math.ceil(months * YEAR_DAYS / 12)


def payment_months(months, model):
    """How many months each payment covers: 30 months paid yearly -> [12, 12, 6]."""
    months = int(months)
    if model == "advance" or months <= 12:
        return [months]
    return [12] * (months // 12) + ([months % 12] if months % 12 else [])


def quote(seats, months, model, rate, currency="INR", discount=None, tax=0):
    """Every number of a quotation. One payment covers up to one year (annual) or the whole term (advance).
    `due` is the first payment and `last` the last one, which is smaller when the last year is not a full year."""
    unit = Decimal(1).scaleb(-country_pricing.currency_exponent(currency))

    def money(x):
        return x.quantize(unit, ROUND_HALF_UP)
    discount = Decimal(str(advance_discount(months, model) if discount is None else discount))
    annual = money(Decimal(str(rate)) * int(seats))
    parts = []
    for covered in payment_months(months, model):
        base = money(annual * covered / 12)
        off = money(base * discount / 100)
        tax_amount = money((base - off) * Decimal(str(tax or 0)) / 100)
        parts.append((base, off, tax_amount, base - off + tax_amount))
    base, off, tax_amount, due = parts[0]
    bases, offs, taxes, dues = (sum(x) for x in zip(*parts))
    return {"annual": annual, "payments": len(parts), "base": base, "discount": off, "tax": tax_amount, "due": due,
            "last": parts[-1][3], "dues": [p[3] for p in parts], "total": dues, "before_tax": bases - offs,
            "full_price": bases, "saved": offs, "tax_total": taxes}


def seats_now(c):
    return int(c["seats"]) + int(c.get("added_seats") or 0)


def contract_quote(c, signed=False):
    """signed=True: exactly what was accepted. Otherwise with the seats added later (for the next yearly payments)."""
    return quote(c["seats"] if signed else seats_now(c), term_months(c), c["payment_model"], c["rate"], c["currency"],
                 c["discount_percent"], c["tax_percent"])


def seat_quote(c, extra):
    """Pro-rata price of more seats: only for the days left in the period that is already paid."""
    end = billing._parse_time(c.get("paid_until"))
    if c["status"] != "active" or c.get("kind") == "pilot" or not end or end <= _now():
        raise ContractError("Seats can be added only while the agreement is active.")
    extra = int(extra or 0)
    if not 1 <= extra <= MAX_EXTRA_SEATS:
        raise ContractError(f"Please choose between 1 and {MAX_EXTRA_SEATS:,} more students.")
    days = max(1, math.ceil((end - _now()).total_seconds() / 86400))
    unit = Decimal(1).scaleb(-country_pricing.currency_exponent(c["currency"]))
    amount = (Decimal(str(c["rate"])) * extra * days / YEAR_DAYS * (100 - Decimal(str(c["discount_percent"]))) / 100
              * (100 + Decimal(str(c["tax_percent"]))) / 100).quantize(unit, ROUND_HALF_UP)
    return {"extra": extra, "days": days, "amount": max(amount, Decimal(1)), "open": True, "number": 1, "of": 1}


def money(amount, currency):
    text = country_pricing.format_price(amount, currency)
    if currency == "INR":  # Indian grouping: 2,23,500
        whole, dot, rest = text[1:].replace(",", "").partition(".")
        head, tail = whole[:-3], whole[-3:]
        text = "₹" + (re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head) + "," if head else "") + tail + dot + rest
    return text


# ------------------------------------------------------------------ apply
def _clean(data, key, size):
    return re.sub(r"\s+", " ", str(data.get(key) or "")).strip()[:size]


def parse_campuses(text, total_seats, main_email):
    """One campus per line: name, students, admin name, admin email. Returns a list, or raises with a clear message."""
    out, emails, names = [], {main_email}, set()
    for n, line in enumerate([x for x in (text or "").splitlines() if x.strip()], 1):
        parts = [re.sub(r"\s+", " ", p).strip() for p in line.split(",")]
        if len(parts) != 4 or not re.fullmatch(r"\d{1,6}", parts[1]) or int(parts[1]) < 1 or min(len(parts[0]), len(parts[2])) < 2:
            raise ContractError(f"Campus line {n}: please write it as: campus name, students, admin name, admin email")
        email = parts[3].lower()
        if not re.fullmatch(billing.EMAIL_RE, email) or email in emails:
            raise ContractError(f"Campus line {n}: please use a valid admin email that is different for every campus.")
        if parts[0].casefold() in names:
            raise ContractError(f"Campus line {n}: this campus is already in the list.")
        emails.add(email)
        names.add(parts[0].casefold())
        out.append({"name": parts[0][:80], "seats": int(parts[1]), "admin_name": parts[2][:120], "admin_email": email[:150]})
    if len(out) > MAX_CAMPUSES:
        raise ContractError(f"Please list up to {MAX_CAMPUSES} other campuses.")
    if out and sum(c["seats"] for c in out) >= total_seats:
        raise ContractError("The students of the other campuses must be fewer than the total number of students, "
                            "because the main campus needs seats too.")
    return out


def _duration(months):
    """duration_years is the number of yearly periods (the last one can be shorter)."""
    return {"duration_months": int(months), "duration_years": math.ceil(int(months) / 12)}


def submit_application(data):
    """Save an application. The price is worked out here, never taken from the browser. Returns the agreement."""
    row = {k: _clean(data, k, n) for k, n in (("institution_name", 150), ("contact_name", 100), ("designation", 100),
                                              ("admin_name", 120), ("phone", 30), ("city", 100), ("departments", 500),
                                              ("message", 1000))}
    row["contact_email"] = _clean(data, "contact_email", 150).lower()
    row["admin_email"] = _clean(data, "admin_email", 150).lower() or row["contact_email"]
    row["admin_name"] = row["admin_name"] or row["contact_name"]
    if min(len(row["institution_name"]), len(row["contact_name"]), len(row["designation"]), len(row["admin_name"])) < 2:
        raise ContractError("Please fill in the institution name, contact person and designation.")
    for key, label in (("contact_email", "official email"), ("admin_email", "portal admin email")):
        if not re.fullmatch(billing.EMAIL_RE, row[key]):
            raise ContractError(f"Please enter a valid {label}.")
    seats, months, model = int(data.get("seats") or 0), int(data.get("months") or 0), data.get("model")
    pilot = data.get("kind") == "pilot"
    if pilot:
        months, model = 12, "annual"
    if not 1 <= seats <= MAX_SEATS:
        raise ContractError(f"Please choose between 1 and {MAX_SEATS:,} students. For more, write to {billing.support_email()}.")
    if not MIN_MONTHS <= months <= MAX_MONTHS or model not in ("annual", "advance"):
        raise ContractError(f"Please choose a duration from {billing.term_text(MIN_MONTHS)} to {billing.term_text(MAX_MONTHS)} "
                            "and a payment method.")
    if pilot:
        if seats > PILOT_SEATS:
            raise ContractError(f"A free pilot is for up to {PILOT_SEATS} students.")
        if any(c.get("kind") == "pilot" and c["status"] in ("submitted", "active") for e in {row["contact_email"], row["admin_email"]}
               for c in mine(e)):
            raise ContractError("Your institution already has a pilot. Please apply for an agreement to continue.")
    scope = "departments" if data.get("scope") == "departments" else "all"
    if scope == "departments" and len(row["departments"]) < 2:
        raise ContractError("Please write the departments this licence is for.")
    campuses = [] if pilot else parse_campuses(data.get("campuses"), seats, row["admin_email"])
    since = (_now() - dt.timedelta(days=1)).isoformat()
    recent = (_db().table(TABLE).select("id").eq("contact_email", row["contact_email"]).gte("created_at", since)
              .limit(3).execute().data or [])
    if len(recent) >= 3:
        raise ContractError("We already have your applications from today. ORINNCO will contact you soon.")
    hour = (_now() - dt.timedelta(hours=1)).isoformat()  # a flood of made-up applications must not fill the owner's inbox
    if len(_db().table(TABLE).select("id").gte("created_at", hour).limit(MAX_PER_HOUR).execute().data or []) >= MAX_PER_HOUR:
        raise ContractError(f"We are receiving many applications right now. Please write to {billing.support_email()}.")
    context = country_pricing.pricing_context()
    rate = billing.college_seat_price(context)
    start = data.get("start_date")
    row.update(institution_type=data.get("institution_type") if data.get("institution_type") in TYPES else "Other",
               seats=seats, **_duration(months), payment_model=model,
               start_date=start.isoformat() if isinstance(start, dt.date) else None,
               country=context["country"], currency=context["currency"], list_rate=rate, rate=rate,
               discount_percent=advance_discount(months, model), tax_percent=0, status="submitted",
               access_token=secrets.token_urlsafe(32), terms_version=TERMS_VERSION, years_paid=0,
               added_seats=0, kind="pilot" if pilot else "agreement", scope=scope, campuses=campuses,
               partner_id="ORN-P-" + secrets.token_hex(4).upper())
    for key in ("phone", "city", "departments", "message"):
        row[key] = row[key] or None
    saved = _db().table(TABLE).insert(row).execute().data[0]
    q = contract_quote(saved)
    billing._notify_owner(
        f"New {'pilot request' if pilot else 'institutional application'}: {saved['institution_name']} ({seats} students)",
        f"{summary(saved)}\nContact: {row['contact_name']}, {row['designation']} <{row['contact_email']}> {row['phone'] or ''}\n"
        + ("Free pilot" if pilot else f"Total: {money(q['total'], saved['currency'])}") + "\n\nOpen Admin > Agreements to answer it.")
    return saved


def paid_return(params):
    """Back from Razorpay: check the signed link, ask Razorpay and switch the dashboard on.
    Returns (result, agreement or None). The agreement is given only when Razorpay's signature is right."""
    link_id = params.get("razorpay_payment_link_id") or ""
    if not re.fullmatch(r"plink_[A-Za-z0-9]{6,30}", link_id) or not params.get("razorpay_signature") or not billing.signature_ok(params):
        return "invalid", None
    result = billing.confirm_college_payment_link(link_id)
    rows = _db().table("college_plan_orders").select("contract_id").eq("payment_link_id", link_id).limit(1).execute().data or []
    return result, get(rows[0]["contract_id"]) if rows and rows[0].get("contract_id") else None


def summary(c):
    if c.get("kind") == "pilot":
        return f"{c.get('contract_no') or ''} · {c['institution_name']} · free pilot · {c['seats']} students".strip(" ·")
    model = "full advance payment" if c["payment_model"] == "advance" else "yearly payments"
    if term_months(c) <= 12:
        model = "one payment"
    return (f"{c.get('contract_no') or ''} · {c['institution_name']} · {seats_now(c):,} students · "
            f"{term(c)} · {model}").strip(" ·")


# ------------------------------------------------------------------ read
def get(contract_id):
    rows = _db().table(TABLE).select("*").eq("id", contract_id).limit(1).execute().data or []
    return rows[0] if rows else None


def by_link(contract_no, token):
    """The agreement behind the private link in the approval email, or None."""
    if not re.fullmatch(r"ORN-INST-\d{4}-\d{4,8}", contract_no or "") or not token:
        return None
    rows = _db().table(TABLE).select("*").eq("contract_no", contract_no).limit(1).execute().data or []
    return rows[0] if rows and hmac.compare_digest(rows[0]["access_token"].encode(), token.encode()) else None


def mine(email):
    """Agreements where the signed-in person is the contact or the portal admin."""
    email, found = (email or "").strip().lower(), {}
    if email:
        for col in ("contact_email", "admin_email"):
            for r in _db().table(TABLE).select("*").eq(col, email).limit(20).execute().data or []:
                found[r["id"]] = r
    return sorted(found.values(), key=lambda r: str(r["created_at"]), reverse=True)


def all_contracts():
    return _db().table(TABLE).select("*").order("created_at", desc=True).limit(500).execute().data or []


def payments(contract_id):
    return (_db().table("college_plan_orders").select("*").eq("contract_id", contract_id)
            .order("created_at", desc=True).limit(50).execute().data or [])


def private_link(c):
    return f"{billing.app_url()}/institutional?" + urlencode({"agreement": c["contract_no"], "key": c["access_token"]})


# ------------------------------------------------------------------ owner decisions, acceptance
def _change(c, allowed, values):
    """Update only if the status is still what the person saw. Returns the new row."""
    rows = (_db().table(TABLE).update(values).eq("id", c["id"]).in_("status", allowed).execute().data or [])
    if not rows:
        raise ContractError("This agreement was changed meanwhile. Please reload the page.")
    return rows[0]


def approve(c, by, seats=None, rate=None, discount=None, tax=None, months=None):
    """Owner approves (or, before it is accepted, corrects) the quotation. Returns (agreement, emailed)."""
    if c.get("kind") == "pilot":
        raise ContractError("A pilot is started with the pilot button.")
    if seats is not None and seats <= sum(x["seats"] for x in c.get("campuses") or []):
        raise ContractError("The total must be more than the seats of the other campuses together.")
    values = {"status": "approved", "approved_at": _now().isoformat(), "approved_by": (by or "ORINNCO")[:150]}
    for key, value, low, high in (("seats", seats, 1, 100000), ("rate", rate, 0.01, 1e7),
                                  ("discount_percent", discount, 0, 90), ("tax_percent", tax, 0, 50)):
        if value is not None:
            if not low <= value <= high:
                raise ContractError(f"{key.replace('_', ' ').capitalize()} is out of range.")
            values[key] = value
    if months is not None:
        if not MIN_MONTHS <= months <= MAX_MONTHS:
            raise ContractError("Duration is out of range.")
        values.update(_duration(months))
    new = _change(c, ["submitted", "approved"], values)
    q = contract_quote(new)
    return new, _mail(new, f"Your ORINNCO agreement {new['contract_no']} is ready", "Your partnership is approved",
                      "Please open your private link, read the agreement and accept it. Payment opens after that.",
                      [("Agreement", new["contract_no"]), ("Students", f"{new['seats']:,}"),
                       ("Duration", term(new)), ("First payment", money(q["due"], new["currency"]))])


def start_pilot(c, by, days):
    """Owner starts a free pilot: a real workspace that ends by itself. Buying later continues in the same workspace."""
    from core import college
    if c.get("kind") != "pilot" or int(days) not in PILOT_DAYS:
        raise ContractError("Please choose 14, 21 or 28 days.")
    end = _now() + dt.timedelta(days=int(days))
    new = _change(c, ["submitted"], {"status": "active", "approved_at": _now().isoformat(), "approved_by": (by or "ORINNCO")[:150],
                                     "starts_at": _now().isoformat(), "paid_until": end.isoformat()})
    try:
        room = college.create_college(c["institution_name"], "custom", c["seats"], end, c["admin_email"], c["admin_name"],
                                      city=c.get("city") or "", note=f"Free pilot · {c['contract_no']}", by=by)
        _db().table("colleges").update({"contract_id": c["id"]}).eq("id", room["id"]).execute()
        new = _change(new, ["active"], {"college_id": room["id"]})
    except Exception as exc:
        _db().table(TABLE).update({"status": "submitted", "paid_until": None, "starts_at": None}).eq("id", c["id"]).execute()
        if isinstance(exc, college.CollegeError):
            raise ContractError(str(exc)) from exc
        raise
    last = f"{end.astimezone(billing.IST):%d %b %Y}"
    return new, _mail(new, "Your free ORINNCO pilot has started", "Your free pilot is active",
                      f"Please sign in to ORINNCO with {new['admin_email']} (or sign up with it) and open Institutions "
                      "to add students.", [("Students", new["seats"]), ("Pilot ends on", last), ("Cost", "Free")])


def close(c, status):
    """Owner: reject an application, or cancel an agreement that is not paid yet."""
    return _change(c, ["submitted", "approved", "signed"], {"status": status})


def accept(c, name, designation, seen):
    """The authorised person accepts. `seen` is the agreement as shown to them, so a price changed
    by the owner in the meantime can never be accepted by mistake."""
    name, designation = _clean({"n": name}, "n", 120), _clean({"n": designation}, "n", 120)
    if not re.search(r"[A-Za-z]{2}", name) or not re.search(r"[A-Za-z]{2}", designation):
        raise ContractError("Please type your full name and designation in English letters.")
    fresh = get(c["id"])
    if not fresh or any(str(fresh.get(k)) != str(seen.get(k)) for k in ("approved_at", "seats", "rate", "discount_percent", "tax_percent", "duration_months")):
        raise ContractError("The agreement was updated. Please reload the page and read it again.")
    new = _change(c, ["approved"], {"status": "signed", "signatory_name": name, "signatory_designation": designation,
                                    "signed_at": _now().isoformat()})
    billing._notify_owner(f"Agreement accepted: {new['institution_name']}",
                          f"{summary(new)}\nAccepted by {name}, {designation}.\nPayment is open for them now.")
    return new


# ------------------------------------------------------------------ payment
def next_payment(c):
    """The payment the institution owes next, or None when everything is paid. `open` = can be paid now."""
    if c["status"] not in ("signed", "active") or c.get("kind") == "pilot":
        return None
    paid = int(c.get("years_paid") or 0)
    if paid >= c["duration_years"]:   # an advance payment counts for all of them
        return None
    covers = payment_months(term_months(c), c["payment_model"])
    n = min(paid, len(covers) - 1)
    due_at = billing._parse_time(c.get("paid_until")) if paid else None
    return {"number": n + 1, "of": len(covers), "days": months_days(covers[n]), "amount": contract_quote(c)["dues"][n], "due_at": due_at,
            "open": due_at is None or _now() >= due_at - dt.timedelta(days=PAY_EARLY_DAYS)}


def _order_row(c, pay, amount_minor, currency, country):
    return {"institution_name": c["institution_name"], "buyer_name": c["contact_name"], "buyer_email": c["contact_email"],
            "phone": c.get("phone"), "city": c.get("city"), "tier": "custom", "seat_limit": pay.get("extra") or seats_now(c),
            "dean_email": c["admin_email"], "dean_name": c["admin_name"], "second_admin_role": "hod",
            "amount_paise": amount_minor, "amount_minor": amount_minor, "currency": currency, "country": country,
            "contract_id": c["id"], "extra_seats": pay.get("extra", 0),
            "term_days": pay["days"]}


def _payable(contract_id, extra=0):
    c = get(contract_id)
    if c and extra:
        return c, seat_quote(c, extra)
    pay = next_payment(c) if c else None
    if not pay:
        raise ContractError("There is nothing to pay on this agreement now.")
    return c, pay


def _settle_open_orders(c, seats=False):
    """Never two live links for one payment. Returns the link that is still open, or None.
    Raises if a payment has just been found."""
    for order in payments(c["id"]):
        if order["status"] not in ("pending", "paid") or bool(order.get("extra_seats")) != seats:
            continue
        status = billing.confirm_college_payment_link(order["payment_link_id"]) if order.get("payment_link_id") else order["status"]
        if status in ("activated", "paid"):
            raise ContractError("This payment has already been received. Please reload the page.")
        if status in ("created", "partially_paid", "currency_mismatch"):
            return order
    return None


def _cancel_link(order):
    billing._razorpay("POST", f"/payment_links/{order['payment_link_id']}/cancel")
    _db().table("college_plan_orders").update({"status": "cancelled"}).eq("id", order["id"]).execute()


def start_payment(contract_id, extra=0):
    """The Razorpay link for the next payment. The amount always comes from the accepted agreement."""
    if not billing.payment_option_added():
        raise ContractError("Online payment is not available right now. Please write to " + billing.support_email() + ".")
    c, pay = _payable(contract_id, extra)
    if not pay["open"]:
        raise ContractError("The next payment is not open yet.")
    order = _settle_open_orders(c, bool(extra))
    if order and int(order.get("extra_seats") or 0) == int(extra):
        return order["short_url"]
    if order:  # another number of seats was chosen before
        _cancel_link(order)
    reference = "ornc_" + uuid.uuid4().hex[:20]
    customer = {"name": c["contact_name"], "email": c["contact_email"]}
    phone = re.sub(r"[^0-9+]", "", c.get("phone") or "")[:20]
    if len(re.sub(r"\D", "", phone)) >= 8:
        customer["contact"] = phone
    payload = {
        "accept_partial": False, "reference_id": reference, "customer": customer,
        "description": f"ORINNCO {c['contract_no']} · " + (f"{extra} more students" if extra else
                                                             f"payment {pay['number']} of {pay['of']} · {seats_now(c)} students"),
        "notify": {"sms": False, "email": False}, "reminder_enable": False,
        "notes": {"reference_id": reference, "product": "institution_agreement", "agreement": c["contract_no"]},
        "callback_url": billing.app_url() + "/institutional", "callback_method": "get",
    }
    if extra:  # the pro-rata price is for today, so this link closes after 3 days
        payload["expire_by"] = int((_now() + dt.timedelta(days=3)).timestamp())

    def price(context):
        if context["currency"] == c["currency"]:
            return pay["amount"]
        # Razorpay refused the local currency: the same agreement in rupees (keeps any agreed discount).
        share = Decimal(str(c["rate"])) / Decimal(str(c["list_rate"]))
        inr_context = {"country": c.get("country", "IN"), "currency": "INR", "rate": 1.0}
        rupees = dict(c, currency="INR", rate=billing.college_seat_price(inr_context) * share)
        return seat_quote(rupees, extra)["amount"] if extra else contract_quote(rupees)["dues"][pay["number"] - 1]
    st.session_state.pop("checkout_currency_note", None)
    link, context, _amount, minor = billing._new_payment_link(
        payload, price, {"country": c["country"], "currency": c["currency"], "rate": 1.0})
    _db().table("college_plan_orders").insert(dict(
        _order_row(c, pay, minor, context["currency"], context["country"]), reference_id=reference,
        payment_link_id=link["id"], short_url=link["short_url"], status="pending", method="razorpay")).execute()
    return link["short_url"]


def record_offline(contract_id, bank_ref, extra=0):
    """Owner: the money came by bank transfer, cheque or DD. Switches the workspace on."""
    bank_ref = _clean({"r": bank_ref}, "r", 80)
    if len(bank_ref) < 4:
        raise ContractError("Enter the bank reference (UTR), cheque or DD number.")
    c, pay = _payable(contract_id, extra)
    if not pay["open"]:
        raise ContractError("The next payment is not open yet.")
    order = _settle_open_orders(c, bool(extra))
    if order:  # close the online link first, so the same bill cannot be paid twice
        _cancel_link(order)
    minor = country_pricing.minor_units(pay["amount"], c["currency"])
    order = _db().table("college_plan_orders").insert(dict(
        _order_row(c, pay, minor, c["currency"], c["country"]), reference_id="ornb_" + uuid.uuid4().hex[:20],
        status="paid", method="offline", offline_ref=bank_ref, paid_at=_now().isoformat())).execute().data[0]
    billing.activate_college_order(order["id"])
    payment_received(order)
    billing._send_college_receipt_email(order, bank_ref)
    return get(contract_id)


# ------------------------------------------------------------------ partner certificate, yearly receipts
def is_partner(c):
    end = billing._parse_time(c.get("paid_until"))
    return bool(c["status"] == "active" and c.get("kind") != "pilot" and end and end > _now())


def lookup_partner(partner_id):
    """Public check of a partner certificate. Gives only the name, city, number and dates; never the private key."""
    partner_id = (partner_id or "").strip().upper()
    if not re.fullmatch(r"ORN-P-[0-9A-F]{8}", partner_id):
        return None
    rows = _db().table(TABLE).select("*").eq("partner_id", partner_id).limit(1).execute().data or []
    if not rows or rows[0].get("kind") == "pilot" or not rows[0].get("paid_until"):
        return None
    c = rows[0]
    return {"name": c["institution_name"], "city": c.get("city") or "", "valid": is_partner(c), "until": c["paid_until"]}


def year_receipts():
    """(start of this Indian financial year, rupees received in it, number of payments in other currencies)."""
    today = _now().astimezone(billing.IST).date()
    start = dt.date(today.year if today.month >= 4 else today.year - 1, 4, 1)
    since = dt.datetime.combine(start, dt.time(), tzinfo=billing.IST).astimezone(dt.timezone.utc).isoformat()
    rupees = other = 0
    for table, paid in (("payments", ["paid"]), ("college_plan_orders", ["paid", "activated"])):
        for r in (_db().table(table).select("amount_minor,currency,status,paid_at").in_("status", paid)
                  .gte("paid_at", since).limit(10000).execute().data or []):
            if (r.get("currency") or "INR") == "INR":
                rupees += int(r["amount_minor"])
            else:
                other += 1
    return start, rupees / 100, other


# ------------------------------------------------------------------ email and renewal reminders
def _mail(c, subject, title, intro, rows, files=None):
    """Short branded email with the private link, and PDFs if given. True if it was sent."""
    if not billing.mail_ready():
        return False
    from html import escape
    link = private_link(c)
    table = "".join(f"<tr><td style='padding:6px 0;color:#626c82'>{escape(k)}</td><td style='padding:6px 0;text-align:right'>"
                    f"<b>{escape(str(v))}</b></td></tr>" for k, v in rows)
    html = ("<div style='max-width:560px;margin:auto;font-family:Arial,sans-serif;color:#161c2d;font-size:14px;line-height:1.6'>"
            "<div style='background:#0b1022;color:#fff;padding:18px 24px;font-size:20px;font-weight:bold'>&#127760; ORINNCO</div>"
            f"<div style='padding:22px 24px'><h2 style='margin:0 0 10px'>{escape(title)}</h2>"
            f"<p>Dear {escape(c['contact_name'])},</p><p>{escape(intro)}</p><table width='100%'>{table}</table>"
            f"<p style='margin:22px 0'><a href='{escape(link)}' style='background:#1f80e6;color:#fff;padding:12px 20px;"
            "border-radius:8px;text-decoration:none;font-weight:bold'>Open the agreement</a></p>"
            "<p style='color:#626c82'>This link is private to your institution. Please do not share it publicly.<br>"
            f"Questions: {escape(billing.support_email())}</p></div></div>")
    text = f"{title}\n\nDear {c['contact_name']},\n{intro}\n\n" + "\n".join(f"{k}: {v}" for k, v in rows) + f"\n\n{link}"
    try:
        billing._deliver(c["contact_email"], subject, text, html, files)
        return True
    except Exception:
        log.exception("Agreement email failed for %s", c.get("contract_no"))
        return False


def _tell_admins(c, title, message):
    """The bell of every Dean, HOD and lab instructor of this agreement (all campuses). Never raises."""
    try:
        from core import college
        for room in _db().table("colleges").select("id").eq("contract_id", c["id"]).limit(MAX_CAMPUSES + 1).execute().data or []:
            college.notify_college(room["id"], title, message, kind="payment", role="admin")
    except Exception as exc:
        log.warning("college admins were not told: %s", exc)


def _replaced(c):
    """The college already continues with a newer agreement, so this one needs no reminder."""
    if not c.get("college_id"):
        return False
    room = _db().table("colleges").select("contract_id").eq("id", c["college_id"]).limit(1).execute().data or []
    return bool(room and room[0].get("contract_id") and room[0]["contract_id"] != c["id"])


def _reminder_stage(c, end, now):
    """'30' = within 30 days before the date, 'late7' = 7 days after it, None = nothing to say now."""
    if end <= now:
        return "late" + str(max(d for d in LATE_DAYS if now - end >= dt.timedelta(days=d)))
    # A short agreement is not reminded in its first half: under two months only once, 7 days before the end.
    stages = [7] if c.get("kind") == "pilot" else [d for d in REMINDER_DAYS if 2 * d <= months_days(term_months(c))] or [7]
    return next((str(d) for d in stages if end - now <= dt.timedelta(days=d)), None)


def _reminder(c, stage, day):
    """(subject, title, text, rows) of one reminder."""
    pay, late = next_payment(c), stage.startswith("late")
    if pay:
        rows = [("Agreement", c["contract_no"]), ("Payment", f"{pay['number']} of {pay['of']}"), ("Due date", day),
                ("Amount", money(pay["amount"], c["currency"]))]
        if late:
            return (f"ORINNCO: access is paused, payment was due on {day}", "Your access is paused",
                    f"Year {pay['number'] - 1} of your agreement is complete, and the payment for year {pay['number']} was due on {day}. "
                    "Access is paused until it is paid. It starts again as soon as the payment is confirmed. "
                    "Your students, homework and results are safe.", rows)
        return (f"ORINNCO: yearly payment due on {day}", "Your next yearly payment is open",
                f"Year {pay['number']} of your agreement starts after {day}. Nothing is deducted automatically: please pay from your "
                "private link before this date. If it is late, access pauses and starts again when the payment is confirmed.", rows)
    if c.get("kind") == "pilot":
        text = (f"Your free pilot {'ended' if late else 'ends'} on {day}. To continue in the same workspace, please apply for an "
                f"agreement on the ORINNCO Institutional page with the same admin email ({c['admin_email']}).")
        return (f"ORINNCO: your free pilot {'ended' if late else 'ends'} on {day}",
                "Your pilot has ended" if late else "Your pilot is ending soon", text, [("Pilot end", day)])
    text = (f"Your agreement {'ended' if late else 'ends'} on {day}. To continue{'' if late else ' without a break'}, please apply for a "
            "new term on the ORINNCO Institutional page.")
    return (f"ORINNCO: your agreement {'ended' if late else 'ends'} on {day}",
            "Your agreement has ended" if late else "Time to plan your renewal", text,
            [("Agreement", c["contract_no"]), ("End date", day)])


def send_due_reminders():
    """Tell institutions, by email and on the bell in the app, 90, 60 and 30 days before the next payment or the end date,
    on the day itself, and 7 and 30 days after it. Each one is sent once."""
    now, sent = _now(), 0
    rows = (_db().table(TABLE).select("*").eq("status", "active")
            .gte("paid_until", (now - dt.timedelta(days=max(LATE_DAYS) + 15)).isoformat())
            .lte("paid_until", (now + dt.timedelta(days=max(REMINDER_DAYS))).isoformat()).limit(500).execute().data or [])
    for c in rows:
        end = billing._parse_time(c["paid_until"])
        stage = _reminder_stage(c, end, now)
        old, key = c.get("reminder_key"), f"{end:%Y-%m-%d}/{stage}"
        if stage is None or old == key or _replaced(c):
            continue
        claim = _db().table(TABLE).update({"reminder_key": key}).eq("id", c["id"])
        claim = claim.is_("reminder_key", "null") if old is None else claim.eq("reminder_key", old)
        if not claim.execute().data:  # another copy of the app took it
            continue
        subject, title, text, facts = _reminder(c, stage, f"{end.astimezone(billing.IST):%d %b %Y}")
        if billing.mail_ready() and not _mail(c, subject, title, text, facts):   # tried again at the next check
            _db().table(TABLE).update({"reminder_key": old}).eq("id", c["id"]).execute()
            continue
        _tell_admins(c, title, text)
        sent += 1
    return sent


def _send_documents(c, until):
    """The accepted agreement and the partner certificate as PDFs, to the official email. The receipt goes in its own email."""
    if not billing.mail_ready():
        return False
    from core.institution_pdf import agreement_pdf, partner_certificate_pdf
    return _mail(c, f"Your ORINNCO agreement and partner certificate ({c['contract_no']})", "Your partnership is active",
                 f"Thank you for your payment. Your accepted agreement and your partner certificate are attached as PDFs. The payment "
                 f"receipt comes in a separate email. To open the dashboard, sign in with {c['admin_email']}.",
                 [("Agreement", c["contract_no"]), ("Partner ID", c["partner_id"]), ("Access until", until)],
                 [(f"ORINNCO_Agreement_{c['contract_no']}.pdf", agreement_pdf(c, contract_quote(c, signed=True))),
                  (f"ORINNCO_Partner_{c['partner_id']}.pdf", partner_certificate_pdf(c))])


def payment_received(order):
    """After a yearly payment is confirmed: tell the admins that access is on, and email the documents. Never raises."""
    try:
        c = get(order["contract_id"]) if order.get("contract_id") and not order.get("extra_seats") else None
        end = billing._parse_time(c.get("paid_until")) if c else None
        if end:
            _tell_admins(c, "Payment received, access is on",
                         f"Thank you. Your college has access until {end.astimezone(billing.IST):%d %b %Y}.")
            _send_documents(c, f"{end.astimezone(billing.IST):%d %b %Y}")
    except Exception as exc:
        log.warning("payment notice skipped: %s", exc)


def check_open_payments(contract_id=None):
    """Ask Razorpay about links that are still open: somebody may have paid and closed the browser before coming back.
    Returns True when a payment was found, which also switches the access on."""
    q = _db().table("college_plan_orders").select("*").in_("status", ["pending", "paid"])
    q = q.eq("contract_id", contract_id) if contract_id else q.gte("created_at", (_now() - dt.timedelta(days=120)).isoformat())
    found = False
    for order in q.limit(100).execute().data or []:
        if not order.get("contract_id") or not order.get("payment_link_id"):
            continue
        try:
            found = billing.confirm_college_payment_link(order["payment_link_id"]) == "activated" or found
        except Exception as exc:
            log.info("open payment not checked: %s", type(exc).__name__)
    return found


def payment_alert(college):
    """(agreement, next payment, paused) when a yearly payment of this college is open or late, else None."""
    end = billing._parse_time((college or {}).get("valid_until"))
    if not end or not college.get("contract_id") or end - _now() > dt.timedelta(days=PAY_EARLY_DAYS):
        return None
    c = get(college["contract_id"])
    pay = next_payment(c) if c else None
    return (c, pay, end <= _now()) if pay and pay["open"] and pay["due_at"] else None


@st.cache_resource(ttl=3600, show_spinner=False)
def start_reminder_check():
    """Called on every page run, but really works only once in an hour for the whole server, in the background."""
    if not billing._secret("SUPABASE_SERVICE_ROLE_KEY"):
        return False

    def work():
        for job in (check_open_payments, send_due_reminders):   # payments first, so nobody who has paid is reminded
            try:
                job()
            except Exception as exc:
                log.info("%s skipped: %s", job.__name__, exc)
    threading.Thread(target=work, daemon=True, name="orinnco-reminders").start()
    return True
