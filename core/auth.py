import streamlit as st
from supabase import create_client


def get_supabase_client():
    """Create a Supabase client using Streamlit secrets."""
    url = st.secrets.get("SUPABASE_URL", "")
    key = st.secrets.get("SUPABASE_KEY", "")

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


def clear_local_session():
    """Clear authentication tokens from the current Streamlit session."""
    st.session_state.pop("sb_access_token", None)
    st.session_state.pop("sb_refresh_token", None)
    st.session_state.pop("sb_user", None)


def sign_up(email, password):
    """Register a user. Email confirmation is controlled by Supabase Auth."""
    client = get_supabase_client()
    response = client.auth.sign_up(
        {"email": email.strip(), "password": password}
    )

    session = getattr(response, "session", None)
    user = getattr(response, "user", None)

    if session is not None:
        _save_session(session)
        st.session_state["sb_user"] = {
            "id": user.id,
            "email": user.email,
        } if user else None

    return user, session


def sign_in(email, password):
    """Sign in with Supabase email/password authentication."""
    client = get_supabase_client()
    response = client.auth.sign_in_with_password(
        {"email": email.strip(), "password": password}
    )

    session = getattr(response, "session", None)
    user = getattr(response, "user", None)

    if session is None or user is None:
        raise RuntimeError("Supabase did not return an authenticated session.")

    _save_session(session)
    st.session_state["sb_user"] = {
        "id": user.id,
        "email": user.email,
    }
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

        user_data = {"id": user.id, "email": user.email}
        st.session_state["sb_user"] = user_data
        return user_data

    except Exception:
        clear_local_session()
        return None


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
