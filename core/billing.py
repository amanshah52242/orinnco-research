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
import time
import uuid

import requests
import streamlit as st

from core.auth import get_authenticated_supabase_client

RAZORPAY_API = "https://api.razorpay.com/v1"

# ------------------------------------------------------------------
# OWNER: prices live here. Amounts are in rupees, inclusive of all taxes.
# ------------------------------------------------------------------
PLANS = {
    "pro_month": {"name": "Pro · 1 month", "price": 149, "days": 30, "note": "Try everything"},
    "pro_6month": {"name": "Pro · 6 months", "price": 599, "days": 182, "note": "One semester, save 33%"},
    "pro_year": {"name": "Pro · 1 year", "price": 999, "days": 365, "note": "Best value, save 44%"},
}

COLLEGE_PLANS = [
    ("Pilot", "Free for 30 days", "Up to 50 students, all Pro labs, setup help"),
    ("Department", "₹5,000 / year", "Up to 100 students (₹50 per student), all Pro labs and certificates, progress reports"),
    ("Campus", "₹15,000 / year", "Up to 300 students (₹50 per student), several departments, teacher training session"),
    ("University", "₹50 per student / year", "300+ students or many campuses, custom labs on request"),
]

# OWNER: launch switch.
#   True  = everything is FREE for everyone (all 3D labs and certificates). No payment buttons.
#   False = Free/Pro plans with Razorpay payments (add the Razorpay keys to secrets first).
# You can also set FREE_LAUNCH = "false" in Streamlit secrets instead of editing this line.
FREE_LAUNCH = True

# 3D machines that stay free for everyone (by function name). Every other *_3d tool needs Pro.
FREE_3D_TOOLS = {"microscope_3d"}
PRO_PLANS = {"pro", "college"}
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


def free_launch():
    """True while everything is free (launch period).
    Order: FREE_LAUNCH secret, then the switch in the Admin panel, then the line above."""
    for value in (_secret("FREE_LAUNCH"), app_setting("free_launch")):
        flag = _truthy(value)
        if flag is not None:
            return flag
    return FREE_LAUNCH


def certificates_ready():
    """Certificates are saved with the server-side Supabase service key."""
    return bool(_secret("SUPABASE_SERVICE_ROLE_KEY"))


def free_for_me():
    """True when the signed-in user (or a visitor) gets everything free because of the launch."""
    return free_launch() and not launch_excluded()


def payments_ready():
    """True when paid plans are switched on and the Razorpay keys and the Supabase service key are set."""
    return not free_for_me() and bool(_secret("RAZORPAY_KEY_ID") and _secret("RAZORPAY_KEY_SECRET") and _secret("SUPABASE_SERVICE_ROLE_KEY"))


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


def has_paid_plan(row=None):
    """True when the user has an active Pro / college plan of their own (paid or given by the owner)."""
    row = get_subscription() if row is None else row
    if not row or row.get("status") != "active" or row.get("plan") not in PRO_PLANS:
        return False
    end = _parse_time(row.get("current_period_end"))
    return end is None or end > _now()


def launch_excluded(row=None):
    """True when the owner asked this user to buy Pro even during the free launch."""
    row = get_subscription() if row is None else row
    return bool(row and row.get("launch_excluded"))


def is_pro():
    row = get_subscription()
    if has_paid_plan(row):
        return True
    return free_launch() and not launch_excluded(row)


def plan_end():
    row = get_subscription()
    return _parse_time(row.get("current_period_end")) if has_paid_plan(row) else None


def days_left():
    end = plan_end()
    if end is None:
        return None
    return max(0, (end - _now()).days)


def plan_name():
    """Short name for badges: Pro, College, Free launch or Free."""
    row = get_subscription()
    if has_paid_plan(row):
        return "College" if row.get("plan") == "college" else "Pro"
    if free_launch() and not launch_excluded(row):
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
        return ("College plan" if row.get("plan") == "college" else "Pro") + until + gift
    if free_launch() and not launch_excluded(row):
        return "Free launch: everything unlocked"
    return "Free"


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
    st.info(f"🔒 **{title}** is part of **ORINNCO Pro**. The 3D microscope and all calculators stay free.")
    st.markdown("Pro unlocks every 3D lab machine with the tutor, plus completion certificates. "
                f"From **₹{PLANS['pro_month']['price']}/month** or **₹{PLANS['pro_year']['price']}/year**.")
    try:
        st.page_link("pricing.py", label="💎 See plans and upgrade")
    except Exception:
        st.markdown("[💎 See plans and upgrade](/pricing)")


# ------------------------------------------------------------------
# Payments
# ------------------------------------------------------------------
def create_checkout(plan_id):
    """Create a Razorpay Payment Link for the signed-in user. Returns the payment page URL."""
    user = st.session_state.get("sb_user")
    if not user:
        raise RuntimeError("Please sign in first.")
    plan = PLANS[plan_id]
    reference = "orn_" + uuid.uuid4().hex[:24]
    link = _razorpay("POST", "/payment_links", json={
        "amount": plan["price"] * 100,  # paise
        "currency": "INR",
        "accept_partial": False,
        "description": f"ORINNCO {plan['name']}",
        "reference_id": reference,
        "customer": {"email": user.get("email", "")},
        "notify": {"sms": False, "email": False},
        "reminder_enable": False,
        "notes": {"user_id": user["id"], "plan_id": plan_id},
        "callback_url": app_url() + "/pricing",
        "callback_method": "get",
    })
    service_client().table("payments").insert({
        "user_id": user["id"], "email": user.get("email"), "plan_id": plan_id,
        "amount_paise": plan["price"] * 100, "payment_link_id": link["id"],
        "reference_id": reference, "short_url": link.get("short_url"), "status": "created",
    }).execute()
    return link["short_url"]


def signature_ok(params):
    """Check the signature Razorpay adds to the redirect (HMAC-SHA256 with the key secret)."""
    try:
        payload = "|".join([params["razorpay_payment_link_id"], params.get("razorpay_payment_link_reference_id", ""),
                            params["razorpay_payment_link_status"], params["razorpay_payment_id"]])
        expected = hmac.new(_secret("RAZORPAY_KEY_SECRET").encode(), payload.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, params.get("razorpay_signature", ""))
    except KeyError:
        return False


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
    if int(link.get("amount_paid", 0)) < int(pay["amount_paise"]):
        return "partially_paid"
    payment_id = ((link.get("payments") or [{}])[-1] or {}).get("payment_id")
    # Mark as paid only if it is still "created". This makes sure one payment adds days only once.
    updated = (db.table("payments").update({"status": "paid", "razorpay_payment_id": payment_id,
                                            "paid_at": _now().isoformat()})
               .eq("payment_link_id", link_id).eq("status", "created").execute().data)
    if not updated:
        return "already"
    _extend_plan(db, pay["user_id"], PLANS[pay["plan_id"]]["days"])
    st.session_state.pop("plan_cache", None)
    return "paid"


def _extend_plan(db, user_id, days):
    rows = db.table("subscriptions").select("plan,status,current_period_end").eq("user_id", user_id).limit(1).execute().data
    start = _now()
    if rows and rows[0].get("status") == "active":
        end = _parse_time(rows[0].get("current_period_end"))
        if end and end > start:
            start = end  # renewing early adds days on top of the current plan
    new_end = start + dt.timedelta(days=days)
    plan = rows[0]["plan"] if rows and rows[0].get("plan") == "college" else "pro"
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
                .select("plan_id,amount_paise,status,created_at,paid_at")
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
