import streamlit as st

from core.auth import sign_in, sign_out, sign_up

TOPBAR_CSS = """
<style>
/* Streamlit ka default toolbar (Share, star, edit, GitHub, menu) chhupao */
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
/* Purana sidebar band: saare options ab Menu panel me hain */
[data-testid="stSidebar"],
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"] { display: none !important; }

/* Menu panel ko left side drawer jaisa dikhao */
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
/* page ka content bar ke neeche na chhupe */
.block-container { padding-top: 80px !important; }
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
                st.warning("Email aur password dono daaliye.")
            else:
                try:
                    sign_in(email, password)
                    st.rerun()
                except Exception:
                    st.error("Sign-in nahi hua. Email ya password check kariye.")

    with signup_tab:
        with st.form("topbar_signup_form"):
            email = st.text_input("Email address")
            password = st.text_input("Create password", type="password")
            confirm = st.text_input("Confirm password", type="password")
            submitted = st.form_submit_button("Create account", use_container_width=True)
        if submitted:
            if not email.strip() or not password:
                st.warning("Email aur password dono daaliye.")
            elif len(password) < 8:
                st.warning("Password kam se kam 8 characters ka rakhiye.")
            elif password != confirm:
                st.warning("Dono password match nahi kar rahe.")
            else:
                try:
                    user, session = sign_up(email, password)
                    if session is None:
                        st.success("Account ban gaya. Email check karke confirm kariye, phir Sign in kariye.")
                    else:
                        st.rerun()
                except Exception:
                    st.error("Account nahi ban paya. Thodi der baad try kariye.")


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
    """Left side panel: saare options ek jagah. Option chunte hi band ho jaata hai."""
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


def render_topbar(login_page, menu_pages):
    """ORINNCO top bar with Login / Log out (Supabase auth)."""
    st.markdown(TOPBAR_CSS, unsafe_allow_html=True)
    user = st.session_state.get("sb_user")

    if user:
        # Menu button: top bar me left side par
        with st.container(key="orinnco_menu"):
            if st.button("☰ Menu", key="open_menu_panel"):
                menu_panel(login_page, menu_pages)

    with st.container(key="orinnco_topbar", horizontal=True,
                      horizontal_alignment="right", vertical_alignment="center"):
        st.markdown('<p class="orinnco-brand">ORINNCO</p>', unsafe_allow_html=True)
        if user:
            st.markdown(f'<p class="orinnco-email">{user.get("email", "")}</p>',
                        unsafe_allow_html=True)
            if st.button("Log out", key="topbar_logout"):
                sign_out()
                st.switch_page(login_page)
        else:
            if st.button("Login", key="topbar_login", type="primary"):
                login_dialog()
