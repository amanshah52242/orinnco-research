import os
import re
import streamlit as st
from supabase import create_client


def _user_dict(user):
    meta = getattr(user, "user_metadata", None) or {}
    return {"id": user.id, "email": user.email, "full_name": (meta.get("full_name") or "").strip() or None}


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

    return create_client(url, key)


def _save_session(session):
    """Keep only the Supabase session tokens in Streamlit session state."""
    if session is None:
        return False

    st.session_state["sb_access_token"] = session.access_token
    st.session_state["sb_refresh_token"] = session.refresh_token
    return True



def exchange_auth_code(code):
    """Exchange Supabase email-confirmation PKCE code for a session."""
    client = get_supabase_client()
    response = client.auth.exchange_code_for_session(code)

    session = getattr(response, "session", None)
    user = getattr(response, "user", None)

    if session is None or user is None:
        raise RuntimeError("Email confirmation did not return an authenticated session.")

    _save_session(session)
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
    st.session_state["sb_user"] = _user_dict(user)
    return st.session_state["sb_user"]


def clear_local_session():
    """Clear authentication tokens from the current Streamlit session."""
    st.session_state.pop("sb_access_token", None)
    st.session_state.pop("sb_refresh_token", None)
    st.session_state.pop("sb_user", None)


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


def sign_up(email, password, full_name=""):
    """Register a user. Email confirmation is controlled by Supabase Auth."""
    client = get_supabase_client()
    response = client.auth.sign_up({
        "email": clean_email(email),
        "password": password,
        "options": {
            "data": {"full_name": full_name.strip()} if full_name.strip() else {},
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
    st.session_state["sb_user"] = _user_dict(user)
    return st.session_state["sb_user"]


def restore_session():
    """Restore and refresh a previously authenticated Streamlit session."""
    access_token = st.session_state.get("sb_access_token")
    refresh_token = st.session_state.get("sb_refresh_token")

    if not access_token or not refresh_token:
        return None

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

        user_data = _user_dict(user)
        st.session_state["sb_user"] = user_data
        return user_data

    except Exception:
        clear_local_session()
        return None



def get_current_profile():
    """Fetch the signed-in user's profile using their authenticated session."""
    user = st.session_state.get("sb_user")
    access_token = st.session_state.get("sb_access_token")
    refresh_token = st.session_state.get("sb_refresh_token")

    if not user or not access_token or not refresh_token:
        return None

    client = get_supabase_client()
    client.auth.set_session(access_token, refresh_token)

    response = (
        client.table("profiles")
        .select("id,email,full_name,role")
        .eq("id", user["id"])
        .limit(1)
        .execute()
    )
    rows = response.data or []
    if rows:
        return rows[0]
    # No profile row yet (for example an account made before profiles existed): use the login details.
    return {"id": user["id"], "email": user.get("email"), "full_name": None, "role": None}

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
