"""ORINNCO feedback page: collect and securely store user feedback."""
import streamlit as st
from core.auth import get_authenticated_supabase_client

st.set_page_config(page_title="Share Feedback | ORINNCO", page_icon="💬", layout="wide")

user = st.session_state.get("sb_user")
if not user:
    st.title("💬 Share feedback")
    st.warning("Please sign in to submit feedback.")
    if st.button("Go to Dashboard"):
        st.switch_page("home.py")
    st.stop()

st.markdown("""
<style>
.stApp {background: radial-gradient(circle at 10% 10%,#182b55 0%,transparent 35%),radial-gradient(circle at 90% 20%,#302052 0%,transparent 35%),linear-gradient(135deg,#080d20,#101a35,#17102e);}
.feedback-card {padding:24px;border:1px solid #394e7b;border-radius:18px;background:linear-gradient(135deg,rgba(23,39,71,.92),rgba(36,28,67,.92));margin-bottom:18px;}
</style>
""", unsafe_allow_html=True)

st.title("💬 Share your feedback")
st.caption("Your feedback helps us improve ORINNCO Research.")
st.markdown('<div class="feedback-card"><h3>We are listening.</h3><p>Report a problem, suggest a feature, or tell us about your experience.</p></div>', unsafe_allow_html=True)

with st.form("orinnco_feedback_form", clear_on_submit=True):
    category = st.selectbox("Feedback type", ["General feedback", "Bug report", "Feature request", "Content suggestion", "Other"])
    message = st.text_area("Your feedback", placeholder="Write your feedback here...", height=180, max_chars=5000)
    submitted = st.form_submit_button("📨 Submit feedback", type="primary", use_container_width=True)

if submitted:
    if len(message.strip()) < 3:
        st.warning("Please write at least 3 characters.")
    else:
        try:
            get_authenticated_supabase_client().table("user_feedback").insert({
                "user_id": user["id"],
                "email": user.get("email"),
                "category": category,
                "message": message.strip(),
            }).execute()
            st.success("Thank you! Your feedback has been submitted to the ORINNCO team.")
            st.balloons()
        except Exception as exc:
            st.error("Feedback could not be submitted. Please try again in a moment.")
            st.caption(f"Technical detail: {str(exc)[:350]}")\n            st.info("If the detail says that user_feedback does not exist, run the SQL migration linked in the setup instructions in Supabase → SQL Editor.")

if st.button("← Back to ORINNCO"):
    st.switch_page("home.py")
