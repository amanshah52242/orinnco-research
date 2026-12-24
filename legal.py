import streamlit as st

from core.legal_text import CONTENT, DOCS

st.title("⚖️ Legal & Policies")
choice = st.radio("Document", DOCS, horizontal=True, key="legal_doc", label_visibility="collapsed")
st.header(choice)
st.markdown(CONTENT[choice])
