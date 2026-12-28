import streamlit as st

from core.labtools_ui import CSS, render_body

if not st.session_state.get("sb_user"):
    st.info("Please log in or create a free account to use Virtual Laboratory.")
    st.stop()

st.markdown(CSS, unsafe_allow_html=True)
st.title("🔬 Virtual Laboratory")
render_body("labpage")
