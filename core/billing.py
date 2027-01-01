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
import logging
import os
import time
import uuid

import requests
import streamlit as st

from core.auth import get_authenticated_supabase_client
from core import country_pricing

RAZORPAY_API = "https://api.razorpay.com/v1"

# ------------------------------------------------------------------
# OWNER: source of truth for individual plans and institutional seat pricing (INR, taxes included).
# ------------------------------------------------------------------
# Individual plans (one person, one year). "plan" is what goes into subscriptions.plan.
PLANS = {
    "student_year": {"name": "Student · 1 year", "price": 1001, "international_price": 1001, "days": 365, "plan": "pro", "kind": "student",
                     "note": "All 182 lab machines, guided 3D practicals, Education Hub, Student Learning Hub, Body Lens, Exam Prep and certificates; advanced research tools and AI Research Assistant are exclusive to Researcher / College Student"},
    "researcher_year": {"name": "Researcher / College Student · 1 year", "price": 1111, "international_price": 1111, "days": 365, "plan": "researcher",
                        "kind": "researcher",
                        "note": "Everything in ORINNCO: all Student features, every research and bioinformatics tool, and AI Research Assistant"},
}
# OWNER: added to every price outside India. Razorpay takes about 3.54% of a foreign card payment (3% + GST) and the
# currency exchange takes a little more.
FOREIGN_FEES = 1.08
# Older plan ids, never sold now; kept only so an old payment link can still be checked.
LEGACY_PLANS = {
    "pro_month": {"name": "Pro · 1 month", "price": 149, "days": 30, "plan": "pro"},
    "pro_6month": {"name": "Pro · 6 months", "price": 599, "days": 182, "plan": "pro"},
    "pro_year": {"name": "Pro · 1 year", "price": 999, "days": 365, "plan": "pro"},
}
# Free accounts (once paid plans are on): this many machine tests / hands-on practicals each month.
# The owner can change it with the app setting "free_lab_credits".
FREE_LAB_CREDITS = 15

# Colleges join through an institutional agreement (core/institution.py). One seat costs the same as the
# Researcher plan, because college students also get the research tools. Institutional workspaces retain their separate college entitlement.
COLLEGE_SEAT_PLAN = "researcher_year"

# OWNER: launch switch. False means premium features require an active plan.
# Keep False for paid launch; set FREE_LAUNCH=true in Streamlit secrets only for a deliberate promotion.
FREE_LAUNCH = False

# 3D machines that stay free for everyone (by function name). Every other *_3d tool needs Pro.
FREE_3D_TOOLS = {"microscope_3d"}
PRO_PLANS = {"pro", "college", "researcher"}   # unlimited labs, 3D labs, certificates
RESEARCHER_PLANS = {"researcher", "college"}               # plus every research and bioinformatics tool and AI
PLAN_NAMES = {"pro": "Student plan", "college": "College plan", "researcher": "Researcher / College Student plan"}
PLAN_CACHE_SECONDS = 300


def _secret(name, default=""):
    value = os.environ.get(name, "").strip()
    if value:
        return value
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default


def support_email():
    return _secret("SUPPORT_EMAIL", "hello@orinnco.com")


def app_url():
    return _secret("APP_URL", "https://orinnco-research.streamlit.app").rstrip("/")


def site_url():
    """ORINNCO's own domain. Links people keep (certificate QR codes, the college
    portal link) use it, and orinnco.com forwards them to wherever the app runs."""
    return _secret("SITE_URL", "https://orinnco.com").rstrip("/")


def verify_link(cert_id):
    return f"{site_url()}/verify/?id={cert_id}"


def site_link(name):
    """orinnco.com short link: app, login, signup, plans, college, legal."""
    return f"{site_url()}/{name}/"


def _truthy(value):
    value = str(value or "").strip().lower()
    if value in ("true", "1", "yes", "on"):
        return True
    if value in ("false", "0", "no", "off"):
        return False
    return None


SETTINGS_CACHE_SECONDS = 300


def app_setting(key, default=None):
    """A value from the app_settings table (set from the Admin panel). Cached for 5 minutes."""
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
    """Whether the source-code launch switch explicitly enables a free promotion.
    A False source switch cannot be overridden by stale Secrets or Admin settings."""
    if not FREE_LAUNCH:
        return False
    for value in (_secret("FREE_LAUNCH"), app_setting("free_launch")):
        flag = _truthy(value)
        if flag is not None:
            return flag
    return True


def certificates_ready():
    """Certificates are saved with the server-side Supabase service key."""
    return bool(_secret("SUPABASE_SERVICE_ROLE_KEY"))


def _free_now(row):
    """Premium launch access only during an explicitly enabled promotion."""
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


def local_plan_price(plan_id, context=None):
    """The price of a plan in the visitor's currency (the same number checkout charges)."""
    plan = PLANS[plan_id]
    context = context or country_pricing.pricing_context()
    # India pays the list price. Every other country pays the same list price plus FOREIGN_FEES, in its own
    # currency, so that ORINNCO still receives the list price after the card fee and the currency exchange.
    # Country, not currency, determines the price tier. A foreign visitor may temporarily use INR when Razorpay or FX cannot serve their local currency.
    base_price = plan["price"] if context.get("country") == "IN" else plan.get("international_price", plan["price"]) * FOREIGN_FEES
    return country_pricing.plan_price(base_price, context, plan.get("kind"))


def college_seat_price(context=None):
    """Price of one college seat for one year, in the visitor's currency."""
    return local_plan_price(COLLEGE_SEAT_PLAN, context)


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
    """The signed-in user's subscription row (or None). Cached for 5 minutes."""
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


def has_research_access():
    """Basic research tools stay available on Free; an active Student plan excludes them."""
    row = get_subscription()
    if has_paid_plan(row):
        return row.get("plan") in RESEARCHER_PLANS or has_college_access()
    return True


def require_research_access(title):
    """Allow basic research tools to Free and Researcher users, but not paid Student users."""
    if has_research_access():
        return
    context = country_pricing.pricing_context()
    amount = local_plan_price("researcher_year", context)
    label = country_pricing.format_price(amount, context["currency"])
    st.info(f"🔒 **{title}** is not included in the Student plan. Upgrade to Researcher / College Student ({label}/year) for research and bioinformatics access.")
    try:
        st.page_link("pricing.py", label="💎 Compare plans")
    except Exception:
        st.markdown("[💎 Compare plans](/pricing)")
    st.stop()


def is_researcher():
    """Full research suite and AI: active Researcher/College plans, or eligible free-launch accounts.

    An active paid Student plan must remain excluded even while free launch is enabled.
    """
    row = get_subscription()
    if has_paid_plan(row):
        return row.get("plan") in RESEARCHER_PLANS or has_college_access()
    if has_college_access():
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
    """Short name for badges: Student, College, Researcher / College Student, Free launch or Free."""
    row = get_subscription()
    if has_paid_plan(row):
        return {"college": "College", "researcher": "Researcher / College Student"}.get(row.get("plan"), "Student")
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
    """Use the same server-verified owner allowlist as the Admin page. The answer is kept for 2 minutes for this login;
    the Admin panel and every change to a college still ask each time."""
    try:
        from core.admin_tools import looks_like_admin, verify_admin
        if not looks_like_admin():
            return False
        token, cached = st.session_state.get("sb_access_token"), st.session_state.get("_admin_check")
        if cached and cached["token"] == token and time.time() < cached["until"]:
            return cached["ok"]
        ok = verify_admin()
        st.session_state["_admin_check"] = {"token": st.session_state.get("sb_access_token"), "ok": ok, "until": time.time() + 120}
        return ok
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
    amount = local_plan_price("student_year", context)
    label = country_pricing.format_price(amount, context["currency"])
    st.markdown("The Student plan unlocks every 3D lab machine with the tutor, unlimited Laboratory Tools tests and "
                f"completion certificates, for **{label}/year**.")
    try:
        st.page_link("pricing.py", label="💎 See plans and upgrade")
    except Exception:
        st.markdown("[💎 See plans and upgrade](/pricing)")


def require_researcher(title):
    """Stop the page with a short message if this research tool needs the Researcher / College Student plan."""
    if is_researcher():
        return
    context = country_pricing.pricing_context()
    amount = local_plan_price("researcher_year", context)
    label = country_pricing.format_price(amount, context["currency"])
    st.info(f"🔒 **{title}** is part of the **Researcher / College Student plan** "
            f"({label}/year): every research and bioinformatics tool, plus all labs.")
    st.caption("Research access includes Literature Search, Research Library, Scientific Fields, DNA & RNA, protein tools, BLAST, biological databases, project workspace and AI Research Assistant.")
    try:
        st.page_link("pricing.py", label="💎 See plans")
    except Exception:
        st.markdown("[💎 See plans](/pricing)")
    st.stop()


# ------------------------------------------------------------------
# Payments
# ------------------------------------------------------------------
log = logging.getLogger("orinnco.billing")
EMAIL_RE = r"[^@\s]+@[^@\s]+\.[^@\s]+"
INDIA_CONTEXT = {"country": "IN", "currency": "INR", "rate": 1.0}


def _new_payment_link(payload, price_for, context):
    """Create a Razorpay Payment Link in the visitor's currency.

    price_for(context) gives the amount in major units. If Razorpay refuses a foreign currency
    (for example, international payments are not activated on the account), the link is made in INR
    instead and foreign prices are paused for a few hours, so the page and the charge stay the same.
    Returns (link, context, amount, amount_minor)."""
    tried_inr, fell_back = context["currency"] == "INR", False
    while True:
        amount = price_for(context)
        amount_minor = country_pricing.minor_units(amount, context["currency"])
        body = dict(payload, amount=amount_minor, currency=context["currency"])
        body["notes"] = dict(payload.get("notes") or {}, country=context["country"],
                             currency=context["currency"], amount_minor=str(amount_minor))
        try:
            link = _razorpay("POST", "/payment_links", json=body)
        except requests.HTTPError as exc:
            status = getattr(exc.response, "status_code", 0) or 0
            if tried_inr or status not in (400, 422):
                raise
            log.warning("Razorpay refused a %s payment link (%s): %s", context["currency"], status,
                        (getattr(exc.response, "text", "") or "")[:300])
            # Retry in INR but retain the visitor country, so the international price tier remains active.
            context = {"country": context.get("country", "IN"), "currency": "INR", "rate": 1.0}
            context, tried_inr, fell_back = context, True, True
            continue
        if fell_back:  # INR worked where the foreign currency did not: show INR prices for a while
            country_pricing.pause_foreign_currency()
            st.session_state["checkout_currency_note"] = (
                "Payment in your local currency is not available right now, so this payment page is in INR.")
        return link, context, amount, amount_minor


def create_checkout(plan_id):
    """Create a country-priced Razorpay Payment Link; price and currency are recalculated server-side."""
    user = st.session_state.get("sb_user")
    if not user:
        raise RuntimeError("Please sign in first.")
    plan = PLANS[plan_id]
    st.session_state.pop("checkout_currency_note", None)
    context = country_pricing.pricing_context()
    reference = "orn_" + uuid.uuid4().hex[:24]
    payload = {
        "accept_partial": False,
        "description": f"ORINNCO {plan['name']}",
        "reference_id": reference,
        "customer": {"email": user.get("email", "")},
        "notify": {"sms": False, "email": False},
        "reminder_enable": False,
        "expire_by": int(_now().timestamp()) + 2 * 86400,  # an old link must not sell at an old price later
        "notes": {"user_id": user["id"], "plan_id": plan_id},
        "callback_url": app_url() + "/pricing",
        "callback_method": "get",
    }
    link, context, _amount, amount_minor = _new_payment_link(
        payload, lambda ctx: local_plan_price(plan_id, ctx), context)
    service_client().table("payments").insert({
        "user_id": user["id"], "email": user.get("email"), "plan_id": plan_id,
        "amount_paise": amount_minor, "amount_minor": amount_minor, "currency": context["currency"],
        "country": context["country"], "payment_link_id": link["id"],
        "reference_id": reference, "short_url": link.get("short_url"), "status": "created",
    }).execute()
    return link["short_url"]


def _money_text(row):
    currency = (row.get("currency") or "INR").upper()
    exponent = country_pricing.currency_exponent(currency)
    minor = row.get("amount_minor") or row.get("amount_paise") or 0
    return f"{currency} {int(minor) / (10 ** exponent):,.{exponent}f}"


def _activate_paid_order(order):
    """Switch on a verified college order. Returns "activated", or "paid" if it needs the owner."""
    try:
        activate_college_order(order["id"])
        if order.get("contract_id"):
            from core.institution import payment_received
            payment_received(order)
        return "activated", ""
    except Exception as exc:
        log.exception("College order %s is paid but could not be activated", order.get("reference_id"))
        return "paid", f"{type(exc).__name__}: {str(exc)[:300]}"


def confirm_college_payment_link(link_id, activate=True, _again=False):
    """Verify a college order directly with Razorpay (never trust the browser redirect alone), then
    switch the college on straight away. Returns "activated", "paid" (verified, activation needs the
    owner), "unknown", "currency_mismatch", "partially_paid", "cancelled", or Razorpay's link status."""
    db = service_client()
    rows = db.table("college_plan_orders").select("*").eq("payment_link_id", link_id).limit(1).execute().data or []
    if not rows:
        return "unknown"
    order = rows[0]
    if order.get("status") == "activated":
        return "activated"
    if order.get("status") == "cancelled":
        return "cancelled"
    if order.get("status") == "paid":  # verified before; activation did not finish then
        return _activate_paid_order(order)[0] if activate else "paid"
    link = _razorpay("GET", f"/payment_links/{link_id}")
    if link.get("status") != "paid":
        if link.get("status") in ("cancelled", "expired"):
            (db.table("college_plan_orders").update({"status": "cancelled"})
             .eq("id", order["id"]).eq("status", "pending").execute())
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
    if not changed:  # another tab or the admin verified it at the same moment
        return "paid" if _again else confirm_college_payment_link(link_id, activate, _again=True)
    _send_college_receipt_email(dict(order, paid_at=changed[0].get("paid_at") or _now().isoformat()), _paid_payment_id(link))
    if not activate:
        return "paid"
    result, problem = _activate_paid_order(order)
    _notify_owner(
        f"College payment {'activated' if result == 'activated' else 'NEEDS ACTIVATION'}: "
        f"{order.get('institution_name')} ({order.get('seat_limit')} seats)",
        f"Institution: {order.get('institution_name')}\nSeats: {order.get('seat_limit')}\n"
        f"Amount: {_money_text(order)}\nOrder: {order.get('reference_id')}\n"
        f"Billing contact: {order.get('buyer_name')} <{order.get('buyer_email')}> {order.get('phone') or ''}\n"
        f"Dean / admin: {order.get('dean_name') or '-'} <{order.get('dean_email')}>\n"
        f"Second admin: {order.get('second_admin_name') or '-'} <{order.get('second_admin_email') or '-'}>\n\n"
        + ("The college workspace is active. The admins can sign in with these emails and open Institutions at the top of ORINNCO."
           if result == "activated" else
           "The payment is verified, but the college could not be switched on automatically:\n" + problem +
           "\n\nOpen Admin > Payments > College plan orders and press Activate after fixing it."))
    return result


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
    try:
        from core.college import clear_caches
        clear_caches()
    except Exception:
        pass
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


def _smtp_ready():
    return bool(_secret("SMTP_PASSWORD"))


def mail_ready():
    """True when the app can send email: Zoho Mail API (free plan) or SMTP (paid Zoho plans)."""
    from core import zoho_mail
    return zoho_mail.configured() or _smtp_ready()


def mail_route():
    from core import zoho_mail
    return "Zoho Mail API" if zoho_mail.configured() else "SMTP" if _smtp_ready() else ""


def _smtp_send(msg):
    """Send one message from ORINNCO's Zoho mailbox (SMTP secrets). Raises on failure."""
    import smtplib
    import ssl
    host = _secret("SMTP_HOST", "smtp.zoho.in")
    port = int(_secret("SMTP_PORT", "465") or 465)
    username = _secret("SMTP_USERNAME", "hello@orinnco.com")
    password = _secret("SMTP_PASSWORD")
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


def _sender():
    sender = _secret("SMTP_FROM_EMAIL", "hello@orinnco.com")
    return f"{_secret('SMTP_FROM_NAME', 'ORINNCO Research')} <{sender}>"


def _deliver(to, subject, text, html=None, attachment=None):
    """Send one email through the Zoho Mail API, or SMTP if only that is set up. Raises on failure.
    attachment: (file name, bytes) of a PDF, or a list of them."""
    from core import zoho_mail
    files = attachment if isinstance(attachment, list) else [attachment] if attachment else []
    if zoho_mail.configured():
        return zoho_mail.send(to, subject, html=html, text=None if html else text,
                              attachments=files)
    if not _smtp_ready():
        raise RuntimeError("Email is not set up (connect the Zoho Mail API in the Admin page).")
    from email.message import EmailMessage
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = _sender()
    msg["To"] = to
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    for name, data in files:
        msg.add_attachment(data, maintype="application", subtype="pdf", filename=name)
    _smtp_send(msg)
    return True


def _notify_owner(subject, body):
    """Tell the owner about something that needs them (sent to SUPPORT_EMAIL). Never raises."""
    if not mail_ready():
        log.warning("Owner notice not emailed (email not set up): %s", subject)
        return False
    try:
        _deliver(support_email(), "[ORINNCO] " + subject[:180], body)
        return True
    except Exception:
        log.exception("ORINNCO owner notice email failed")
        return False


def send_test_email():
    """Owner: send a test message to SUPPORT_EMAIL. Returns (ok, message)."""
    if not mail_ready():
        return False, "Email is not set up yet."
    try:
        _deliver(support_email(), "[ORINNCO] Test email",
                 "This is a test from the ORINNCO app. Invoices and college payment notices will arrive like this.")
        return True, f"Test email sent to {support_email()} through {mail_route()}."
    except Exception as exc:
        log.exception("ORINNCO test email failed")
        return False, f"{type(exc).__name__}: {str(exc)[:300]}"


def _customer_details(db, payment):
    """(name, institution) of the buyer for the receipt, from their sign-up details; blanks if unknown."""
    name, inst = "", ""
    uid = payment.get("user_id")
    if not uid:
        return name, inst
    try:
        res = db.auth.admin.get_user_by_id(uid)
        user = getattr(res, "user", None) or res
        meta = getattr(user, "user_metadata", None) or {}
        name, inst = meta.get("full_name") or "", meta.get("institution") or ""
    except Exception:
        pass
    if not name:
        try:
            rows = db.table("profiles").select("full_name").eq("id", uid).limit(1).execute().data or []
            name = (rows[0].get("full_name") or "") if rows else ""
        except Exception:
            pass
    return name, inst


def term_text(months):
    """18 -> '1 year 6 months'."""
    years, rest = divmod(int(months), 12)
    return " ".join(f"{n} {word}{'s' if n > 1 else ''}" for n, word in ((years, "year"), (rest, "month")) if n)


def paid_term(days):
    """The period a college payment buys, from its days: 365 -> '1 year', 183 -> '6 months'."""
    months = int(days or 365) * 12 // 365
    return term_text(months) if months else f"{int(days)} days"


def _send_college_receipt_email(order, payment_id=""):
    """Email the PDF receipt to the college's billing contact once its payment is verified."""
    recipient = (order.get("buyer_email") or "").strip()
    if not (recipient and mail_ready()):
        return False
    try:
        from core.invoices import college_receipt_pdf, receipt_number, paid_on_text, receipt_email_html
        row = dict(order, status="paid", paid_at=order.get("paid_at") or _now().isoformat())
        pdf = college_receipt_pdf(row, payment_id)
        number = receipt_number(row)
        amount = _money_text(row)
        mail = support_email()
        term = paid_term(order.get("term_days"))
        if order.get("extra_seats"):
            term = "additional seats"
        subject = f"Your ORINNCO College Premium receipt ({number})"
        text = ("Payment received. Thank you!\n\nCollege: " + str(order.get("institution_name")) + "\nPlan: College Premium - " + term + " ("
                + str(order.get("seat_limit")) + " student seats)\nAmount: " + amount + "\nReceipt no.: " + number
                + "\nPaid on: " + paid_on_text(row) + "\n\nYour payment receipt is attached as a PDF.\n"
                "Questions or refunds: " + mail + "\n\nORINNCO Research - https://orinnco.com")
        html = receipt_email_html(amount, [("College", str(order.get("institution_name") or "-")),
                                           ("Plan", f"College Premium - {term} ({order.get('seat_limit')} seats)"),
                                           ("Receipt no.", number), ("Paid on", paid_on_text(row)), ("Payment ID", payment_id or "-")],
                                  "Your college order is verified. Here are your payment details.", mail)
        _deliver(recipient, subject, text, html, (f"ORINNCO_Receipt_{number}.pdf", pdf))
        return True
    except Exception:
        log.exception("ORINNCO college receipt email failed for %s", order.get("reference_id"))
        return False


def _send_branded_invoice_email(db, payment, force=False):
    """Send a verified invoice from ORINNCO's Zoho mailbox. force=True sends it again (user asked)."""
    if payment.get("invoice_email_sent_at") and not force:
        return True
    recipient = (payment.get("email") or "").strip()
    if not (recipient and mail_ready()):
        return False
    try:
        from core.invoices import payment_invoice_pdf, receipt_number, paid_on_text, receipt_email_html
        name, inst = _customer_details(db, payment)
        pdf = payment_invoice_pdf(payment, name, app_url(), institution=inst)
        plan = plan_info(payment.get("plan_id")) or {"name": payment.get("plan_id", "ORINNCO plan")}
        amount = _money_text(payment)
        plan_name = plan.get("name", payment.get("plan_id"))
        mail = support_email()
        number = receipt_number(payment)
        subject = f"Your ORINNCO payment receipt ({number})"
        text = ("Payment received. Thank you!\n\nAmount: " + amount + "\nPlan: " + plan_name + "\nReceipt no.: " + number
                + "\nPaid on: " + paid_on_text(payment) + "\n\nYour payment receipt is attached as a PDF.\n"
                "Questions or refunds: " + mail + "\n\nORINNCO Research - https://orinnco.com")
        html = receipt_email_html(amount, [("Plan", plan_name), ("Receipt no.", number), ("Paid on", paid_on_text(payment)),
                                           ("Payment ID", payment.get("razorpay_payment_id") or "-")],
                                  "Your ORINNCO plan is active. Here are your payment details.", mail)
        attachment = (f"ORINNCO_Receipt_{number}.pdf", pdf)
        if force:
            _deliver(recipient, subject, text, html, attachment)
            db.table("payments").update({"invoice_email_sent_at": _now().isoformat()}).eq("id", payment["id"]).execute()
            return True
        # Claim the row first so two tabs confirming at once cannot send the invoice twice.
        claimed = (db.table("payments").update({"invoice_email_sent_at": _now().isoformat()})
                   .eq("id", payment["id"]).is_("invoice_email_sent_at", "null").execute().data or [])
        if not claimed:
            return True
        try:
            _deliver(recipient, subject, text, html, attachment)
        except Exception:
            db.table("payments").update({"invoice_email_sent_at": None}).eq("id", payment["id"]).execute()
            raise
        return True
    except Exception:
        log.exception("ORINNCO branded payment invoice email failed")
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
    last = st.session_state.get("invoice_resent_at", 0)
    if time.time() - last < 60:  # one resend a minute is enough
        return True
    sent = _send_branded_invoice_email(db, rows[0], force=True)
    if sent:
        st.session_state["invoice_resent_at"] = time.time()
    return sent


def _paid_payment_id(link):
    """The captured payment on a paid link (a link can also list failed attempts)."""
    payments = [p or {} for p in (link.get("payments") or [])]
    for p in reversed(payments):
        if p.get("status") in ("captured", "paid"):
            return p.get("payment_id")
    return (payments[-1] if payments else {}).get("payment_id")


def confirm_payment_link(link_id):
    """Ask Razorpay if a link is paid. If yes (and not counted before), extend the plan.
    Returns "paid", "already", "unknown" (not an individual payment), or Razorpay's status such as "created"."""
    db = service_client()
    rows = db.table("payments").select("*").eq("payment_link_id", link_id).limit(1).execute().data
    if not rows:
        return "unknown"
    pay = rows[0]
    if pay.get("status") == "paid":
        if not pay.get("invoice_email_sent_at"):
            _send_branded_invoice_email(db, pay)
        return "already"
    link = _razorpay("GET", f"/payment_links/{link_id}")
    if link.get("status") != "paid":
        return link.get("status", "unknown")
    expected_amount = int(pay.get("amount_minor") or pay["amount_paise"])
    expected_currency = pay.get("currency") or "INR"
    if link.get("currency", "INR") != expected_currency:
        return "currency_mismatch"
    if int(link.get("amount_paid", 0)) < expected_amount:
        return "partially_paid"
    # The SQL function locks the payment row and updates the subscription + payment
    # status in one transaction. A retry cannot double-extend a plan or strand a paid row.
    info = plan_info(pay["plan_id"]) or {"days": 365, "plan": "pro"}
    activation = db.rpc("orinnco_activate_payment", {
        "p_payment_link_id": link_id,
        "p_days": int(info["days"]),
        "p_bought_plan": info.get("plan", "pro"),
        "p_razorpay_payment_id": _paid_payment_id(link),
    }).execute().data
    if isinstance(activation, list):
        activation = activation[0] if activation else None
    if isinstance(activation, dict):
        activation = activation.get("orinnco_activate_payment") or activation.get("result")
    if activation in ("paid", "already"):
        st.session_state.pop("plan_cache", None)
        st.session_state.pop("checkout_url", None)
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


def check_my_pending_payments(days=None, limit=5):
    """Re-check the signed-in user's unpaid links with Razorpay. Returns how many became paid."""
    user = st.session_state.get("sb_user")
    if not user:
        return 0
    query = (service_client().table("payments").select("payment_link_id")
             .eq("user_id", user["id"]).eq("status", "created"))
    if days:
        query = query.gte("created_at", (_now() - dt.timedelta(days=days)).isoformat())
    rows = query.order("created_at", desc=True).limit(limit).execute().data or []
    found = 0
    for r in rows:
        try:
            found += confirm_payment_link(r["payment_link_id"]) == "paid"
        except Exception:
            log.exception("Could not re-check payment link %s", r.get("payment_link_id"))
    if found:
        st.session_state.pop("plan_cache", None)
    return found


def auto_check_pending_payments():
    """Once per sign-in: if this user has an unpaid link from the last 14 days, ask Razorpay again.
    This switches the plan on even when the student paid but never came back from Razorpay's page."""
    user = st.session_state.get("sb_user")
    if not user or not payment_option_added():
        return 0
    key = "pending_payments_checked"
    if st.session_state.get(key) == user["id"]:
        return 0
    st.session_state[key] = user["id"]
    try:
        found = check_my_pending_payments(days=14, limit=3)
    except Exception:
        log.exception("Automatic pending payment check failed")
        return 0
    if found:
        st.session_state["payment_auto_activated"] = found
    return found


def recheck_all_pending(days=30):
    """Owner: ask Razorpay about every unpaid individual link and college order from the last days.
    Paid ones are switched on. Returns counts."""
    db = service_client()
    since = (_now() - dt.timedelta(days=days)).isoformat()
    result = {"checked": 0, "plans_activated": 0, "colleges_activated": 0, "colleges_need_admin": 0, "errors": 0}
    pays = (db.table("payments").select("payment_link_id").eq("status", "created").gte("created_at", since)
            .order("created_at", desc=True).limit(100).execute().data or [])
    for r in pays:
        result["checked"] += 1
        try:
            result["plans_activated"] += confirm_payment_link(r["payment_link_id"]) == "paid"
        except Exception:
            result["errors"] += 1
            log.exception("Re-check failed for %s", r.get("payment_link_id"))
    orders = (db.table("college_plan_orders").select("payment_link_id,status").in_("status", ["pending", "paid"])
              .gte("created_at", since).order("created_at", desc=True).limit(100).execute().data or [])
    for o in orders:
        if not o.get("payment_link_id"):
            continue
        result["checked"] += 1
        try:
            status = confirm_college_payment_link(o["payment_link_id"])
            if status == "activated":
                result["colleges_activated"] += 1
            elif status == "paid":
                result["colleges_need_admin"] += 1
        except Exception:
            result["errors"] += 1
            log.exception("Re-check failed for college order %s", o.get("payment_link_id"))
    return result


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
    if cached and cached.get("user") == st.session_state["sb_user"]["id"] and time.time() < cached["until"]:
        return cached["rows"]
    try:
        rows = (get_authenticated_supabase_client().table("user_notices").select("id,kind,message,created_at")
                .is_("dismissed_at", "null").order("created_at", desc=True).limit(5).execute().data) or []
    except Exception:
        rows = []
    st.session_state["notice_cache"] = {"user": st.session_state["sb_user"]["id"], "rows": rows, "until": time.time() + PLAN_CACHE_SECONDS}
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
