import datetime as dt

import streamlit as st

# Must match DOCS in legal.py
DOCS = ["Privacy Policy", "Terms & Conditions", "Disclaimer", "Cookie Policy",
        "Acceptable Use", "Contact & Grievance"]

FOOTER_CSS = """
<style>
/* drawn first in app.py, moved to the bottom of the page here */
[data-testid="stLayoutWrapper"]:has(> .st-key-orinnco_footer) { order: 99999; }
.st-key-orinnco_footer { margin-top: 48px; padding-top: 14px; border-top: 1px solid rgba(128,128,128,0.25); }
.st-key-orinnco_footer button, .st-key-orinnco_footer [data-testid="stLinkButton"] a {
    font-size: 0.8rem !important; padding: 0 6px !important; min-height: 0 !important;
    background: transparent !important; border: none !important; box-shadow: none !important;
    color: #7c8db5 !important;
}
.st-key-orinnco_footer button:hover, .st-key-orinnco_footer [data-testid="stLinkButton"] a:hover { color: #38bdf8 !important; text-decoration: underline; }
.st-key-orinnco_footer p.orinnco-copy { font-size: 0.8rem; opacity: 0.7; margin: 0; }
.orinnco-footer-brand { display: flex; align-items: center; gap: 7px; white-space: nowrap; }
.orinnco-footer-mark { width: 22px; height: 22px; border: 1px solid rgba(125,211,252,0.65); border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; flex: 0 0 22px; overflow: hidden; }
.orinnco-footer-globe { display: inline-block; font-size: 16px; line-height: 1; transform-origin: center; animation: orinnco-globe-spin 7s linear infinite; }
@keyframes orinnco-globe-spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.orinnco-footer-wordmark { color: #cfeeff; font-weight: 900; letter-spacing: 2px; font-size: 11px; }
.orinnco-footer-tagline { color: #7c8db5; font-size: 8px; letter-spacing: 1.3px; margin-left: 4px; }
</style>
"""


def render_footer(legal_page):
    """Footer with legal links, shown on every page."""
    st.markdown(FOOTER_CSS, unsafe_allow_html=True)
    with st.container(key="orinnco_footer", horizontal=True, vertical_alignment="center", gap="small"):
        st.markdown(f'<div class="orinnco-footer-brand"><span class="orinnco-footer-mark"><span class="orinnco-footer-globe">🌐</span></span><span class="orinnco-footer-wordmark">ORINNCO</span><span class="orinnco-footer-tagline">RESEARCH BEYOND BOUNDARIES</span></div><p class="orinnco-copy">© {dt.date.today().year} ORINNCO Research</p>', unsafe_allow_html=True)
        st.markdown('<p class="orinnco-copy"><a href="https://www.youtube.com/@heym.a.n" target="_blank">▶️ YouTube</a></p>',
                    unsafe_allow_html=True)
        for i, doc in enumerate(DOCS):
            if st.button(doc, key=f"footer_legal_{i}", type="tertiary"):
                st.session_state["legal_doc"] = doc
                st.switch_page(legal_page)
        st.link_button("🔥 Daily challenge", "https://orinnco.com/practice/", type="tertiary")
        st.link_button("📘 Brochure", "https://orinnco.com/brochure/", type="tertiary")


FEATURE_SHORTCUT_CSS = """
<style>
.st-key-orinnco_header_tools { margin: 12px 0 20px; padding: 0; }
.st-key-orinnco_login_anatomy { margin: 10px 0 14px; padding: 0; }
.st-key-orinnco_login_anatomy [data-testid="stHorizontalBlock"] { justify-content: center !important; }
.st-key-orinnco_login_anatomy [data-testid="column"] { max-width: 280px !important; flex: 0 1 280px !important; }
.st-key-orinnco_login_anatomy [data-testid="stLinkButton"] a { min-height: 42px !important; border-radius: 999px !important;
    background: linear-gradient(100deg, #c2410c, #a21caf) !important; color: #fff !important; border: 1px solid rgba(253,186,116,.5) !important; }
.st-key-orinnco_header_tools [data-testid="stHorizontalBlock"] { gap: 12px !important; align-items: center !important; }
.st-key-orinnco_header_tools [data-testid="column"] { min-width: 0 !important; }
.st-key-orinnco_header_tools button {
    width: 100% !important; min-width: 0 !important; height: 42px !important; min-height: 42px !important;
    padding: 6px 10px !important; border-radius: 999px !important; white-space: nowrap !important;
    font-size: 0.84rem !important; font-weight: 750 !important; line-height: 1.1 !important;
    justify-content: center !important; overflow: hidden !important;
}
.st-key-orinnco_header_tools button p {
    white-space: nowrap !important; overflow: hidden !important; text-overflow: ellipsis !important;
    font-size: 0.84rem !important; margin: 0 !important;
}
@media (max-width: 680px) {
    .st-key-orinnco_header_tools [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }
    .st-key-orinnco_header_tools [data-testid="column"] { flex: 1 1 100% !important; width: 100% !important; }
}
</style>
"""


def render_feature_shortcuts(logged_in=True):
    """Place feature shortcuts directly below the header on every page."""
    st.markdown(FEATURE_SHORTCUT_CSS, unsafe_allow_html=True)
    with st.container(key="orinnco_header_tools"):
        if logged_in:
            cols = st.columns(3, gap="small")
            with cols[0]:
                from core.body_lens import render_button as render_body_lens_button
                render_body_lens_button()
            with cols[1]:
                from core.lab_tools import render_lab_tools_button
                render_lab_tools_button()
            with cols[2]:
                from core.exam_prep import render_button as render_exam_prep_button
                render_exam_prep_button()
        else:
            with st.container(key="orinnco_login_anatomy"):
                _, left, right, _ = st.columns([1, 2, 2, 1])
                with left:
                    from core.body_lens import render_button as render_body_lens_button
                    render_body_lens_button()
                right.link_button("🔥 Daily Challenge & Flashcards", "https://orinnco.com/practice/", width="stretch",
                                  help="5 new questions every day and flashcards. Free, no sign-up")
