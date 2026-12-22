"""ORINNCO Support Center: submit requests and track their resolution."""
import datetime as dt

import streamlit as st

from core.auth import get_authenticated_supabase_client

st.set_page_config(page_title="Support Center | ORINNCO", page_icon="🛟", layout="wide")

user = st.session_state.get("sb_user")
if not user:
    st.warning("Please sign in to access support.")
    st.stop()

st.title("🛟 ORINNCO Support Center")
st.caption("Raise a support request and track replies from the ORINNCO team.")

with st.container(border=True):
    st.subheader("Create a support ticket")
    with st.form("support_ticket_form", clear_on_submit=True):
        category = st.selectbox("What do you need help with?", [
            "Account & login", "Credits & plans", "Payment", "Research tools",
            "College portal", "Bug / technical issue", "Other",
        ])
        subject = st.text_input("Subject", max_chars=120, placeholder="Briefly describe the issue")
        message = st.text_area("Describe the issue", max_chars=4000, height=150,
                               placeholder="Tell us what happened, which page or tool you were using, and what you expected.")
        submitted = st.form_submit_button("📨 Submit ticket", type="primary", width="stretch")

    if submitted:
        if len(subject.strip()) < 5:
            st.warning("Please enter a subject with at least 5 characters.")
        elif len(message.strip()) < 15:
            st.warning("Please describe the issue in at least 15 characters.")
        else:
            try:
                get_authenticated_supabase_client().table("support_tickets").insert({
                    "user_id": user["id"],
                    "email": user.get("email"),
                    "category": category,
                    "subject": subject.strip(),
                    "message": message.strip(),
                }).execute()
                st.success("Your ticket has been submitted. You can track its status below.")
                st.rerun()
            except Exception:
                st.error("Ticket could not be submitted. Please try again later.")

st.divider()
st.subheader("My support tickets")
try:
    tickets = (get_authenticated_supabase_client().table("support_tickets")
               .select("id,category,subject,message,status,admin_response,created_at,updated_at")
               .eq("user_id", user["id"]).order("created_at", desc=True).limit(100).execute().data) or []
except Exception:
    tickets = []
    st.error("Support tickets could not be loaded. If this is the first setup, run the Support Center SQL migration in Supabase.")

if not tickets:
    st.info("You have not submitted any support tickets yet.")
else:
    open_count = sum(1 for ticket in tickets if ticket.get("status") not in ("Resolved", "Closed"))
    a, b = st.columns(2)
    a.metric("Total tickets", len(tickets))
    b.metric("Awaiting resolution", open_count)
    for ticket in tickets:
        created = ticket.get("created_at") or ""
        title = f"{ticket.get('status', 'Open')} · {ticket.get('subject', 'Support request')}"
        with st.expander(title):
            st.caption(f"{ticket.get('category', 'General')} · Submitted: {created[:16].replace('T', ' ')}")
            st.markdown("**Your message**")
            st.write(ticket.get("message") or "")
            if ticket.get("admin_response"):
                st.markdown("**ORINNCO team response**")
                st.info(ticket["admin_response"])
            else:
                st.caption("The ORINNCO team has not replied yet.")

st.divider()
left, right = st.columns(2)
with left:
    st.page_link("feedback.py", label="💬 Share product feedback", width="stretch")
with right:
    st.page_link("home.py", label="← Back to dashboard", width="stretch")
