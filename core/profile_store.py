import time

import streamlit as st

from core.auth import get_authenticated_supabase_client

AVATAR_BUCKET = "avatars"
AVATAR_FILE = "avatar"
URL_LIFETIME = 3600  # seconds


def _avatar_path(user_id):
    return f"{user_id}/{AVATAR_FILE}"


def get_avatar_url(force=False):
    """Signed URL of the signed-in user's photo, or None. Cached for ~50 minutes."""
    user = st.session_state.get("sb_user")
    if not user:
        return None
    cached = st.session_state.get("avatar_cache")
    if cached and not force and cached["user"] == user["id"] and time.time() < cached["expires"]:
        return cached["url"]

    url = None
    try:
        bucket = get_authenticated_supabase_client().storage.from_(AVATAR_BUCKET)
        files = bucket.list(user["id"]) or []
        if any(f.get("name") == AVATAR_FILE for f in files):
            signed = bucket.create_signed_url(_avatar_path(user["id"]), URL_LIFETIME)
            url = signed.get("signedURL") or signed.get("signedUrl")
    except Exception:
        url = None

    st.session_state["avatar_cache"] = {
        "user": user["id"], "url": url, "expires": time.time() + URL_LIFETIME - 600,
    }
    return url


def upload_avatar(data, content_type):
    user = st.session_state["sb_user"]
    bucket = get_authenticated_supabase_client().storage.from_(AVATAR_BUCKET)
    bucket.upload(
        _avatar_path(user["id"]),
        data,
        {"content-type": content_type, "upsert": "true", "cache-control": "60"},
    )
    st.session_state.pop("avatar_cache", None)


def remove_avatar():
    user = st.session_state["sb_user"]
    get_authenticated_supabase_client().storage.from_(AVATAR_BUCKET).remove([_avatar_path(user["id"])])
    st.session_state.pop("avatar_cache", None)
