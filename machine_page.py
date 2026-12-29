"""One lab machine (/machine?machine=<id>): only that machine's 3D model, practical, tests and details."""
import streamlit as st

from core.labdata import BY_ID
from core.labtools_ui import CSS, PARAM, render_machine_page

if not st.session_state.get("sb_user"):
    st.info("Please log in or create a free account to use Virtual Laboratory.")
    st.stop()
name = BY_ID.get(st.query_params.get(PARAM), {}).get("name", "Lab machine")
st.set_page_config(page_title=f"{name} | ORINNCO", page_icon="🔬", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
render_machine_page()
