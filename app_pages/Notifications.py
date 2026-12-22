"""ORINNCO notification inbox: review and dismiss account messages."""
import streamlit as st

from core.auth import get_authenticated_supabase_client
from core.billing import dismiss_notice

st.set_page_config(page_title="Notifications | ORINNCO", page_icon="🔔", layout="wide")

user = st.session_state.get("sb_user")
if not user:
    st.warning("Please sign in to view notifications.")
    st.stop()

st.title("🔔 Notification Inbox")
st.caption("Account updates, plan messages and announcements from ORINNCO.")

try:
    notices = (get_authenticated_supabase_client().table("user_notices")
               .select("id,kind,message,created_at,dismissed_at")
               .order("created_at", desc=True).limit(100).execute().data) or []
except Exception:
    notices = []
    st.error("Notifications could not be loaded. Please refresh and try again.")

unread = [n for n in notices if not n.get("dismissed_at")]
a, b = st.columns(2)
a.metric("All notifications", len(notices))
b.metric("Unread", len(unread))

if not notices:
    st.info("You are all caught up. New ORINNCO messages will appear here.")
else:
    for notice in notices:
        is_read = bool(notice.get("dismissed_at"))
        icon = {"gift": "🎁", "upgrade": "⭐", "info": "📣"}.get(notice.get("kind"), "🔔")
        with st.container(border=True):
            head, action = st.columns([5, 1])
            head.markdown(f"**{icon} {'Read' if is_read else 'New'} · {notice.get('created_at', '')[:16].replace('T', ' ')}**")
            head.write(notice.get("message") or "")
            if not is_read and action.button("Mark read", key=f"notice_read_{notice['id']}"):
                dismiss_notice(notice["id"])
                st.rerun()

if unread and st.button("✓ Mark all as read", type="primary"):
    try:
        client = get_authenticated_supabase_client()
        for notice in unread:
            dismiss_notice(notice["id"])
        st.success("All notifications marked as read.")
        st.rerun()
    except Exception:
        st.error("Could not update all notifications. Please try again.")

st.page_link("home.py", label="← Back to dashboard")
