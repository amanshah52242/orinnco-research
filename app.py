from pathlib import Path

import streamlit as st

from core.ai_popup import render_ai_button
from core.auth import restore_from_cookie, restore_session, write_login_cookie
from core.auth_ui import handle_auth_links, render_password_recovery, show_auth_flash
from core.topbar import render_topbar
from core.fx3d import render_dock, render_sound
from core.footer import render_footer
from core.admin_tools import looks_like_admin
from core import billing
from core.notices import render_notices

st.set_page_config(
    page_title="ORINNCO Research | Bioinformatics, Literature & 3D Virtual Lab",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Finish email links (confirm account / reset password) and restore a saved login.
handle_auth_links()
if st.session_state.get("sb_access_token") and not st.session_state.get("sb_user"):
    restore_session()
# A browser refresh starts a new session: sign back in from the saved login cookie, so the user
# stays on the same page instead of going back to the login page.
restore_from_cookie()
write_login_cookie()

home = st.Page("home.py", title="Dashboard", icon=":material/home:", default=True)

def _feature_enabled(key):
    # Feature flags live in app_settings. Default to ON so existing users keep current access.
    return billing._truthy(billing.app_setting(key, "true")) is not False

feature_lab_tools = _feature_enabled("feature_lab_tools")
feature_college_portal = _feature_enabled("feature_college_portal")
feature_ai_assistant = _feature_enabled("feature_ai_assistant")

other_pages = [st.Page(str(p)) for p in sorted(Path("app_pages").glob("*.py"))]
all_pages = [home] + other_pages

student_hub = st.Page("student_hub.py", title="Student Learning Hub", icon="🎓")
idea_page = st.Page("idea_submission.py", title="Submit Your Idea", icon="💡")
education = st.Page("education_hub.py", title="Education Hub", icon="📚")
feedback_page = st.Page("feedback.py", title="Share Feedback", icon="💬", url_path="feedback")
profile_page = st.Page("profile_page.py", title="My Profile", icon="👤", url_path="profile")
legal_page = st.Page("legal.py", title="Legal & Policies", icon="⚖️", url_path="legal")
pricing_page = st.Page("pricing.py", title="Pricing", icon="💎", url_path="pricing")
admin_page = st.Page("admin.py", title="Admin", icon="🛠️", url_path="admin")
lab_page = st.Page("lab_tools.py", title="Laboratory Tools", icon="🧪", url_path="lab-tools")
college_page = st.Page("college_portal.py", title="College portal", icon="🏫", url_path="college")
# LOGIN_GATE: before login only the home page (login / sign up), the policies and the plans exist.
# Every tool, Laboratory Tools included, needs an account.
logged_in = bool(st.session_state.get("sb_user"))
if logged_in:
    nav_pages = [
        student_hub, idea_page, education, feedback_page, profile_page,
        legal_page, pricing_page,
    ]
    if feature_lab_tools:
        nav_pages.append(lab_page)
    if feature_college_portal:
        nav_pages.append(college_page)
    if looks_like_admin():
        nav_pages.append(admin_page)
    pg = st.navigation(all_pages + nav_pages, position="hidden")
else:
    pg = st.navigation([home, legal_page, pricing_page], position="hidden")

render_topbar()

# Keep the two quick-access tools visually centered as one group below the search/header.
st.markdown("""
<style>
.st-key-orinnco_subbar {
    width: 100% !important;
}
.st-key-orinnco_subbtns {
    display: flex !important;
    flex-direction: row !important;
    justify-content: center !important;
    align-items: center !important;
    flex-wrap: wrap !important;
    gap: 12px !important;
    width: 100% !important;
    margin-left: auto !important;
    margin-right: auto !important;
}
.st-key-orinnco_subbtns > div {
    flex: 0 0 250px !important;
    width: 250px !important;
    min-width: 250px !important;
    max-width: 250px !important;
}
</style>
""", unsafe_allow_html=True)

# Slot right under the header: Laboratory Tools button (signed-in users only) and messages for the user
with st.container(key="orinnco_subbar"):
    try:
        from core.lab_tools import render_lab_tools_button
    except ImportError:
        render_lab_tools_button = None
    if logged_in:
        try:  # the two buttons side by side
            buttons = st.container(horizontal=True, gap="small", key="orinnco_subbtns")
        except TypeError:  # older Streamlit without horizontal containers
            buttons = st.container(key="orinnco_subbtns")
        with buttons:
            if render_lab_tools_button and feature_lab_tools:
                # after a refresh the open machine comes back (?machine=...); on the full Laboratory Tools page it opens there
                render_lab_tools_button(auto_open=pg.url_path != lab_page.url_path)
            # College portal: college admins see their students' activity and give homework / classwork
            if feature_college_portal:
                from core.college_ui import render_portal_button
                render_portal_button(college_page)
    if logged_in and pg.url_path != home.url_path:
        from core.tool_grid import render_back_to_tools
        render_back_to_tools()
show_auth_flash()
render_password_recovery()
if logged_in:
    render_notices()

render_sound()
render_dock()
if logged_in and feature_ai_assistant:
    render_ai_button()
# Footer with legal links. Drawn before the page so it also shows on the login page;
# core/footer.py moves it to the bottom of the screen.
render_footer(legal_page)
pg.run()
write_login_cookie()  # new tokens from this run (a token refresh or a sign in) go into the cookie
