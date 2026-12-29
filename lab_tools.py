"""Virtual Laboratory (/lab-tools): every machine, by category. Each one opens on its own page."""
import streamlit as st

from core.labdata import BY_ID, MACHINES
from core.labtools_ui import CSS, PARAM, open_machine, render_catalog

if not st.session_state.get("sb_user"):
    st.info("Please log in or create a free account to use Virtual Laboratory.")
    st.stop()
# An old link (/lab-tools?machine=...) opens that machine, but only as the first page of a visit: the browser's
# Back button also returns here with ?machine= in the address, and must show the list.
first = not st.session_state.get("_lab_seen")
st.session_state["_lab_seen"] = True
if first and st.query_params.get(PARAM) in BY_ID:
    open_machine(st.query_params[PARAM])

st.markdown(CSS, unsafe_allow_html=True)
st.markdown(f'''<div class="lab-hero"><div class="k">VIRTUAL LABORATORY</div><h1>🔬 All lab machines</h1>
<p>{len(MACHINES)} machines and instruments. Open one to see it in 3D, practise its steps, run a test and save the result.</p></div>''',
            unsafe_allow_html=True)
render_catalog()
