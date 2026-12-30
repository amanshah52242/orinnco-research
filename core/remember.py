"""Keep me logged in (5 days). The browser keeps a random code in a cookie; the database keeps only its SHA-256 hash.
On a new visit the server looks the code up and starts a fresh Supabase session for that user. Passwords and Supabase
tokens are never stored in the browser. Log out, a password change and "Sign out of all devices" make the code useless."""
import datetime as dt
import hashlib
import logging
import re
import secrets

import streamlit as st

COOKIE = "orinnco_keep"
DAYS = 5
MAX_DEVICES = 10
TABLE = "remembered_logins"
SCRIPT_KEY = "_keep_cookie_script"
TRIED_KEY = "_keep_login_tried"
CODE_RE = re.compile(r"^[A-Za-z0-9_-]{43}$")
log = logging.getLogger(__name__)


def _hash(code):
    return hashlib.sha256(code.encode()).hexdigest()


def _db():
    from core.billing import service_client
    return service_client()


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _browser_code():
    """The code this browser sent, or ''."""
    try:
        code = str(st.context.cookies.get(COOKIE) or "")
    except Exception:
        return ""
    return code if CODE_RE.match(code) else ""


def _set_cookie(value, max_age):
    st.session_state[SCRIPT_KEY] = (
        f"<script>document.cookie = '{COOKIE}={value}; Max-Age={max_age}; Path=/; SameSite=Lax'"
        " + (location.protocol === 'https:' ? '; Secure' : '');</script>")


def render_cookie():
    """Write or delete the cookie in the browser. Called on every run, so a rerun right after login cannot skip it."""
    script = st.session_state.get(SCRIPT_KEY)
    if script:
        try:
            st.html(script, unsafe_allow_javascript=True)
        except Exception:
            log.warning("ORINNCO keep-login cookie could not be written")


def remember(user_id):
    """After a login: remember this browser for 5 days. Never blocks the login."""
    code = secrets.token_urlsafe(32)
    try:
        db = _db()
        db.table(TABLE).insert({"token_hash": _hash(code), "user_id": user_id,
                                "expires_at": (_now() + dt.timedelta(days=DAYS)).isoformat()}).execute()
        rows = (db.table(TABLE).select("token_hash").eq("user_id", user_id)
                .order("created_at", desc=True).execute().data or [])
        for row in rows[MAX_DEVICES:]:   # keep only the newest devices
            db.table(TABLE).delete().eq("token_hash", row["token_hash"]).execute()
    except Exception as exc:
        log.warning("ORINNCO keep-login not saved: %s", type(exc).__name__)
        return False
    st.session_state["_keep_code"] = code
    _set_cookie(code, DAYS * 86400)
    return True


@st.cache_data(ttl=600, show_spinner=False)
def _email_of(user_id):
    return _db().auth.admin.get_user_by_id(user_id).user.email


def restore():
    """On a new visit: sign the remembered user in. Tried once per browser session."""
    if st.session_state.get("sb_user") or st.session_state.get(TRIED_KEY):
        return False
    st.session_state[TRIED_KEY] = True
    code = _browser_code()
    if not code:
        return False
    try:
        db = _db()
        rows = (db.table(TABLE).select("user_id").eq("token_hash", _hash(code))
                .gt("expires_at", _now().isoformat()).limit(1).execute().data or [])
        if not rows:
            _set_cookie("", 0)
            return False
        email = _email_of(rows[0]["user_id"])
        from core import prefetch
        from core.auth import verify_email_link
        ahead = prefetch.start(rows[0]["user_id"], email)   # read while the login is being made
        for attempt in (1, 2):   # two tabs opening together can use up each other's one-time code
            try:
                link = db.auth.admin.generate_link({"type": "magiclink", "email": email})   # sends no email
                verify_email_link(link.properties.hashed_token, "magiclink")
                break
            except Exception:
                if attempt == 2:
                    _email_of.clear()   # the email may have been changed
                    raise
        if st.session_state["sb_user"]["id"] != rows[0]["user_id"]:
            from core.auth import clear_local_session
            clear_local_session()
            return False
        st.session_state["_keep_code"] = code
        prefetch.finish(ahead)
        return True
    except Exception as exc:   # the login form is shown instead; the cookie stays for the next visit
        log.warning("ORINNCO keep-login restore failed: %s", type(exc).__name__)
        return False


def forget():
    """Log out on this browser."""
    codes = {st.session_state.pop("_keep_code", ""), _browser_code()} - {""}
    st.session_state[TRIED_KEY] = True
    _set_cookie("", 0)
    for code in codes:
        try:
            _db().table(TABLE).delete().eq("token_hash", _hash(code)).execute()
        except Exception as exc:
            log.warning("ORINNCO keep-login not removed: %s", type(exc).__name__)


def forget_all(user_id):
    """Every remembered browser of this user (password change, sign out of all devices)."""
    st.session_state.pop("_keep_code", None)
    st.session_state[TRIED_KEY] = True
    _set_cookie("", 0)
    if user_id:
        try:
            _db().table(TABLE).delete().eq("user_id", user_id).execute()
        except Exception as exc:
            log.warning("ORINNCO keep-login not removed: %s", type(exc).__name__)
