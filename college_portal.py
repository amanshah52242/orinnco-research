"""Old address /college: everything for colleges is on the Institutional page now (/institutional)."""
import streamlit as st

st.switch_page("institutional.py", query_params=dict(st.query_params))
