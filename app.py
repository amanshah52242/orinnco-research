from pathlib import Path

import streamlit as st

from core.ai_popup import render_ai_button
from core.topbar import render_topbar

st.set_page_config(
    page_title="ORINNCO Research | Bioinformatics & Scientific Research",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

home = st.Page("home.py", title="Dashboard", icon=":material/home:", default=True)
other_pages = [st.Page(str(p)) for p in sorted(Path("app_pages").glob("*.py"))]
all_pages = [home] + other_pages

# Sidebar me pages ki list nahi dikhegi. Login ke baad upar "Menu" button se sab milega.
pg = st.navigation(all_pages, position="hidden")

render_topbar(home, all_pages)
render_ai_button()
pg.run()
