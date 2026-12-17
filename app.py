from pathlib import Path

import streamlit as st

from core.topbar import render_topbar

st.set_page_config(
    page_title="ORINNCO Research | Bioinformatics & Scientific Research",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Sidebar me pehla page "app" ki jagah "Menu" naam se dikhega
home = st.Page("home.py", title="Menu", icon=":material/menu:", default=True)
other_pages = [st.Page(str(p)) for p in sorted(Path("pages").glob("*.py"))]
pg = st.navigation([home] + other_pages)

render_topbar(home)
pg.run()
