"""Keep me logged in, like on other websites. The browser keeps a random code; the database keeps only its SHA-256 hash.
On a new visit the server looks the code up and starts a Supabase session for that user. Every visit starts the DAYS
again, so whoever comes back within that time never signs in again. Passwords and Supabase tokens are never stored in
the browser. Log out, a password change and "Sign out of all devices" make the code useless.

The code is read by a small invisible component (core/components/keep_login): Streamlit Community Cloud removes cookies
before they reach the app. Every tab keeps its own code, so two tabs can be signed in to two accounts; a new tab opens
with the account that signed in last."""
import datetime as dt
import hashlib
import logging
import re
import secrets
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

DAYS = 60
MAX_DEVICES = 10
TABLE = "remembered_logins"
JOB_KEY = "_keep_job"            # what the browser has to save or delete
ASK_KEY = "orinnco_keep_login"   # the component; its answer is {"code": ...}
FRESH = 300                      # seconds a shared session must still be valid
TRIED_KEY = "_keep_login_tried"
CODE_RE = re.compile(r"^[A-Za-z0-9_-]{43}$")
log = logging.getLogger(__name__)
_BROWSER = components.declare_component("orinnco_keep_login", path=str(Path(__file__).parent / "components" / "keep_login"))


def _hash(code):
    return hashlib.sha256(code.encode()).hexdigest()


def _db():
    from core.billing import service_client
    return service_client()


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _answer():
    """What the browser said: None = nothing yet, '' = it has no code."""
    value = st.session_state.get(ASK_KEY)
    return str(value.get("code") or "") if isinstance(value, dict) else None


def _browser_code():
    """The code of this tab, or ''."""
    job = st.session_state.get(JOB_KEY)
    code = job["code"] if job else _answer() or ""
    return code if CODE_RE.match(code) else ""


def _tell_browser(kind, code="", old=""):
    """kind: "login" (this tab and new tabs), "seen" (this tab) or "out" (this tab; old = the code that ended)."""
    n = (st.session_state.get(JOB_KEY) or {}).get("n", 0) + 1
    st.session_state[JOB_KEY] = {"n": n, "kind": kind, "code": code, "old": old}


def waiting():
    """True on the first moment of a visit, until the browser has said whether it has a code."""
    return not (st.session_state.get("sb_user") or st.session_state.get(TRIED_KEY)) and not _browser_code() and _answer() is None


def render_browser():
    """The invisible component. Drawn on every run at the same place, so a rerun right after login cannot skip it."""
    with st.container(key="orinnco_keep"):
        st.html("<style>.st-key-orinnco_keep, [data-testid='stLayoutWrapper']:has(> .st-key-orinnco_keep) { display: none !important; }</style>")
        _BROWSER(ask=waiting(), job=st.session_state.get(JOB_KEY), key=ASK_KEY, default=None)


def render_wait():
    """Shown for a moment instead of the login form, so somebody who stays signed in never sees that form."""
    st.markdown("<div style='text-align:center;padding:26vh 0 12px'><div style='font-size:64px;line-height:1.2'>🌐</div>"
                "<b style='letter-spacing:5px'>ORINNCO</b></div>", unsafe_allow_html=True)
    _give_up()


@st.fragment(run_every=4)
def _give_up():
    """If the browser never answers (very old or blocked), the login form opens by itself."""
    first = st.session_state.setdefault("_keep_wait_from", time.time())
    if time.time() - first > 3:
        st.session_state[TRIED_KEY] = True
        st.rerun()


# ---- One Supabase session per remembered browser, shared by its tabs and refreshes. Supabase allows only 30 new sessions
# in 5 minutes for the whole server, so a refresh must not start a new one each time. Kept in the server's memory only.
@st.cache_resource(show_spinner=False)
def _sessions():
    return {}


def _expiry(token):
    from core.auth import _token_expiry
    return _token_expiry(token or "")


def share():
    """Save this tab's login for the next refresh of the same browser."""
    code, user = st.session_state.get("_keep_code"), st.session_state.get("sb_user")
    access, refresh = st.session_state.get("sb_access_token"), st.session_state.get("sb_refresh_token")
    if not (code and user and access and refresh):
        return
    box = _sessions()
    if len(box) > 3000:
        for key in [k for k, v in list(box.items()) if v["exp"] < time.time()]:
            box.pop(key, None)
    box[_hash(code)] = {"access": access, "refresh": refresh, "user": dict(user), "exp": _expiry(access)}


def lost():
    """The login of a remembered browser broke (not a log out): forget its tokens and let the next run sign in again.
    At most twice per visit, so a real problem ends at the login form."""
    code = st.session_state.pop("_keep_code", None)
    if not code:
        return
    _sessions().pop(_hash(code), None)
    n = st.session_state["_keep_lost"] = st.session_state.get("_keep_lost", 0) + 1
    if n <= 2:
        st.session_state.pop(TRIED_KEY, None)


def adopt():
    """Another tab of this browser may have renewed the login already: take that one instead of an old token."""
    code, user = st.session_state.get("_keep_code"), st.session_state.get("sb_user")
    seen = _sessions().get(_hash(code)) if code else None
    if seen and user and seen["user"].get("id") == user.get("id") and seen["exp"] > _expiry(st.session_state.get("sb_access_token")):
        st.session_state["sb_access_token"], st.session_state["sb_refresh_token"] = seen["access"], seen["refresh"]


def remember(user_id):
    """After a login: remember this browser. Never blocks the login."""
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
    _tell_browser("login", code)
    share()
    return True


@st.cache_data(ttl=600, show_spinner=False)
def _email_of(user_id):
    return _db().auth.admin.get_user_by_id(user_id).user.email


def _renew(db, row, code):
    """This visit starts the DAYS again (written at most once a day)."""
    try:
        end = dt.datetime.fromisoformat(str(row["expires_at"]).replace("Z", "+00:00"))
        if end < _now() + dt.timedelta(days=DAYS - 1):
            db.table(TABLE).update({"expires_at": (_now() + dt.timedelta(days=DAYS)).isoformat()}).eq("token_hash", _hash(code)).execute()
    except Exception as exc:
        log.warning("ORINNCO keep-login not renewed: %s", type(exc).__name__)
    _tell_browser("seen", code)


def restore():
    """On a new visit: sign the remembered user in. Tried once per visit, as soon as the browser's code is known."""
    if st.session_state.get("sb_user") or st.session_state.get(TRIED_KEY) or waiting():
        return False
    st.session_state[TRIED_KEY] = True
    code = _browser_code()
    if not code:
        return False
    try:
        db = _db()
        rows = (db.table(TABLE).select("user_id,expires_at").eq("token_hash", _hash(code))
                .gt("expires_at", _now().isoformat()).limit(1).execute().data or [])
        if not rows:
            _tell_browser("out", old=code)
            return False
        uid = rows[0]["user_id"]
        from core import prefetch
        seen = _sessions().get(_hash(code))
        if seen and seen["user"].get("id") == uid and seen["exp"] > time.time() + FRESH:
            ahead = prefetch.start(uid, seen["user"].get("email"))
            st.session_state["sb_access_token"], st.session_state["sb_refresh_token"] = seen["access"], seen["refresh"]
            st.session_state["sb_user"] = dict(seen["user"])
        else:
            email = _email_of(uid)
            from core.auth import verify_email_link
            ahead = prefetch.start(uid, email)   # read while the login is being made
            for attempt in (1, 2):   # two tabs opening together can use up each other's one-time code
                try:
                    link = db.auth.admin.generate_link({"type": "magiclink", "email": email})   # sends no email
                    verify_email_link(link.properties.hashed_token, "magiclink")
                    break
                except Exception:
                    if attempt == 2:
                        _email_of.clear()   # the email may have been changed
                        raise
            if st.session_state["sb_user"]["id"] != uid:
                from core.auth import clear_local_session
                clear_local_session()
                return False
        st.session_state["_keep_code"] = code
        share()
        _renew(db, rows[0], code)
        prefetch.finish(ahead)
        return True
    except Exception as exc:   # the login form is shown instead; the code stays for the next visit
        log.warning("ORINNCO keep-login restore failed: %s", type(exc).__name__)
        return False


def forget():
    """Log out in this tab. An account that is open in another tab stays signed in there."""
    code = st.session_state.pop("_keep_code", "")
    st.session_state[TRIED_KEY] = True
    _tell_browser("out", old=code)
    if not code:
        return
    _sessions().pop(_hash(code), None)
    try:
        _db().table(TABLE).delete().eq("token_hash", _hash(code)).execute()
    except Exception as exc:
        log.warning("ORINNCO keep-login not removed: %s", type(exc).__name__)


def another_account():
    """Show the login form in this tab only. Nothing is logged out: other tabs and new tabs keep the present account."""
    from core.auth import clear_local_session
    st.session_state.pop("_keep_code", None)
    st.session_state[TRIED_KEY] = True
    _tell_browser("out")
    clear_local_session()


def forget_all(user_id):
    """Every remembered browser of this user (password change, sign out of all devices)."""
    code = st.session_state.pop("_keep_code", "")
    st.session_state[TRIED_KEY] = True
    _tell_browser("out", old=code)
    if user_id:
        for key in [k for k, v in list(_sessions().items()) if v["user"].get("id") == user_id]:
            _sessions().pop(key, None)
        try:
            _db().table(TABLE).delete().eq("user_id", user_id).execute()
        except Exception as exc:
            log.warning("ORINNCO keep-login not removed: %s", type(exc).__name__)
