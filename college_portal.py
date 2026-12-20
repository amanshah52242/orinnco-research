import streamlit as st

from core.college_ui import render_page

if not st.session_state.get("sb_user"):
    st.info("Please log in or create a free account to use the College portal.")
    st.stop()

render_page()
