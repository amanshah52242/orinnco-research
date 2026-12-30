"""Founder-only admin tools. Every function here uses the server-side Supabase service key,
so it must only be called after verify_admin() has passed.

Who is an admin: the emails in the ADMIN_EMAILS secret (comma separated), or the default below.
"""
import datetime as dt

import streamlit as st

from core.auth import get_authenticated_supabase_client
from core.billing import _secret, service_client

DEFAULT_ADMIN_EMAILS = "hello@orinnco.com"
# The owner's login moved away from this address, so no account has it now and a stranger could register it.
# It is never an admin, even if it is still written in the ADMIN_EMAILS secret.
RETIRED_ADMIN_EMAILS = {"orinnco@zohomail.in"}

# Tables counted on the Overview tab: (table, label, emoji)
ACTIVITY_TABLES = [
    ("research_projects", "Research projects", "📝"),
    ("research_notes", "Research notes", "🗒️"),
    ("research_papers", "Saved papers", "📚"),
    ("blast_results", "Saved BLAST results", "🧬"),
    ("idea_submissions", "Idea submissions", "💡"),
    ("institution_enquiries", "College enquiries", "🏫"),
    ("certificates", "Certificates issued", "🎓"),
    ("payments", "Payment attempts", "💳"),
    ("support_tickets", "Support tickets", "🛟"),
]
IDEA_STATUSES = ["Submitted", "Under review", "Shortlisted", "Approved", "Rejected"]
ENQUIRY_STATUSES = ["new", "contacted", "demo done", "pilot", "won", "lost"]


def admin_emails():
    raw = _secret("ADMIN_EMAILS", DEFAULT_ADMIN_EMAILS) or DEFAULT_ADMIN_EMAILS
    return {e.strip().lower() for e in raw.split(",") if e.strip()} - RETIRED_ADMIN_EMAILS


def looks_like_admin():
    """Cheap check (no network) used only to show the Admin button. The page itself calls verify_admin()."""
    user = st.session_state.get("sb_user") or {}
    return (user.get("email") or "").lower() in admin_emails()


def verify_admin():
    """Strong check: ask Supabase who owns the current login token, and compare that email."""
    if not looks_like_admin():
        return False
    try:
        client = get_authenticated_supabase_client()
        user = client.auth.get_user().user
    except Exception:
        return False
    return bool(user and (user.email or "").lower() in admin_emails() and getattr(user, "email_confirmed_at", None))


def _check_new_email(new_email, current_password):
    """Shared checks for both ways of changing the admin's login email. Returns (new email, user)."""
    from core.auth import clean_email, sign_in, valid_email
    old = ((st.session_state.get("sb_user") or {}).get("email") or "").lower()
    new = clean_email(new_email or "").lower()
    if not valid_email(new):
        raise ValueError("Please enter a valid email address.")
    if new == old:
        raise ValueError("That is already your login email.")
    if new not in admin_emails():
        raise ValueError(f"First add {new} to ADMIN_EMAILS in Streamlit secrets, otherwise this account would lose the Admin panel.")
    try:
        sign_in(old, current_password)  # checks the current password
    except Exception:
        raise ValueError("Your current password is not correct.")
    return new, st.session_state["sb_user"]


def request_own_email_change(new_email, current_password):
    """The standard way: Supabase emails a confirmation link (to the new email, and to the old one if
    'Secure email change' is on). The email changes when the link(s) are opened."""
    from core.auth import app_url, get_authenticated_supabase_client
    new, _user = _check_new_email(new_email, current_password)
    get_authenticated_supabase_client().auth.update_user({"email": new}, {"email_redirect_to": app_url()})
    return new


def change_own_email(new_email, current_password):
    """Change the signed-in admin's OWN login email at once (no confirmation mail), with the service key.

    The current password is checked first, and the new email must already be an admin email, so the
    Admin panel is not lost. Data and password stay the same. Returns the new email; raises ValueError
    with a message to show the user."""
    from core.auth import PROFILE_KEY
    new, user = _check_new_email(new_email, current_password)
    try:
        taken = any((u["email"] or "").lower() == new and u["id"] != user["id"] for u in list_users())
    except Exception as exc:
        raise RuntimeError(f"could not read the user list ({exc})")
    if taken:
        raise ValueError("Another ORINNCO account already uses that email. Delete that account first, then try again.")
    try:
        service_client().auth.admin.update_user_by_id(user["id"], {"email": new, "email_confirm": True})
    except Exception as exc:
        raise RuntimeError(f"Supabase refused the change ({exc})")
    st.session_state["sb_user"] = {**user, "email": new}
    st.session_state.pop(PROFILE_KEY, None)
    return new




def change_own_password(current_password, new_password, confirm_password):
    """Securely change the signed-in admin's own Supabase Auth password."""
    from core.auth import sign_in, get_authenticated_supabase_client

    email = ((st.session_state.get("sb_user") or {}).get("email") or "").strip().lower()
    if not email:
        raise ValueError("Your admin login session could not be found. Please sign in again.")
    if not current_password:
        raise ValueError("Enter your current password.")
    if len(new_password or "") < 8:
        raise ValueError("Your new password must be at least 8 characters.")
    if new_password != confirm_password:
        raise ValueError("The new passwords do not match.")
    if new_password == current_password:
        raise ValueError("Choose a password different from your current password.")
    try:
        sign_in(email, current_password)
    except Exception:
        raise ValueError("Your current password is not correct.")
    try:
        get_authenticated_supabase_client().auth.update_user({"password": new_password})
    except Exception as exc:
        raise RuntimeError(f"Supabase refused the password change ({str(exc)[:240]})")
    from core import remember
    remember.forget_all((st.session_state.get("sb_user") or {}).get("id"))
    return True


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _time(v):
    if not v:
        return None
    if isinstance(v, dt.datetime):
        return v if v.tzinfo else v.replace(tzinfo=dt.timezone.utc)
    try:
        return dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None


def list_users(max_users=5000):
    """All sign-ups as simple dicts (email, created, last sign-in, confirmed)."""
    db = service_client()
    out, page = [], 1
    while len(out) < max_users:
        batch = db.auth.admin.list_users(page=page, per_page=1000) or []
        for u in batch:
            meta = getattr(u, "user_metadata", None) or {}
            out.append({"id": u.id, "email": u.email, "created_at": _time(u.created_at),
                        "name": (meta.get("full_name") or "").strip(), "institution": (meta.get("institution") or "").strip(),
                        "last_sign_in_at": _time(getattr(u, "last_sign_in_at", None)),
                        "confirmed": bool(getattr(u, "email_confirmed_at", None))})
        if len(batch) < 1000:
            break
        page += 1
    return out


def count_rows(table):
    """Number of rows in a table, or None if the table does not exist yet."""
    try:
        return service_client().table(table).select("*", count="exact", head=True).execute().count
    except Exception:
        return None


def fetch(table, order="created_at", limit=500):
    try:
        return (service_client().table(table).select("*").order(order, desc=True).limit(limit).execute().data) or []
    except Exception:
        return []


def subscriptions_by_user():
    return {r["user_id"]: r for r in fetch("subscriptions", order="updated_at", limit=5000)}


def set_status(table, row_id, status):
    service_client().table(table).update({"status": status}).eq("id", row_id).execute()


LIFETIME_DAYS = 36500  # "lifetime" = 100 years


def _upsert_subscription(user_id, **fields):
    row = {"user_id": user_id, "updated_at": _now().isoformat(), **fields}
    db = service_client()
    try:
        db.table("subscriptions").upsert(row).execute()
    except Exception:
        # Older database without the new columns (run 20261218120000_admin_controls.sql): save the basics.
        for extra in ("source", "note", "launch_excluded"):
            row.pop(extra, None)
        db.table("subscriptions").upsert(row).execute()


def grant_pro(user_id, days, plan="pro", note=None):
    """Give a user Premium for free (owner gift). days=None means lifetime."""
    end = _now() + dt.timedelta(days=int(days or LIFETIME_DAYS))
    _upsert_subscription(user_id, plan=plan, status="active", current_period_end=end.isoformat(),
                         source="admin_gift", note=note, launch_excluded=False)
    return end


def remove_pro(user_id, ask_to_upgrade=False, note=None):
    """End a user's Premium. ask_to_upgrade=True also removes the free-launch access for this user,
    so they must buy Pro to use the Pro tools."""
    _upsert_subscription(user_id, plan="free", status="cancelled", current_period_end=_now().isoformat(),
                         source="admin", note=note, launch_excluded=bool(ask_to_upgrade))


def allow_free_launch(user_id):
    """Undo ask_to_upgrade: the user gets the free-launch access again."""
    _upsert_subscription(user_id, launch_excluded=False)


def send_notice(user_id, message, kind="info"):
    service_client().table("user_notices").insert(
        {"user_id": user_id, "kind": kind, "message": message.strip()[:600]}).execute()


def set_app_setting(key, value):
    service_client().table("app_settings").upsert(
        {"key": key, "value": str(value), "updated_at": _now().isoformat()}).execute()
    st.session_state.pop("app_settings_cache", None)
