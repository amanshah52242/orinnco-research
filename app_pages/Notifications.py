"""ORINNCO notification centre for account and institutional updates."""
import streamlit as st

from core.auth import get_authenticated_supabase_client
from core.billing import dismiss_notice
from core import college as C

st.set_page_config(page_title="Notifications | ORINNCO", page_icon="🔔", layout="wide")

user = st.session_state.get("sb_user")
if not user:
    st.warning("Please sign in to view notifications.")
    st.stop()

uid = user.get("id")
st.title("🔔 Notification Centre")
st.caption("Your ORINNCO account updates, college assignments, submissions and feedback.")

try:
    account_notices = (get_authenticated_supabase_client().table("user_notices")
                       .select("id,kind,message,created_at,dismissed_at")
                       .order("created_at", desc=True).limit(100).execute().data) or []
except Exception:
    account_notices = []
    st.warning("Some account notifications could not be loaded.")

college_notices = C.list_notifications(uid, limit=100) if uid else []
unread_account = [n for n in account_notices if not n.get("dismissed_at")]
unread_college = [n for n in college_notices if not n.get("read_at")]
all_count = len(account_notices) + len(college_notices)
unread_count = len(unread_account) + len(unread_college)

m1, m2, m3 = st.columns(3)
m1.metric("All notifications", all_count)
m2.metric("Unread", unread_count)
m3.metric("College updates", len(college_notices))

if unread_count and st.button("✓ Mark all as read", type="primary", key="notifications_mark_all"):
    try:
        for item in unread_account:
            dismiss_notice(item["id"])
        if uid:
            C.mark_all_notifications_read(uid)
        st.rerun()
    except Exception:
        st.error("Could not mark all notifications as read. Please try again.")

if not all_count:
    st.info("You are all caught up. New ORINNCO updates will appear here.")
else:
    st.markdown("### Recent updates")
    combined = []
    for item in account_notices:
        combined.append(("account", item))
    for item in college_notices:
        combined.append(("college", item))
    combined.sort(key=lambda pair: str(pair[1].get("created_at") or ""), reverse=True)

    for source, item in combined:
        is_read = bool(item.get("dismissed_at")) if source == "account" else bool(item.get("read_at"))
        if source == "account":
            icon = {"gift": "🎁", "upgrade": "⭐", "info": "📣"}.get(item.get("kind"), "🔔")
            title = {"gift": "ORINNCO reward", "upgrade": "Plan update", "info": "ORINNCO announcement"}.get(item.get("kind"), "Account notification")
            message = item.get("message") or ""
        else:
            icon = "🏛️" if item.get("kind") == "assignment" else "📚"
            title = item.get("title") or "College notification"
            message = item.get("message") or ""

        with st.container(border=True):
            left, right = st.columns([6, 1])
            left.markdown(f"**{icon} {title}**")
            left.write(message)
            left.caption(f"{'Read' if is_read else '🔴 Unread'} · {str(item.get('created_at') or '')[:16].replace('T', ' ')}")
            if not is_read and right.button("Mark read", key=f"notification_read_{source}_{item['id']}"):
                if source == "account":
                    dismiss_notice(item["id"])
                elif uid:
                    C.mark_notification_read(item["id"], uid)
                st.rerun()

st.page_link("home.py", label="← Back to dashboard")
