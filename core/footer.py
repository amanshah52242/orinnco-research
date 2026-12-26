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
        st.link_button("📘 Brochure", "https://orinnco.com/brochure/", type="tertiary")
