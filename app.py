from pathlib import Path

import streamlit as st

from core.ai_popup import render_ai_button
from core.college_enquiry_popup import render_college_enquiry_button
from core.auth import clear_legacy_login_cookie, restore_session
from core.auth_ui import handle_auth_links, render_password_recovery, show_auth_flash, _complete_pending_college_join
from core.topbar import render_topbar
from core.fx3d import render_dock, render_sound
from core.footer import render_footer, render_feature_shortcuts
from core.admin_tools import looks_like_admin
from core import billing, landing, prefetch, remember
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
prefetch.load()
_complete_pending_college_join()
# FIXED_PLACES: things that are drawn only sometimes get a container of their own. Without it everything below moves up
# or down one place on the next click, and the browser builds the page again (a half-typed password was lost that way).
keep_place = st.container()   # filled after st.navigation, see KEEP_AFTER_NAVIGATION
with st.container():
    clear_legacy_login_cookie()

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
lab_page = st.Page("lab_tools.py", title="Virtual Laboratory", icon="🔬", url_path="lab-tools")
machine_page = st.Page("machine_page.py", title="Lab machine", icon="🔬", url_path="machine")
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
        nav_pages += [lab_page, machine_page]
    if looks_like_admin():
        nav_pages.append(admin_page)
    pg = st.navigation(all_pages + nav_pages, position="hidden")
else:
    # The institutional page must open without an account: colleges apply there, and agreement, payment and
    # join links in ORINNCO's emails lead there.
    # Every other address shows the login form in its place, and the page itself opens right after signing in.
    def _login_first():
        from core.auth_ui import render_auth_page
        from core.catalog import tool_count
        render_auth_page(tool_count())

    locked = other_pages + [student_hub, idea_page, education, feedback_page, profile_page, lab_page, machine_page, admin_page]
    pg = st.navigation([home, legal_page, pricing_page, institutional_page, college_page]
                       + [st.Page(_login_first, title="Sign in", url_path=p.url_path) for p in locked], position="hidden")

# KEEP_AFTER_NAVIGATION: the browser answers at once and starts the app again. If that happens before st.navigation has
# told the browser which page this is, the address is lost and every direct link opens the home page (seen on the live server).
with keep_place:
    remember.render_browser()

if remember.waiting():   # a new visit: ask the browser first, so nobody who stays signed in sees the login form.
    remember.render_wait()   # After st.navigation: before it, the address of the page would be lost.
    st.stop()

# LANDING: people of a college start on their own dashboard after signing in (core/landing.py).
if logged_in:
    try:
        from core.college_ui import role as _landing_role
        _college_role = _landing_role()
    except Exception:
        _college_role = None
else:
    _college_role = None
if landing.wanted(pg.url_path == home.url_path, _college_role) and pg.url_path != institutional_page.url_path:
    st.switch_page(institutional_page)

render_topbar()

# Keep feature shortcuts directly below the header on the main interface.
if logged_in:
    render_feature_shortcuts(logged_in=True)
else:
    # Public login screen shows only Human Anatomy Explorer below the header.
    render_feature_shortcuts(logged_in=False)

with st.container():
    show_auth_flash()
with st.container():
    render_password_recovery()
with st.container():
    if logged_in:
        render_notices()

render_sound()
render_dock()
# Individual accounts and college students do not see institutional sales/enquiry UI.
try:
    from core.college_ui import role as college_access_role
    _college_role_for_enquiry = college_access_role() if logged_in else None
except Exception:
    _college_role_for_enquiry = None
if pg.url_path != institutional_page.url_path and (not logged_in or _college_role_for_enquiry in ("owner", "admin")):
    render_college_enquiry_button()
if logged_in and feature_ai_assistant and billing.is_researcher():
    render_ai_button()
# Footer with legal links. Drawn before the page so it also shows on the login page;
# core/footer.py moves it to the bottom of the screen.
render_footer(legal_page)
try:  # agreement payments and reminders: once an hour for the whole server, in the background
    from core.institution import start_reminder_check
    start_reminder_check()
except Exception:
    pass
pg.run()
