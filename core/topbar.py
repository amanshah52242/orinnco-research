from core.fx3d import apply_fx_css, sound_toggle_button
import streamlit as st

from core.profile_store import get_avatar_url
from core.auth import sign_in, sign_out, sign_up

TOPBAR_CSS = """
<style>
/* Hide Streamlit's default toolbar (Share, star, edit, GitHub, menu) */
[data-testid="stToolbarActions"],
[data-testid="stMainMenu"],
[data-testid="stAppDeployButton"],
[data-testid="stStatusWidget"] { display: none !important; }
header[data-testid="stHeader"] { background: transparent !important; pointer-events: none; }
header[data-testid="stHeader"] * { pointer-events: none; }
header[data-testid="stHeader"] [data-testid="stExpandSidebarButton"],
header[data-testid="stHeader"] [data-testid="stExpandSidebarButton"] * { pointer-events: auto; color: #fff; }

/* ORINNCO top bar */
.st-key-orinnco_topbar {
    position: fixed; top: 0; left: 0; right: 0;
    height: 60px; z-index: 999989;
    padding: 0 24px;
    background: #14161c;
    border-bottom: 1px solid rgba(255,255,255,0.08);
}
.st-key-orinnco_topbar > div { width: auto !important; }
.orinnco-brand {
    position: fixed; top: 0; left: 50%; transform: translateX(-50%);
    height: 60px; line-height: 60px; margin: 0;
    font-weight: 800; letter-spacing: 6px; font-size: 22px;
    color: #7dd3fc; z-index: 999989; pointer-events: none;
}
/* Old sidebar hidden: all options are now in the Menu panel */
[data-testid="stSidebar"],
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"] { display: none !important; }

/* Show the Menu panel as a left-side drawer */
[role="dialog"]:has(.st-key-orinnco_menu_panel) {
    position: fixed !important; left: 0 !important; top: 0 !important;
    margin: 0 !important; height: 100vh !important; max-height: 100vh !important;
    width: 340px !important; max-width: 90vw !important;
    border-radius: 0 16px 16px 0 !important;
    background: #0f1424 !important; overflow-y: auto !important;
}
[role="dialog"]:has(.st-key-orinnco_menu_panel) h2,
[role="dialog"]:has(.st-key-orinnco_menu_panel) [data-testid="stCaptionContainer"] {
    color: #7dd3fc !important; letter-spacing: 2px;
}
.st-key-orinnco_menu_panel button { justify-content: flex-start !important; padding: 6px 14px !important; }

.st-key-orinnco_menu {
    position: fixed; top: 10px; left: 20px;
    width: auto !important; z-index: 1000000;
}
.st-key-orinnco_menu button {
    color: #ffffff !important; background: transparent !important;
    border: 1px solid rgba(255,255,255,0.35) !important;
}
[data-testid="stPopoverBody"] { background: #14161c !important; border: 1px solid #2b3550 !important; }
[data-testid="stPopoverBody"] [data-testid="stCaptionContainer"] { color: #7dd3fc !important; font-weight: 700; letter-spacing: 2px; }
[data-testid="stPopoverBody"] [data-testid="stPageLink"] p { color: #e2e8ff !important; }
[data-testid="stPopoverBody"] [class*="st-key-menu_"] button { width: 100%; justify-content: flex-start; padding: 6px 12px !important; }
.st-key-orinnco_topbar p.orinnco-email { margin: 0; color: #a9b9dd; font-size: 14px; }
/* Keep page content from hiding under the bar */
.block-container { padding-top: 80px !important; }
.st-key-topbar_idea button,
.st-key-topbar_student_hub button {
    color: #ffffff !important; background: transparent !important;
    border: 1px solid rgba(255,255,255,0.35) !important;
}
.st-key-topbar_profile button {
    width: 40px !important; height: 40px !important; min-height: 40px !important;
    padding: 0 !important; border-radius: 50% !important;
    border: 2px solid #7dd3fc !important; color: #ffffff !important; font-weight: 800 !important;
    background: linear-gradient(135deg, #1769aa, #7045b5) !important;
}
.st-key-topbar_pricing button { color: #fbbf24 !important; background: transparent !important; border: 1px solid rgba(251,191,36,0.6) !important; }
/* MOBILE_LAYOUT: on phones the bar gets two rows (Menu row on top, account buttons below) */
@media (max-width: 760px) {
    .orinnco-brand { display: none !important; }
    .st-key-orinnco_topbar {
        height: 108px !important; padding: 0 8px 8px 8px !important;
        align-items: flex-end !important; justify-content: flex-start !important;
        flex-wrap: nowrap !important; overflow-x: auto !important; gap: 4px !important;
    }
    .st-key-orinnco_menu { top: 8px !important; left: 8px !important; }
    .st-key-orinnco_topbar p.orinnco-email { display: none !important; }
    .st-key-orinnco_topbar button, .st-key-orinnco_menu button {
        padding: 3px 7px !important; min-height: 32px !important; font-size: 12.5px !important; white-space: nowrap !important;
    }
    .st-key-topbar_sound { display: none !important; }
    .st-key-topbar_logout { position: fixed !important; top: 8px !important; right: 8px !important; z-index: 1000000 !important; }
    .st-key-topbar_profile button { width: 34px !important; height: 34px !important; min-height: 34px !important; }
    .block-container { padding-top: 124px !important; padding-left: 12px !important; padding-right: 12px !important; }
}
</style>
"""


@st.dialog("ORINNCO Research Login")
def login_dialog():
    """Login / Create account popup (Supabase)."""
    login_tab, signup_tab = st.tabs(["Sign in", "Create account"])

    with login_tab:
        with st.form("topbar_login_form"):
            email = st.text_input("Email address")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
        if submitted:
            if not email.strip() or not password:
                st.warning("Please enter both email and password.")
            else:
                try:
                    sign_in(email, password)
                    st.rerun()
                except Exception:
                    st.error("Sign-in failed. Please check your email and password.")

    with signup_tab:
        with st.form("topbar_signup_form"):
            email = st.text_input("Email address")
            password = st.text_input("Create password", type="password")
            confirm = st.text_input("Confirm password", type="password")
            submitted = st.form_submit_button("Create account", use_container_width=True)
        if submitted:
            if not email.strip() or not password:
                st.warning("Please enter both email and password.")
            elif len(password) < 8:
                st.warning("Use a password with at least 8 characters.")
            elif password != confirm:
                st.warning("The passwords do not match.")
            else:
                try:
                    user, session = sign_up(email, password)
                    if session is None:
                        st.success("Account created. Please confirm your email, then sign in.")
                    else:
                        st.rerun()
                except Exception:
                    st.error("Account could not be created. Please try again later.")


HOME_SECTIONS = [
    ("Dashboard", "🏠"),
    ("Literature Search", "📚"),
    ("Research Library", "🗂️"),
    ("Scientific Fields", "🧬"),
    ("Scientific Explorer", "🔭"),
    ("Biological Database Explorer", "🔎"),
    ("Research Project Workspace", "📝"),
]


def _go(page, section=None):
    if section:
        st.session_state["home_section"] = section
    st.switch_page(page)


@st.dialog("ORINNCO Menu")
def menu_panel(login_page, menu_pages):
    """Left side panel with all options in one place. It closes after an option is chosen."""
    with st.container(key="orinnco_menu_panel"):
        st.caption("RESEARCH")
        for name, icon in HOME_SECTIONS:
            if st.button(f"{icon} {name}", key=f"menu_{name}", use_container_width=True):
                _go(login_page, name)

        st.caption("TOOLS")
        for page in menu_pages:
            if page is not login_page:
                if st.button(page.title, key=f"tool_{page.url_path}", use_container_width=True):
                    _go(page)

        st.caption("ORINNCO · SCIENCE • TECHNOLOGY • DISCOVERY")


def render_topbar(login_page, menu_pages, student_page=None, idea_page=None, profile_page=None):
    """ORINNCO top bar with Login / Log out (Supabase auth)."""
    st.markdown(TOPBAR_CSS, unsafe_allow_html=True)
    apply_fx_css()
    user = st.session_state.get("sb_user")

    if user:
        # Menu button on the left side of the top bar
        with st.container(key="orinnco_menu", horizontal=True, gap="small"):
            if st.button("☰ Menu", key="open_menu_panel"):
                menu_panel(login_page, menu_pages)
            if st.button("🎬 How to use", key="open_tutorials"):
                from core.tutorials import tutorials_dialog
                tutorials_dialog(login_page)

    with st.container(key="orinnco_topbar", horizontal=True,
                      horizontal_alignment="right", vertical_alignment="center"):
        st.markdown('<p class="orinnco-brand">ORINNCO</p>', unsafe_allow_html=True)
        sound_toggle_button()
        if st.button("💎 Pricing", key="topbar_pricing"):
            st.switch_page("pricing.py")
        from core.admin_tools import looks_like_admin
        if user and looks_like_admin():
            if st.button("🛠️ Admin", key="topbar_admin"):
                st.switch_page("admin.py")
        if user and student_page is not None:
            if st.button("📚 Education", key="topbar_student_hub"):
                st.switch_page(student_page)
        if user and idea_page is not None:
            if st.button("💡 Submit Idea", key="topbar_idea"):
                st.switch_page(idea_page)
        if user:
            # Round profile icon: shows the user's photo, or the first letter of their email
            email = user.get("email", "")
            avatar_url = get_avatar_url()
            if avatar_url and '"' not in avatar_url and ")" not in avatar_url:
                st.markdown(
                    "<style>.st-key-topbar_profile button {"
                    f'background-image: url("{avatar_url}") !important;'
                    "background-size: cover !important; background-position: center !important;"
                    "color: transparent !important;}</style>",
                    unsafe_allow_html=True,
                )
            if st.button((email[:1] or "?").upper(), key="topbar_profile", help=f"My profile ({email})"):
                if profile_page is not None:
                    st.switch_page(profile_page)
            if st.button("Log out", key="topbar_logout"):
                sign_out()
                st.switch_page(login_page)
        else:
            if st.button("Login", key="topbar_login", type="primary"):
                login_dialog()
