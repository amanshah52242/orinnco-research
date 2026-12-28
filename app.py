from pathlib import Path

import streamlit as st

from core.ai_popup import render_ai_button
from core.college_enquiry_popup import render_college_enquiry_button
from core.auth import clear_legacy_login_cookie, restore_session
from core.auth_ui import handle_auth_links, render_password_recovery, show_auth_flash, _complete_pending_college_join
from core.topbar import render_topbar
from core.fx3d import render_dock, render_sound
from core.footer import render_footer
from core.admin_tools import looks_like_admin
from core import billing, remember
from core.notices import render_notices

st.set_page_config(
    page_title="ORINNCO Research | Bioinformatics, Literature & 3D Virtual Lab",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Finish email links (confirm account / reset password).
# Login tokens stay on the server. A browser that chose "Keep me logged in" is signed in again by core/remember.py.
handle_auth_links()
if st.session_state.get("sb_access_token") and not st.session_state.get("sb_user"):
    restore_session()
remember.restore()
_complete_pending_college_join()
clear_legacy_login_cookie()
remember.render_cookie()

home = st.Page("home.py", title="Dashboard", icon=":material/home:", default=True)

def _feature_enabled(key):
    # Feature flags live in app_settings. Default to ON so existing users keep current access.
    return billing._truthy(billing.app_setting(key, "true")) is not False

feature_lab_tools = _feature_enabled("feature_lab_tools")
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
institutional_page = st.Page("institutional.py", title="Institutional Partnership", icon="🏛️", url_path="institutional")
college_page = st.Page("college_portal.py", title="Colleges", icon="🏫", url_path="college")  # old link: opens /institutional
# LOGIN_GATE: before login only the home page (login / sign up), the policies, the plans and the institutional page exist.
# Every tool, Laboratory Tools included, needs an account.
logged_in = bool(st.session_state.get("sb_user"))
if logged_in:
    # Paid on Razorpay but never came back? Ask Razorpay once per sign-in and switch the plan on.
    try:
        if billing.auto_check_pending_payments():
            st.toast("🎉 Your payment is verified and your ORINNCO plan is now active.")
    except Exception:
        pass
    nav_pages = [
        student_hub, idea_page, education, feedback_page, profile_page,
        legal_page, pricing_page, institutional_page, college_page,
    ]
    if feature_lab_tools:
        nav_pages.append(lab_page)
    if looks_like_admin():
        nav_pages.append(admin_page)
    pg = st.navigation(all_pages + nav_pages, position="hidden")
else:
    # Keep the logged-out experience focused on the original login/home screen.
    # Institutional pages remain available after sign-in.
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
    try:  # the buttons side by side
        buttons = st.container(horizontal=True, gap="small", key="orinnco_subbtns")
    except TypeError:  # older Streamlit without horizontal containers
        buttons = st.container(key="orinnco_subbtns")
    with buttons:  # Body Lens is free for everyone, also before sign-in
        from core.body_lens import render_button as render_body_lens_button
        render_body_lens_button()
        if logged_in:
            from core.institution_popup import render_button as render_institutions_button
            render_institutions_button()
    if logged_in:
        with buttons:
            if render_lab_tools_button and feature_lab_tools:
                # after a refresh the open machine comes back (?machine=...); on the full Laboratory Tools page it opens there
                render_lab_tools_button(auto_open=pg.url_path != lab_page.url_path)
            # Practical Exam Prep: viva, timed exam, auto lab record, skill certificate, weak areas
            try:
                from core.exam_prep import render_button as render_exam_prep_button
                render_exam_prep_button()
            except Exception:
                pass
    if logged_in and pg.url_path != home.url_path:
        from core.tool_grid import render_back_to_tools
        render_back_to_tools()
show_auth_flash()
render_password_recovery()
if logged_in:
    render_notices()

render_sound()
render_dock()
if pg.url_path != institutional_page.url_path:  # that page has its own application form
    render_college_enquiry_button()
if logged_in and feature_ai_assistant and billing.is_researcher():
    render_ai_button()
# Footer with legal links. Drawn before the page so it also shows on the login page;
# core/footer.py moves it to the bottom of the screen.
render_footer(legal_page)
try:  # agreement renewal emails: once in 12 hours for the whole server, in the background
    from core.institution import start_reminder_check
    start_reminder_check()
except Exception:
    pass
pg.run()
