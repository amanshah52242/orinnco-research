import base64
import json
import os
import re
import time
from urllib.parse import quote, unquote

import streamlit as st
from supabase import ClientOptions, create_client

# SPEED: one Supabase client per browser session, reused on every rerun. Without this every
# database call built a new client and asked Supabase "who is this token?" first (an extra
# round trip each time), and each new client started its own token-refresh timer thread.
CLIENT_KEY = "_sb_client_cache"
PROFILE_KEY = "_sb_profile_cache"
TOKEN_MARGIN = 60  # seconds: refresh the login a minute before the token runs out
PROFILE_CACHE_SECONDS = 300

# STAY SIGNED IN: a browser refresh starts a new Streamlit session and forgets st.session_state, so
# without this every refresh went back to the login page. The Supabase session tokens are also kept
# in a browser cookie; the first run of a new session reads it (st.context.cookies) and signs the
# user back in. The cookie is rewritten whenever Supabase gives new tokens and deleted on sign out.
LOGIN_COOKIE = "orinnco_login"
LOGIN_DAYS = 30
_COOKIE_PENDING = "_login_cookie_pending"   # value to write into the browser on this run ("" deletes it)
_COOKIE_VALUE = "_login_cookie_value"       # value the browser cookie holds now
_COOKIE_CHECKED = "_login_cookie_checked"   # the cookie is read once per session (st.context.cookies is from session start)


def _user_dict(user):
    meta = getattr(user, "user_metadata", None) or {}
    return {"id": user.id, "email": user.email, "full_name": (meta.get("full_name") or "").strip() or None,
            "institution": (meta.get("institution") or "").strip() or None,
            "research_bio": (meta.get("research_bio") or "").strip(),
            "research_interests": (meta.get("research_interests") or "").strip(),
            "research_skills": (meta.get("research_skills") or "").strip(),
            "orcid": (meta.get("orcid") or "").strip(),
            "portfolio_url": (meta.get("portfolio_url") or "").strip()}


def get_supabase_client():
    """Create a Supabase client using Streamlit secrets."""
    url = os.environ.get("SUPABASE_URL", "").strip()
    key = os.environ.get("SUPABASE_KEY", "").strip()

    if not url or not key:
        try:
            url = url or str(st.secrets.get("SUPABASE_URL", "")).strip()
            key = key or str(st.secrets.get("SUPABASE_KEY", "")).strip()
        except Exception:
            pass

    if not url or not key:
        raise RuntimeError(
            "Supabase configuration is missing. Check .streamlit/secrets.toml."
        )

    # We refresh tokens ourselves (see get_authenticated_supabase_client), so no background timers.
    return create_client(url, key, options=ClientOptions(auto_refresh_token=False, persist_session=False))


def _token_expiry(access_token):
    """The exp time inside a Supabase access token (JWT), or 0 if it cannot be read."""
    try:
        payload = access_token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        return int(json.loads(base64.urlsafe_b64decode(payload)).get("exp") or 0)
    except Exception:
        return 0


def _remember_client(client, session):
    """Keep a client that is signed in with this session, for reuse until the token nearly expires."""
    st.session_state[CLIENT_KEY] = {
        "client": client,
        "token": session.access_token,
        "user": getattr(getattr(session, "user", None), "id", None),
        "exp": _token_expiry(session.access_token),
    }


def _save_session(session):
    """Keep only the Supabase session tokens in Streamlit session state."""
    if session is None:
        return False

    st.session_state["sb_access_token"] = session.access_token
    st.session_state["sb_refresh_token"] = session.refresh_token
    _queue_cookie(f"{session.access_token}|{session.refresh_token}")
    return True


def _queue_cookie(value):
    """Ask write_login_cookie() to store this value in the browser (only when it changed)."""
    if st.session_state.get(_COOKIE_VALUE) != value:
        st.session_state[_COOKIE_PENDING] = value


def write_login_cookie():
    """Write or delete the login cookie in the browser if the login changed. Call on every run (app.py)."""
    if _COOKIE_PENDING not in st.session_state:
        return
    value = st.session_state.pop(_COOKIE_PENDING)
    st.session_state[_COOKIE_VALUE] = value
    age = LOGIN_DAYS * 86400 if value else 0
    js = (f"<script>document.cookie = '{LOGIN_COOKIE}={quote(value, safe='')}; Max-Age={age}; Path=/; "
          f"SameSite=Lax' + (location.protocol === 'https:' ? '; Secure' : '');</script>")
    # hidden: the script runs, the empty element takes no space
    st.html("<style>.st-key-orinnco_login_cookie{display:none!important}</style>")
    with st.container(key="orinnco_login_cookie"):
        try:
            st.html(js, unsafe_allow_javascript=True)
        except TypeError:  # older Streamlit: a hidden component iframe (same site, so it can set the cookie)
            import streamlit.components.v1 as components
            components.html(js, height=0)


def restore_from_cookie():
    """After a browser refresh, sign the user back in from the login cookie (once per session)."""
    if st.session_state.get("sb_user") or st.session_state.get(_COOKIE_CHECKED):
        return st.session_state.get("sb_user")
    st.session_state[_COOKIE_CHECKED] = True
    try:
        raw = unquote(st.context.cookies.get(LOGIN_COOKIE) or "")
    except Exception:
        raw = ""
    if "|" not in raw:
        return None
    st.session_state[_COOKIE_VALUE] = raw
    access_token, refresh_token = raw.split("|", 1)
    st.session_state["sb_access_token"] = access_token
    st.session_state["sb_refresh_token"] = refresh_token
    return restore_session()  # checks the tokens with Supabase; clears the cookie if they are no longer valid



def exchange_auth_code(code):
    """Exchange Supabase email-confirmation PKCE code for a session."""
    client = get_supabase_client()
    response = client.auth.exchange_code_for_session(code)

    session = getattr(response, "session", None)
    user = getattr(response, "user", None)

    if session is None or user is None:
        raise RuntimeError("Email confirmation did not return an authenticated session.")

    _save_session(session)
    _remember_client(client, session)
    user_data = _user_dict(user)
    st.session_state["sb_user"] = user_data
    return user_data


def verify_email_link(token_hash, link_type):
    """Sign in from an email link that carries ?token_hash=...&type=... (works in any tab or browser).
    link_type is "signup", "email", "recovery", "magiclink" or "invite"."""
    client = get_supabase_client()
    response = client.auth.verify_otp({"token_hash": token_hash, "type": link_type})
    session = getattr(response, "session", None)
    user = getattr(response, "user", None)
    if session is None or user is None:
        raise RuntimeError("The link did not return a session.")
    _save_session(session)
    _remember_client(client, session)
    st.session_state["sb_user"] = _user_dict(user)
    return st.session_state["sb_user"]


def clear_local_session():
    """Clear authentication tokens from the current Streamlit session."""
    st.session_state.pop("sb_access_token", None)
    st.session_state.pop("sb_refresh_token", None)
    st.session_state.pop("sb_user", None)
    st.session_state.pop(CLIENT_KEY, None)
    st.session_state.pop(PROFILE_KEY, None)
    _queue_cookie("")  # forget the login in the browser too


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


def clean_email(email):
    return (email or "").strip().lower()


def valid_email(email):
    return bool(EMAIL_RE.match(clean_email(email)))


def app_url():
    value = os.environ.get("APP_URL", "").strip()
    if not value:
        try:
            value = str(st.secrets.get("APP_URL", "")).strip()
        except Exception:
            value = ""
    return (value or "https://orinnco-research.streamlit.app").rstrip("/")


def friendly_error(exc, action="sign in"):
    """Turn a Supabase Auth error into a short message a student understands."""
    text = str(exc).lower()
    if "invalid login" in text or "invalid credentials" in text or "invalid_grant" in text:
        return "The email or password is not correct. Check both, or use Forgot password."
    if "not confirmed" in text or "email_not_confirmed" in text:
        return "Please confirm your email first. Open the link we emailed you, or press Resend confirmation email."
    if "already registered" in text or "already exists" in text or "user_already_exists" in text:
        return "An account with this email already exists. Please sign in, or use Forgot password."
    if "rate limit" in text or "too many" in text or "429" in text or "security purposes" in text:
        return "Too many tries in a short time. Please wait a minute and try again."
    if "weak" in text or ("password" in text and "characters" in text):
        return "Please choose a stronger password: at least 8 characters with letters and numbers."
    if "invalid" in text and "email" in text:
        return "This email address does not look right. Please check it."
    if "signup" in text and "disabled" in text:
        return "New sign-ups are paused for a short time. Please try again later."
    if "configuration is missing" in text:
        return "Login is being set up. Please try again in a few minutes."
    if "network" in text or "timed out" in text or "connection" in text:
        return "We could not reach the login server. Check your internet and try again."
    return f"We could not {action} right now. Please try again in a minute."


def sign_up(email, password, full_name="", institution=""):
    """Register a user. Email confirmation is controlled by Supabase Auth.
    The name and the college / institute / university are kept in the login's user metadata."""
    client = get_supabase_client()
    data = {k: v.strip() for k, v in (("full_name", full_name), ("institution", institution)) if v and v.strip()}
    response = client.auth.sign_up({
        "email": clean_email(email),
        "password": password,
        "options": {
            "data": data,
            "email_redirect_to": app_url(),
        },
    })

    session = getattr(response, "session", None)
    user = getattr(response, "user", None)

    if session is not None:
        _save_session(session)
        st.session_state["sb_user"] = _user_dict(user) if user else None

    return user, session


def sign_in(email, password):
    """Sign in with Supabase email/password authentication."""
    client = get_supabase_client()
    response = client.auth.sign_in_with_password(
        {"email": clean_email(email), "password": password}
    )

    session = getattr(response, "session", None)
    user = getattr(response, "user", None)

    if session is None or user is None:
        raise RuntimeError("Supabase did not return an authenticated session.")

    _save_session(session)
    _remember_client(client, session)
    st.session_state["sb_user"] = _user_dict(user)
    return st.session_state["sb_user"]


def restore_session():
    """Restore and refresh a previously authenticated Streamlit session."""
    access_token = st.session_state.get("sb_access_token")
    refresh_token = st.session_state.get("sb_refresh_token")

    if not access_token or not refresh_token:
        return None

    # SPEED: already checked in this session and the token is still fresh: no network call.
    user = st.session_state.get("sb_user")
    cached = st.session_state.get(CLIENT_KEY)
    if user and cached and cached["token"] == access_token and cached["user"] == user.get("id"):
        if time.time() < cached["exp"] - TOKEN_MARGIN:
            return user
        try:
            get_authenticated_supabase_client()  # refreshes the token that is about to run out
            return st.session_state.get("sb_user")
        except Exception:
            pass  # fall back to the full check below

    try:
        client = get_supabase_client()
        response = client.auth.set_session(access_token, refresh_token)
        session = getattr(response, "session", None)

        if session is None:
            session = client.auth.get_session()

        if session is None:
            clear_local_session()
            return None

        _save_session(session)
        user = getattr(session, "user", None)

        if user is None:
            clear_local_session()
            return None
        _remember_client(client, session)

        user_data = _user_dict(user)
        st.session_state["sb_user"] = user_data
        return user_data

    except Exception:
        clear_local_session()
        return None



def get_current_profile(force=False):
    """The signed-in user's profile row. Cached for 5 minutes in this browser session."""
    user = st.session_state.get("sb_user")
    if not user or not st.session_state.get("sb_access_token") or not st.session_state.get("sb_refresh_token"):
        return None
    cached = st.session_state.get(PROFILE_KEY)
    if cached and not force and cached["user"] == user["id"] and time.time() < cached["until"]:
        return cached["row"]

    response = (
        get_authenticated_supabase_client().table("profiles")
        .select("id,email,full_name,role")
        .eq("id", user["id"])
        .limit(1)
        .execute()
    )
    rows = response.data or []
    # No profile row yet (for example an account made before profiles existed): use the login details.
    row = rows[0] if rows else {"id": user["id"], "email": user.get("email"), "full_name": None, "role": None}
    st.session_state[PROFILE_KEY] = {"user": user["id"], "row": row, "until": time.time() + PROFILE_CACHE_SECONDS}
    return row

def sign_out():
    """Sign out from Supabase and clear the local Streamlit session."""
    try:
        client = get_supabase_client()
        access_token = st.session_state.get("sb_access_token")
        refresh_token = st.session_state.get("sb_refresh_token")

        if access_token and refresh_token:
            client.auth.set_session(access_token, refresh_token)
            client.auth.sign_out()
    finally:
        clear_local_session()


def get_authenticated_supabase_client():
    """Return a Supabase client attached to the current user's session."""
    user = st.session_state.get("sb_user")
    access_token = st.session_state.get("sb_access_token")
    refresh_token = st.session_state.get("sb_refresh_token")

    if not user or not access_token or not refresh_token:
        raise RuntimeError("Please sign in to continue.")

    cached = st.session_state.get(CLIENT_KEY)
    if (cached and cached["token"] == access_token and cached["user"] == user["id"]
            and time.time() < cached["exp"] - TOKEN_MARGIN):
        return cached["client"]

    # First call in this session, or the token is about to expire: check it with Supabase
    # (set_session refreshes it when it has expired) and keep the client for the next calls.
    if cached and time.time() >= cached["exp"] - TOKEN_MARGIN:
        try:
            response = cached["client"].auth.refresh_session(refresh_token)
            if response.session is not None and response.session.user.id == user["id"]:
                _save_session(response.session)
                _remember_client(cached["client"], response.session)
                return cached["client"]
        except Exception:
            pass

    client = get_supabase_client()
    response = client.auth.set_session(access_token, refresh_token)
    session = getattr(response, "session", None)

    if session is None:
        session = client.auth.get_session()

    if session is None or getattr(session, "user", None) is None:
        clear_local_session()
        raise RuntimeError("Your session has expired. Please sign in again.")

    if session.user.id != user["id"]:
        clear_local_session()
        raise RuntimeError("Session verification failed. Please sign in again.")

    _save_session(session)
    _remember_client(client, session)
    return client


def send_password_reset(email):
    """Email a password-reset link. The link opens the app with ?reset=1."""
    get_supabase_client().auth.reset_password_for_email(
        clean_email(email), {"redirect_to": app_url() + "/?reset=1"})


def resend_confirmation(email):
    get_supabase_client().auth.resend(
        {"type": "signup", "email": clean_email(email), "options": {"email_redirect_to": app_url()}})


def update_password(new_password):
    get_authenticated_supabase_client().auth.update_user({"password": new_password})


def update_institution(institution):
    """Save the user's college / institute / university in the login metadata."""
    client = get_authenticated_supabase_client()
    client.auth.update_user({"data": {"institution": institution.strip()}})
    st.session_state["sb_user"] = {**st.session_state["sb_user"], "institution": institution.strip()}


def update_researcher_profile(bio, interests, skills, orcid="", portfolio_url=""):
    """Save optional researcher-portfolio fields privately in the user's Supabase auth metadata."""
    values = {
        "research_bio": (bio or "").strip()[:1000],
        "research_interests": (interests or "").strip()[:500],
        "research_skills": (skills or "").strip()[:500],
        "orcid": (orcid or "").strip()[:40],
        "portfolio_url": (portfolio_url or "").strip()[:250],
    }
    client = get_authenticated_supabase_client()
    client.auth.update_user({"data": values})
    st.session_state["sb_user"] = {**st.session_state["sb_user"], **values}


def update_full_name(full_name):
    """Save the display name in the login metadata and in profiles (when allowed)."""
    client = get_authenticated_supabase_client()
    client.auth.update_user({"data": {"full_name": full_name.strip()}})
    user = st.session_state["sb_user"]
    try:
        client.table("profiles").update({"full_name": full_name.strip()}).eq("id", user["id"]).execute()
    except Exception:
        pass
    st.session_state["sb_user"] = {**user, "full_name": full_name.strip()}
    st.session_state.pop(PROFILE_KEY, None)


def sign_out_everywhere():
    """Sign out on every device (all sessions of this account)."""
    try:
        client = get_authenticated_supabase_client()
        client.auth.sign_out({"scope": "global"})
    finally:
        clear_local_session()


def delete_my_account():
    """Delete the signed-in user's account and all their rows (tables use ON DELETE CASCADE)."""
    from core.billing import service_client
    user = st.session_state["sb_user"]
    db = service_client()
    try:
        db.storage.from_("avatars").remove([f"{user['id']}/avatar"])
    except Exception:
        pass
    db.auth.admin.delete_user(user["id"])
    clear_local_session()
