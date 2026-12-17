import streamlit as st

from core.auth import sign_out

TOPBAR_CSS = """
<style>
/* Streamlit ka default toolbar (Share, star, edit, GitHub, menu) chhupao */
[data-testid="stToolbarActions"],
[data-testid="stMainMenu"],
[data-testid="stAppDeployButton"],
[data-testid="stStatusWidget"] { display: none; }
header[data-testid="stHeader"] { background: transparent; pointer-events: none; }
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
.st-key-orinnco_topbar > div { width: auto; }
.orinnco-brand {
    position: fixed; top: 0; left: 50%; transform: translateX(-50%);
    height: 60px; line-height: 60px; margin: 0;
    font-weight: 800; letter-spacing: 6px; font-size: 22px;
    color: #7dd3fc; z-index: 999989; pointer-events: none;
}
.st-key-orinnco_topbar p.orinnco-email { margin: 0; color: #a9b9dd; font-size: 14px; }
/* page ka content bar ke neeche na chhupe */
.block-container { padding-top: 80px; }
</style>
"""


def render_topbar(login_page):
    """ORINNCO top bar with Login / Log out (Supabase auth)."""
    st.markdown(TOPBAR_CSS, unsafe_allow_html=True)
    user = st.session_state.get("sb_user")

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
                st.switch_page(login_page)
