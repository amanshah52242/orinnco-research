import html

import streamlit as st

from core.auth import get_authenticated_supabase_client, get_current_profile, sign_in
from core.profile_store import get_avatar_url, remove_avatar, upload_avatar

MAX_PHOTO_MB = 2

user = st.session_state.get("sb_user")
if not user:
    st.title("👤 My Profile")
    st.info("Please log in (top right) to see your profile.")
    st.stop()

try:
    profile = get_current_profile() or {}
except Exception:
    profile = {}

email = user.get("email", "")
name = profile.get("full_name") or email.split("@")[0]
avatar_url = get_avatar_url()

# ---------- Profile header ----------
photo_col, info_col = st.columns([1, 4], vertical_alignment="center")
with photo_col:
    if avatar_url:
        st.markdown(
            f'<img src="{html.escape(avatar_url, quote=True)}" '
            'style="width:120px;height:120px;border-radius:50%;object-fit:cover;'
            'border:3px solid #7dd3fc;">',
            unsafe_allow_html=True,
        )
    else:
        initial = html.escape((email[:1] or "?").upper())
        st.markdown(
            '<div style="width:120px;height:120px;border-radius:50%;display:flex;'
            'align-items:center;justify-content:center;font-size:52px;font-weight:800;'
            'color:#fff;background:linear-gradient(135deg,#1769aa,#7045b5);">'
            f"{initial}</div>",
            unsafe_allow_html=True,
        )
with info_col:
    st.title(name)
    st.caption(email)
    if profile.get("role"):
        st.caption(f"Role: {profile['role']}")

photo_tab, password_tab, history_tab = st.tabs(["🖼️ Profile photo", "🔒 Change password", "🕘 My activity"])

# ---------- Photo ----------
with photo_tab:
    uploaded = st.file_uploader(
        f"Upload a photo (PNG, JPG or WEBP, up to {MAX_PHOTO_MB} MB)",
        type=["png", "jpg", "jpeg", "webp"],
    )
    c1, c2 = st.columns(2)
    if c1.button("Save photo", type="primary", disabled=uploaded is None):
        data = uploaded.getvalue()
        if len(data) > MAX_PHOTO_MB * 1024 * 1024:
            st.warning(f"Please choose a photo smaller than {MAX_PHOTO_MB} MB.")
        else:
            try:
                upload_avatar(data, uploaded.type or "image/png")
                st.success("Photo saved.")
                st.rerun()
            except Exception:
                st.error("The photo could not be saved right now. Please try again later.")
    if avatar_url and c2.button("Remove photo"):
        try:
            remove_avatar()
            st.rerun()
        except Exception:
            st.error("The photo could not be removed right now. Please try again later.")

# ---------- Password ----------
with password_tab:
    with st.form("change_password", clear_on_submit=True):
        current = st.text_input("Current password", type="password")
        new = st.text_input("New password", type="password")
        confirm = st.text_input("Confirm new password", type="password")
        change = st.form_submit_button("Change password", type="primary")
    if change:
        if not current or not new:
            st.warning("Please fill in all the fields.")
        elif len(new) < 8:
            st.warning("Use a new password with at least 8 characters.")
        elif new != confirm:
            st.warning("The new passwords do not match.")
        elif new == current:
            st.warning("The new password must be different from the current one.")
        else:
            try:
                sign_in(email, current)  # checks the current password
            except Exception:
                st.error("Your current password is not correct.")
            else:
                try:
                    get_authenticated_supabase_client().auth.update_user({"password": new})
                    st.success("Your password has been changed.")
                except Exception:
                    st.error("The password could not be changed right now. Please try again later.")

# ---------- Activity history ----------
SOURCES = [
    # (table, columns, date column, icon, label, text builder)
    ("research_projects", "project_name,research_field,status,created_at", "created_at", "📁", "Project",
     lambda r: f"Created project “{r.get('project_name')}” ({r.get('research_field') or 'no field'}) · {r.get('status')}"),
    ("research_notes", "title,created_at", "created_at", "📝", "Note",
     lambda r: f"Wrote research note “{r.get('title')}”"),
    ("blast_results", "title,accession,program,identity,saved_at", "saved_at", "🧬", "BLAST",
     lambda r: f"Saved {r.get('program') or 'BLAST'} hit {r.get('accession') or ''}: {r.get('title') or ''}"),
    ("idea_submissions", "title,status,created_at", "created_at", "💡", "Idea",
     lambda r: f"Submitted idea “{r.get('title')}” · {r.get('status')}"),
]

with history_tab:
    events, failed = [], []
    try:
        client = get_authenticated_supabase_client()
    except Exception:
        client = None
        st.error("Your activity could not be loaded right now. Please log in again.")

    if client:
        for table, columns, date_col, icon, label, text in SOURCES:
            try:
                rows = (
                    client.table(table).select(columns).eq("user_id", user["id"])
                    .order(date_col, desc=True).limit(200).execute()
                ).data or []
            except Exception:
                failed.append(label)
                continue
            for row in rows:
                events.append((str(row.get(date_col) or ""), icon, label, text(row)))

        counts = {src[4]: sum(1 for e in events if e[2] == src[4]) for src in SOURCES}
        cols = st.columns(len(counts))
        for col, (label, count) in zip(cols, counts.items()):
            col.metric(label + "s", count)

        shown = st.multiselect("Show", list(counts), default=list(counts))
        events.sort(key=lambda e: e[0], reverse=True)
        visible = [e for e in events if e[2] in shown]
        if not visible:
            st.info("No activity yet. Create a project, save BLAST results or submit an idea and it will appear here.")
        for when, icon, label, text in visible:
            with st.container(border=True):
                st.markdown(f"**{icon} {label}** · {html.escape(when[:16].replace('T', ' '))}")
                st.write(text)
        if failed:
            st.caption("Some activity could not be loaded: " + ", ".join(failed))
