import streamlit as st

from core.labtools_ui import CSS, render_body

st.markdown(CSS, unsafe_allow_html=True)
st.title("🧪 Laboratory Tools")
render_body("labpage")
