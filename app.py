from pathlib import Path

import streamlit as st

from core.ai_popup import render_ai_button
from core.topbar import render_topbar
from core.fx3d import render_dock, render_sound
from core.footer import render_footer
from core.admin_tools import looks_like_admin

st.set_page_config(
    page_title="ORINNCO Research | Bioinformatics & Scientific Research",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

home = st.Page("home.py", title="Dashboard", icon=":material/home:", default=True)
other_pages = [st.Page(str(p)) for p in sorted(Path("app_pages").glob("*.py"))]
all_pages = [home] + other_pages

# Pages are not listed in the sidebar. After login, everything is in the "Menu" button at the top.
student_hub = st.Page("student_hub.py", title="Student Learning Hub", icon="🎓")
idea_page = st.Page("idea_submission.py", title="Submit Your Idea", icon="💡")
education = st.Page("education_hub.py", title="Education Hub", icon="📚")
profile_page = st.Page("profile_page.py", title="My Profile", icon="👤", url_path="profile")
legal_page = st.Page("legal.py", title="Legal & Policies", icon="⚖️", url_path="legal")
pricing_page = st.Page("pricing.py", title="Pricing", icon="💎", url_path="pricing")
admin_page = st.Page("admin.py", title="Admin", icon="🛠️", url_path="admin")
lab_page = st.Page("lab_tools.py", title="Laboratory Tools", icon="🧪", url_path="lab-tools")
# LOGIN_GATE: before login only the home page (with the login form) exists
logged_in = bool(st.session_state.get("sb_user"))
if logged_in:
    pg = st.navigation(all_pages + [student_hub, idea_page, education, profile_page, legal_page, pricing_page, lab_page] + ([admin_page] if looks_like_admin() else []), position="hidden")
else:
    pg = st.navigation([home, legal_page, pricing_page, lab_page], position="hidden")

render_topbar(home, all_pages, education, idea_page, profile_page)
# Laboratory Tools popup button, right under the header (all users).
try:
    from core.lab_tools import render_lab_tools_button
    with st.container(key="orinnco_subbar"):
        render_lab_tools_button()
except ImportError:
    pass
render_sound()
render_dock()
if logged_in:
    render_ai_button()
# Footer with legal links. Drawn before the page so it also shows on the login page;
# CSS in core/footer.py moves it to the bottom of the screen.
render_footer(legal_page)
pg.run()
