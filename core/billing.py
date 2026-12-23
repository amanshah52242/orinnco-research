"""Plans, Pro access and Razorpay payments for ORINNCO.

How payment works (no webhook server is needed):
1. A signed-in student picks a plan. We create a Razorpay Payment Link with the
   Razorpay API and save it in the `payments` table as "created".
2. The student pays on Razorpay's page (UPI, card, net banking, wallets).
3. Razorpay sends the student back to /pricing. We ask the Razorpay API whether
   that link is really "paid". Only then the `subscriptions` row is extended.
   The "Check my payment" button does the same check if the redirect failed.

Secrets (in .streamlit/secrets.toml locally, and in Streamlit Cloud > Settings > Secrets):
    RAZORPAY_KEY_ID = "rzp_test_..."          # from Razorpay Dashboard > Account & Settings > API Keys
    RAZORPAY_KEY_SECRET = "..."
    SUPABASE_SERVICE_ROLE_KEY = "..."         # Supabase > Project Settings > API keys (secret / service_role)
    APP_URL = "https://orinnco-research.streamlit.app"
    SUPPORT_EMAIL = "you@example.com"
The service key and the Razorpay secret stay on the server. Never put them in code or on GitHub.
"""
import datetime as dt
import hashlib
import hmac
import os
import re
import time
import uuid

import requests
import streamlit as st

from core.auth import get_authenticated_supabase_client
from core import country_pricing

RAZORPAY_API = "https://api.razorpay.com/v1"

# ------------------------------------------------------------------
# OWNER: prices live here. Amounts are in rupees, inclusive of all taxes.
# ------------------------------------------------------------------
# Individual plans (one person, one year). "plan" is what goes into subscriptions.plan.
PLANS = {
    "student_year": {"name": "Student · 1 year", "price": 99, "days": 365, "plan": "pro",
                     "note": "All 182 lab machines without limits, every 3D lab and certificates"},
    "researcher_year": {"name": "Researcher / PhD · 1 year", "price": 149, "days": 365, "plan": "researcher",
                        "note": "Everything in ORINNCO: all labs plus every research and bioinformatics tool"},
}
# Older plan ids, never sold now; kept only so an old payment link can still be checked.
LEGACY_PLANS = {
    "pro_month": {"name": "Pro · 1 month", "price": 149, "days": 30, "plan": "pro"},
    "pro_6month": {"name": "Pro · 6 months", "price": 599, "days": 182, "plan": "pro"},
    "pro_year": {"name": "Pro · 1 year", "price": 999, "days": 365, "plan": "pro"},
}
# Free accounts (once paid plans are on): this many machine tests / hands-on practicals each month.
# The owner can change it with the app setting "free_lab_credits".
FREE_LAB_CREDITS = 15

# College Premium is fully custom: institutions choose their exact seat count.
COLLEGE_PLANS = []

# OWNER: launch switch.
#   True  = everything is FREE for everyone (all 3D labs and certificates). No payment buttons.
#   False = Free/Student/Researcher plans with Razorpay payments.
# Paid plans can only start after the payment option is added (Razorpay keys and the Supabase
# service key in secrets). Until then everything stays free for everyone, whatever this says.
# You can also set FREE_LAUNCH = "false" in Streamlit secrets instead of editing this line.
FREE_LAUNCH = True

# 3D machines that stay free for everyone (by function name). Every other *_3d tool needs Pro.
FREE_3D_TOOLS = {"microscope_3d"}
PRO_PLANS = {"pro", "college", "researcher"}   # unlimited labs, 3D labs, certificates
RESEARCHER_PLANS = {"researcher"}               # plus every research and bioinformatics tool
PLAN_NAMES = {"pro": "Student plan", "college": "College plan", "researcher": "Researcher / PhD plan"}
PLAN_CACHE_SECONDS = 120


def _secret(name, default=""):
    value = os.environ.get(name, "").strip()
    if value:
        return value
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default


def support_email():
    return _secret("SUPPORT_EMAIL", "orinnco@zohomail.in")


def app_url():
    return _secret("APP_URL", "https://orinnco-research.streamlit.app").rstrip("/")


def _truthy(value):
    value = str(value or "").strip().lower()
    if value in ("true", "1", "yes", "on"):
        return True
    if value in ("false", "0", "no", "off"):
        return False
    return None


SETTINGS_CACHE_SECONDS = 60


def app_setting(key, default=None):
    """A value from the app_settings table (set from the Admin panel). Cached for a minute."""
    cache = st.session_state.get("app_settings_cache")
    if not cache or time.time() > cache["until"]:
        values = {}
        try:
            from core.auth import get_supabase_client
            rows = get_supabase_client().table("app_settings").select("key,value").execute().data or []
            values = {r["key"]: r["value"] for r in rows}
        except Exception:
            values = {}
        cache = {"values": values, "until": time.time() + SETTINGS_CACHE_SECONDS}
        st.session_state["app_settings_cache"] = cache
    return cache["values"].get(key, default)


def payment_option_added():
    """True once the payment option is set up: Razorpay keys and the Supabase service key are in secrets."""
    return bool(_secret("RAZORPAY_KEY_ID") and _secret("RAZORPAY_KEY_SECRET") and _secret("SUPABASE_SERVICE_ROLE_KEY"))


def free_launch():
    """True while everything is free (launch period). Always True until the payment option is added.
    Then: FREE_LAUNCH secret, then the switch in the Admin panel, then the line above."""
    if not payment_option_added():
        return True
    for value in (_secret("FREE_LAUNCH"), app_setting("free_launch")):
        flag = _truthy(value)
        if flag is not None:
            return flag
    return FREE_LAUNCH


def certificates_ready():
    """Certificates are saved with the server-side Supabase service key."""
    return bool(_secret("SUPABASE_SERVICE_ROLE_KEY"))


def _free_now(row):
    """Everything free for this user: no payment option yet, or the free launch (unless the owner asked them to buy)."""
    if not payment_option_added():
        return True
    return free_launch() and not launch_excluded(row)


def free_for_me():
    """True when the signed-in user (or a visitor) gets everything free because of the launch."""
    return _free_now(None if not st.session_state.get("sb_user") else get_subscription())


def payments_ready():
    """True when paid plans are switched on and the Razorpay keys and the Supabase service key are set."""
    return payment_option_added() and not free_for_me()


def plan_info(plan_id):
    """A plan (current or older) by id, or None."""
    return PLANS.get(plan_id) or LEGACY_PLANS.get(plan_id)


def is_test_mode():
    return _secret("RAZORPAY_KEY_ID").startswith("rzp_test_")


def service_client():
    """Supabase client with the service key. Server-side only: it can write plans and certificates."""
    url = _secret("SUPABASE_URL")
    key = _secret("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        raise RuntimeError("Payments are not set up yet.")
    return _shared_service_client(url, key)


@st.cache_resource(show_spinner=False)
def _shared_service_client(url, key):
    """SPEED: one service client for the whole server (it never signs in as a user, so sharing is safe)."""
    from supabase import ClientOptions, create_client
    return create_client(url, key, options=ClientOptions(auto_refresh_token=False, persist_session=False))


def _razorpay(method, path, **kwargs):
    resp = requests.request(
        method, RAZORPAY_API + path,
        auth=(_secret("RAZORPAY_KEY_ID"), _secret("RAZORPAY_KEY_SECRET")),
        timeout=20, **kwargs,
    )
    resp.raise_for_status()
    return resp.json()


# ------------------------------------------------------------------
# Reading the user's plan
# ------------------------------------------------------------------
def _now():
    return dt.datetime.now(dt.timezone.utc)


def _parse_time(value):
    if not value:
        return None
    try:
        return dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def get_subscription(force=False):
    """The signed-in user's subscription row (or None). Cached for 2 minutes."""
    user = st.session_state.get("sb_user")
    if not user:
        return None
    cached = st.session_state.get("plan_cache")
    if cached and not force and cached["user"] == user["id"] and time.time() < cached["until"]:
        return cached["row"]
    row = None
    try:
        res = (get_authenticated_supabase_client().table("subscriptions")
               .select("*").eq("user_id", user["id"]).limit(1).execute())
        row = (res.data or [None])[0]
    except Exception:
        row = None
    st.session_state["plan_cache"] = {"user": user["id"], "row": row, "until": time.time() + PLAN_CACHE_SECONDS}
    return row


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def has_college_access():
    """True only while the signed-in account belongs to an active college workspace."""
    if not st.session_state.get("sb_user"):
        return False
    try:
        from core.college import college_active, my_membership
        membership = my_membership()
        return bool(membership and college_active(membership.get("college")))
    except Exception:
        return False


def has_paid_plan(row=None):
    """True when an individual paid plan or a currently valid college entitlement is active."""
    row = get_subscription() if row is None else row
    if not row or row.get("status") != "active" or row.get("plan") not in PRO_PLANS:
        return False
    end = _parse_time(row.get("current_period_end"))
    if end is not None and end <= _now():
        return False
    if row.get("plan") == "college":
        current_user = st.session_state.get("sb_user") or {}
        # Admin analytics passes other users' rows; only consult the live session
        # membership when this is the signed-in user's own subscription.
        if row.get("user_id") and row.get("user_id") == current_user.get("id"):
            return has_college_access()
    return True


def launch_excluded(row=None):
    """True when the owner asked this user to buy Pro even during the free launch."""
    row = get_subscription() if row is None else row
    return bool(row and row.get("launch_excluded"))


def is_pro():
    """Unlimited lab machines, every 3D lab and certificates for paid users or active college members."""
    row = get_subscription()
    if has_paid_plan(row) or has_college_access():
        return True
    return _free_now(row)


def is_researcher():
    """Every research and bioinformatics tool too (Researcher / PhD plan, or free launch)."""
    row = get_subscription()
    if has_paid_plan(row) and row.get("plan") in RESEARCHER_PLANS:
        return True
    return _free_now(row)


def plan_end():
    row = get_subscription()
    if has_paid_plan(row):
        return _parse_time(row.get("current_period_end"))
    if has_college_access():
        try:
            from core.college import my_membership
            membership = my_membership()
            return _parse_time((membership or {}).get("college", {}).get("valid_until"))
        except Exception:
            return None
    return None


def days_left():
    end = plan_end()
    if end is None:
        return None
    return max(0, (end - _now()).days)


def plan_name():
    """Short name for badges: Student, College, Researcher, Free launch or Free."""
    row = get_subscription()
    if has_paid_plan(row):
        return {"college": "College", "researcher": "Researcher"}.get(row.get("plan"), "Student")
    if has_college_access():
        return "College"
    if _free_now(row):
        return "Free launch"
    return "Free"


def plan_label():
    row = get_subscription()
    if has_paid_plan(row):
        end = _parse_time(row.get("current_period_end"))
        if end and end.year > _now().year + 50:
            until = " (lifetime)"
        else:
            until = f" until {end.astimezone(IST):%d %b %Y}" if end else ""
        gift = " · gift from ORINNCO" if row.get("source") == "admin_gift" else ""
        return PLAN_NAMES.get(row.get("plan"), "Student plan") + until + gift
    if has_college_access():
        return "College plan" + (f" until {plan_end().astimezone(IST):%d %b %Y}" if plan_end() else "")
    if _free_now(row):
        return "Free launch: everything unlocked"
    return "Free"


# ------------------------------------------------------------------
# Monthly free credits for accounts without an active paid plan. Admins are exempt.
# ------------------------------------------------------------------
CREDIT_KINDS = ("test_run", "practical_open")
CREDIT_CACHE = "lab_credit_cache"


def free_lab_credits():
    try:
        return max(0, int(app_setting("free_lab_credits", FREE_LAB_CREDITS)))
    except (TypeError, ValueError):
        return FREE_LAB_CREDITS


def _month_start():
    now = _now().astimezone(IST)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def _credits_used():
    """Machine tests and hands-on practicals this month (from user_activity). None if it cannot be counted."""
    user = st.session_state.get("sb_user")
    if not user:
        return None
    month = _month_start().isoformat()
    cached = st.session_state.get(CREDIT_CACHE)
    if cached and cached["user"] == user["id"] and cached["month"] == month and time.time() < cached["until"]:
        return cached["used"]
    try:
        rows = (service_client().table("user_activity").select("kind").eq("user_id", user["id"])
                .gte("created_at", month).limit(5000).execute().data) or []
        used = sum(1 for r in rows if r.get("kind") in CREDIT_KINDS)
    except Exception:
        return None  # activity table not ready: do not block anyone
    st.session_state[CREDIT_CACHE] = {"user": user["id"], "month": month, "used": used, "until": time.time() + 60}
    return used


def _is_admin_user():
    """Use the same server-verified owner allowlist as the Admin page."""
    try:
        from core.admin_tools import verify_admin
        return verify_admin()
    except Exception:
        return False


def lab_credits_left():
    """None = unlimited for admins, active paid plans and active college members.

    Free-launch access alone does not bypass the monthly credit allowance.
    """
    if _is_admin_user() or has_paid_plan() or has_college_access():
        return None
    used = _credits_used()
    if used is None:
        return None  # Keep access available if activity storage is temporarily unavailable.
    return max(0, free_lab_credits() - used)


def note_credit_used():
    cached = st.session_state.get(CREDIT_CACHE)
    if cached:
        cached["used"] += 1


def render_credit_note(left):
    total = free_lab_credits()
    st.caption(f"🎟️ Free account: {left} of {total} monthly credits left (1 credit = 1 lab test or 1 hands-on practical). "
               f"Credits refresh to {total} on the 1st of each month. Paid plans remain unlimited.")


def render_out_of_credits(what="this test"):
    st.warning(f"🎟️ You have used all {free_lab_credits()} monthly credits, so {what} cannot run. "
               f"Your balance refreshes on the 1st of next month. Paid plans remain unlimited.")
    try:
        st.page_link("pricing.py", label="💎 See plans")
    except Exception:
        st.markdown("[💎 See plans](/pricing)")


# ------------------------------------------------------------------
# Locking premium tools
# ------------------------------------------------------------------
def tool_needs_pro(fn):
    name = getattr(fn, "__name__", "")
    return name.endswith("_3d") and name not in FREE_3D_TOOLS


def tool_locked(fn):
    return tool_needs_pro(fn) and not is_pro()


def lock_label(name, fn):
    return ("🔒 " + name) if tool_locked(fn) else name


def render_locked(title="This lab"):
    st.info(f"🔒 **{title}** is part of the **Student plan**. The 3D microscope and all calculators stay free.")
    context = country_pricing.pricing_context()
    amount = country_pricing.plan_price(PLANS["student_year"]["price"], context)
    label = country_pricing.format_price(amount, context["currency"])
    st.markdown("The Student plan unlocks every 3D lab machine with the tutor, unlimited Laboratory Tools tests and "
                f"completion certificates, for **{label}/year**.")
    try:
        st.page_link("pricing.py", label="💎 See plans and upgrade")
    except Exception:
        st.markdown("[💎 See plans and upgrade](/pricing)")


def require_researcher(title):
    """Stop the page with a short message if this research tool needs the Researcher / PhD plan."""
    if is_researcher():
        return
    context = country_pricing.pricing_context()
    amount = country_pricing.plan_price(PLANS["researcher_year"]["price"], context)
    label = country_pricing.format_price(amount, context["currency"])
    st.info(f"🔒 **{title}** is part of the **Researcher / PhD plan** "
            f"({label}/year): every research and bioinformatics tool, plus all labs.")
    st.caption("Literature Search, Research Library, DNA & RNA Analyzer, Protein Sequence and Amino Acid tools stay free.")
    try:
        st.page_link("pricing.py", label="💎 See plans")
    except Exception:
        st.markdown("[💎 See plans](/pricing)")
    st.stop()


# ------------------------------------------------------------------
# Payments
# ------------------------------------------------------------------
def create_checkout(plan_id):
    """Create a country-priced Razorpay Payment Link; price and currency are recalculated server-side."""
    user = st.session_state.get("sb_user")
    if not user:
        raise RuntimeError("Please sign in first.")
    plan = PLANS[plan_id]
    context = country_pricing.pricing_context()
    currency = context["currency"]
    local_price = country_pricing.plan_price(plan["price"], context)
    amount_minor = country_pricing.minor_units(local_price, currency)
    reference = "orn_" + uuid.uuid4().hex[:24]
    link = _razorpay("POST", "/payment_links", json={
        "amount": amount_minor,
        "currency": currency,
        "accept_partial": False,
        "description": f"ORINNCO {plan['name']} · {context['country']}",
        "reference_id": reference,
        "customer": {"email": user.get("email", "")},
        "notify": {"sms": False, "email": False},
        "reminder_enable": False,
        "notes": {"user_id": user["id"], "plan_id": plan_id, "country": context["country"],
                  "currency": currency, "amount_minor": str(amount_minor)},
        "callback_url": app_url() + "/pricing",
        "callback_method": "get",
    })
    service_client().table("payments").insert({
        "user_id": user["id"], "email": user.get("email"), "plan_id": plan_id,
        "amount_paise": amount_minor, "amount_minor": amount_minor, "currency": currency,
        "country": context["country"], "payment_link_id": link["id"],
        "reference_id": reference, "short_url": link.get("short_url"), "status": "created",
    }).execute()
    return link["short_url"]


def create_college_checkout(data):
    """Create a custom-seat Razorpay link. Server-calculated price: ₹99 per seat/year."""
    if not payment_option_added():
        raise RuntimeError("Online payments are not configured yet.")
    seats = int(data.get("students") or 0)
    if seats < 1 or seats > 100000:
        raise ValueError("Choose between 1 and 100000 student seats.")
    context = country_pricing.pricing_context()
    currency = context["currency"]
    seat_price = country_pricing.plan_price(99, context)
    amount = seats * seat_price
    amount_minor = country_pricing.minor_units(amount, currency)
    institution = (data.get("institution_name") or "").strip()
    buyer = (data.get("buyer_name") or "").strip()
    buyer_email = (data.get("buyer_email") or "").strip().lower()
    dean_email = (data.get("dean_email") or "").strip().lower()
    if len(institution) < 2 or len(buyer) < 2:
        raise ValueError("Enter the institution name and your name.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", buyer_email):
        raise ValueError("Enter a valid billing email.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", dean_email):
        raise ValueError("Enter a valid Dean / college admin email.")
    second_email = (data.get("second_admin_email") or "").strip().lower()
    if second_email and (not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", second_email) or second_email == dean_email):
        raise ValueError("Enter a different valid HOD / lab instructor email.")
    reference = "ornc_" + uuid.uuid4().hex[:20]
    description = f"ORINNCO Custom College Premium · {seats} seats · {institution[:80]}"
    customer = {"name": buyer[:100], "email": buyer_email}
    if data.get("phone"):
        customer["contact"] = str(data.get("phone"))[:20]
    link = _razorpay("POST", "/payment_links", json={
        "amount": amount_minor, "currency": currency, "accept_partial": False,
        "description": description, "reference_id": reference,
        "customer": customer,
        "notify": {"sms": False, "email": False}, "reminder_enable": False,
        "notes": {"reference_id": reference, "product": "college_plan", "plan": "Custom",
                  "seats": str(seats), "country": context["country"], "currency": currency,
                  "amount_minor": str(amount_minor)},
        "callback_url": app_url() + "/pricing", "callback_method": "get",
    })
    order = {
        "reference_id": reference, "payment_link_id": link["id"],
        "institution_name": institution[:150], "buyer_name": buyer[:100], "buyer_email": buyer_email,
        "phone": (data.get("phone") or "").strip()[:30] or None,
        "city": (data.get("city") or "").strip()[:100] or None,
        "tier": "custom", "seat_limit": seats, "dean_email": dean_email,
        "dean_name": (data.get("dean_name") or "").strip()[:120] or None,
        "second_admin_email": second_email or None,
        "second_admin_name": (data.get("second_admin_name") or "").strip()[:120] or None,
        "second_admin_role": data.get("second_admin_role") if data.get("second_admin_role") in ("hod", "lab_instructor") else "hod",
        "amount_paise": amount_minor, "amount_minor": amount_minor, "currency": currency,
        "country": context["country"], "status": "pending",
    }
    service_client().table("college_plan_orders").insert(order).execute()
    return link["short_url"], reference, amount, currency


def confirm_college_payment_link(link_id):
    """Verify a college order directly with Razorpay; never trust the browser redirect alone."""
    db = service_client()
    rows = db.table("college_plan_orders").select("*").eq("payment_link_id", link_id).limit(1).execute().data or []
    if not rows:
        return "unknown"
    order = rows[0]
    if order.get("status") in ("paid", "activated"):
        return "already"
    link = _razorpay("GET", f"/payment_links/{link_id}")
    if link.get("status") != "paid":
        return link.get("status", "unknown")
    expected_amount = int(order.get("amount_minor") or order["amount_paise"])
    expected_currency = order.get("currency") or "INR"
    if link.get("currency", "INR") != expected_currency:
        return "currency_mismatch"
    if int(link.get("amount_paid", 0)) < expected_amount:
        return "partially_paid"
    changed = (db.table("college_plan_orders").update({
        "status": "paid", "paid_at": _now().isoformat()
    }).eq("id", order["id"]).eq("status", "pending").execute().data or [])
    return "paid" if changed else "already"


def activate_college_order(order_id, by="ORINNCO Admin"):
    """Atomically provision a verified college order; safe to retry after a timeout."""
    db = service_client()
    result = db.rpc("orinnco_activate_college_order", {"p_order_id": str(order_id)}).execute().data
    if isinstance(result, list):
        result = result[0] if result else None
    if isinstance(result, dict):
        result = result.get("orinnco_activate_college_order") or result.get("result")
    if not result:
        raise RuntimeError("College activation did not return a college ID.")
    return str(result)


def signature_ok(params):
    """Check the signature Razorpay adds to the redirect (HMAC-SHA256 with the key secret)."""
    try:
        payload = "|".join([params["razorpay_payment_link_id"], params.get("razorpay_payment_link_reference_id", ""),
                            params["razorpay_payment_link_status"], params["razorpay_payment_id"]])
        expected = hmac.new(_secret("RAZORPAY_KEY_SECRET").encode(), payload.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, params.get("razorpay_signature", ""))
    except KeyError:
        return False


def _send_branded_invoice_email(db, payment):
    """Send a verified invoice from ORINNCO's Zoho mailbox."""
    if payment.get("invoice_email_sent_at"):
        return True
    recipient = (payment.get("email") or "").strip()
    host = _secret("SMTP_HOST", "smtp.zoho.in")
    port = int(_secret("SMTP_PORT", "465") or 465)
    username = _secret("SMTP_USERNAME", "orinnco@zohomail.in")
    password = _secret("SMTP_PASSWORD")
    sender = _secret("SMTP_FROM_EMAIL", "orinnco@zohomail.in")
    sender_name = _secret("SMTP_FROM_NAME", "ORINNCO Research")
    if not (recipient and password and username and sender):
        return False
    try:
        import smtplib, ssl
        from email.message import EmailMessage
        from core.invoices import payment_invoice_pdf
        pdf = payment_invoice_pdf(payment, "", app_url())
        plan = plan_info(payment.get("plan_id")) or {"name": payment.get("plan_id", "ORINNCO plan")}
        currency = (payment.get("currency") or "INR").upper()
        exponent = country_pricing.currency_exponent(currency)
        minor = payment.get("amount_minor") or payment.get("amount_paise") or 0
        amount = f"{currency} {int(minor) / (10 ** exponent):,.{exponent}f}"
        plan_name = plan.get("name", payment.get("plan_id"))
        msg = EmailMessage()
        msg["Subject"] = "Your ORINNCO payment invoice"
        msg["From"] = f"{sender_name} <{sender}>"
        msg["To"] = recipient
        msg.set_content("Thank you for choosing ORINNCO Research. Your payment of " + amount + " for " + plan_name + " is verified. Your premium PDF invoice is attached.\n\nQuestions or refunds: orinnco@zohomail.in")
        msg.add_alternative("<html><body style='background:#080d1f;color:#f5f8ff;font-family:Arial;padding:32px'><div style='max-width:600px;margin:auto;background:#111a36;border:1px solid #2d89ff;border-radius:18px;padding:30px'><h1 style='color:#6fdcff'>ORINNCO RESEARCH</h1><h2>Payment verified.</h2><h1 style='color:#6fdcff'>" + amount + "</h1><p>" + plan_name + "</p><p>Your premium PDF invoice is attached.</p><p>Questions or refunds: orinnco@zohomail.in</p><p>Research Beyond Boundaries</p></div></body></html>", subtype="html")
        msg.add_attachment(pdf, maintype="application", subtype="pdf", filename="ORINNCO_Payment_Invoice.pdf")
        if port == 465:
            with smtplib.SMTP_SSL(host, port, context=ssl.create_default_context(), timeout=20) as smtp:
                smtp.login(username, password)
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=20) as smtp:
                smtp.ehlo()
                smtp.starttls(context=ssl.create_default_context())
                smtp.login(username, password)
                smtp.send_message(msg)
        db.table("payments").update({"invoice_email_sent_at": _now().isoformat()}).eq("id", payment["id"]).is_("invoice_email_sent_at", "null").execute()
        return True
    except Exception:
        import logging
        logging.exception("ORINNCO branded payment invoice email failed")
        return False


def email_my_paid_invoice(payment_id):
    """Send or retry the signed-in user's branded invoice for a verified payment."""
    user = st.session_state.get("sb_user") or {}
    if not user.get("id"):
        return False
    db = service_client()
    rows = (db.table("payments").select("*").eq("id", str(payment_id))
            .eq("user_id", user["id"]).eq("status", "paid").limit(1).execute().data or [])
    if not rows:
        return False
    return _send_branded_invoice_email(db, rows[0])


def confirm_payment_link(link_id):
    """Ask Razorpay if a link is paid. If yes (and not counted before), extend the plan.
    Returns "paid", "already", or Razorpay's status such as "created"/"expired"."""
    link = _razorpay("GET", f"/payment_links/{link_id}")
    if link.get("status") != "paid":
        return link.get("status", "unknown")
    db = service_client()
    rows = db.table("payments").select("*").eq("payment_link_id", link_id).limit(1).execute().data
    if not rows:
        return "unknown"
    pay = rows[0]
    expected_amount = int(pay.get("amount_minor") or pay["amount_paise"])
    expected_currency = pay.get("currency") or "INR"
    if link.get("currency", "INR") != expected_currency:
        return "currency_mismatch"
    if int(link.get("amount_paid", 0)) < expected_amount:
        return "partially_paid"
    payment_id = ((link.get("payments") or [{}])[-1] or {}).get("payment_id")
    # The SQL function locks the payment row and updates the subscription + payment
    # status in one transaction. A retry cannot double-extend a plan or strand a paid row.
    info = plan_info(pay["plan_id"]) or {"days": 365, "plan": "pro"}
    activation = db.rpc("orinnco_activate_payment", {
        "p_payment_link_id": link_id,
        "p_days": int(info["days"]),
        "p_bought_plan": info.get("plan", "pro"),
        "p_razorpay_payment_id": payment_id,
    }).execute().data
    if isinstance(activation, list):
        activation = activation[0] if activation else None
    if isinstance(activation, dict):
        activation = activation.get("orinnco_activate_payment") or activation.get("result")
    if activation in ("paid", "already"):
        st.session_state.pop("plan_cache", None)
        fresh = db.table("payments").select("*").eq("payment_link_id", link_id).limit(1).execute().data or [pay]
        if fresh and not fresh[0].get("invoice_email_sent_at"):
            _send_branded_invoice_email(db, fresh[0])
        return activation
    return str(activation or "activation_failed")


def _extend_plan(db, user_id, days, bought="pro"):
    """Add the bought days to the user's plan. The higher plan wins: Researcher > Student; a college
    plan is replaced by the plan the student bought themselves."""
    rows = db.table("subscriptions").select("plan,status,current_period_end").eq("user_id", user_id).limit(1).execute().data
    start = _now()
    current = rows[0] if rows and rows[0].get("status") == "active" else None
    if current:
        end = _parse_time(current.get("current_period_end"))
        if end and end > start:
            start = end  # renewing early adds days on top of the current plan
    new_end = start + dt.timedelta(days=days)
    plan = "researcher" if bought == "researcher" or (current and current.get("plan") == "researcher") else "pro"
    db.table("subscriptions").upsert({"user_id": user_id, "plan": plan, "status": "active",
                                      "current_period_end": new_end.isoformat(), "source": "payment",
                                      "updated_at": _now().isoformat()}).execute()


def check_my_pending_payments():
    """Re-check every unpaid link of the signed-in user. Returns how many became paid."""
    user = st.session_state.get("sb_user")
    if not user:
        return 0
    rows = (service_client().table("payments").select("payment_link_id")
            .eq("user_id", user["id"]).eq("status", "created").order("created_at", desc=True).limit(5).execute().data)
    return sum(1 for r in rows if confirm_payment_link(r["payment_link_id"]) == "paid")


def my_payments():
    try:
        return (get_authenticated_supabase_client().table("payments")
                .select("id,plan_id,email,reference_id,razorpay_payment_id,amount_paise,amount_minor,currency,country,status,created_at,paid_at,invoice_email_sent_at")
                .order("created_at", desc=True).limit(20).execute().data) or []
    except Exception:
        return []


def my_notices():
    """Unread messages from the owner for the signed-in user."""
    if not st.session_state.get("sb_user"):
        return []
    cached = st.session_state.get("notice_cache")
    if cached and time.time() < cached["until"]:
        return cached["rows"]
    try:
        rows = (get_authenticated_supabase_client().table("user_notices").select("id,kind,message,created_at")
                .is_("dismissed_at", "null").order("created_at", desc=True).limit(5).execute().data) or []
    except Exception:
        rows = []
    st.session_state["notice_cache"] = {"rows": rows, "until": time.time() + PLAN_CACHE_SECONDS}
    return rows


def dismiss_notice(notice_id):
    try:
        (get_authenticated_supabase_client().table("user_notices")
         .update({"dismissed_at": _now().isoformat()}).eq("id", notice_id).execute())
    except Exception:
        pass
    st.session_state.pop("notice_cache", None)


def save_college_enquiry(data):
    from core.auth import get_supabase_client
    from postgrest.types import ReturnMethod
    # "minimal": the form can add a row but cannot read any back.
    get_supabase_client().table("institution_enquiries").insert(data, returning=ReturnMethod.minimal).execute()
