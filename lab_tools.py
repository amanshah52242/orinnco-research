import streamlit as st

from core.labtools_ui import CSS, render_body

if not st.session_state.get("sb_user"):
    st.info("Please log in or create a free account to use Laboratory Tools.")
    st.stop()

st.markdown(CSS, unsafe_allow_html=True)
st.title("🧪 Laboratory Tools")
render_body("labpage")
