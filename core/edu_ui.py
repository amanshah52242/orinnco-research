"""Compact Education streams block for the Dashboard.

Shows stream buttons and small domain cards. Clicking a domain opens its full
details on the Education Hub page.
"""
import streamlit as st

from core.edu_data import CATEGORIES

STREAM_ORDER = ["⚙️ Engineering", "🩺 Medical & Dental", "🌿 AYUSH", "👩‍⚕️ Nursing", "💊 Pharmacy",
                "🧪 Allied Health", "🧬 Life Sciences & Biotech", "🐄 Veterinary & Agriculture",
                "🌍 Science, Commerce, Arts & More"]
STREAMS = [c for c in STREAM_ORDER if c in CATEGORIES] + [c for c in CATEGORIES if c not in STREAM_ORDER]

EDU_CSS = """
<style>
.st-key-dash_edu button {
    min-height: 40px !important; padding: 4px 8px !important; font-size: 0.82rem !important;
    line-height: 1.2 !important; border: 1px solid rgba(56,189,248,0.35) !important;
    background: rgba(15,23,42,0.75) !important; color: #e2e8ff !important;
}
.st-key-dash_edu button p { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; }
.st-key-dash_edu [data-testid="stButtonGroup"] button { min-height: 0 !important; }
.st-key-dash_edu button:hover { box-shadow: 0 0 14px rgba(56,189,248,0.55) !important; }
</style>
"""


def render_dashboard_education():
    st.markdown(EDU_CSS, unsafe_allow_html=True)
    st.subheader("🎓 Education")
    st.caption("Pick a stream and click a domain to see subjects, exams, resources, practice questions and careers.")
    with st.container(key="dash_edu"):
        stream = st.pills("Stream", STREAMS, default=STREAMS[0], key="dash_edu_stream",
                          label_visibility="collapsed") or STREAMS[0]
        fields = CATEGORIES[stream]
        cols = st.columns(6)
        for i, f in enumerate(fields):
            if cols[i % 6].button(f"{f['icon']} {f['name']}", key=f"dash_edu_{f['name']}",
                                  help=f["duration"], use_container_width=True):
                st.session_state["edu_field"] = f["name"]
                st.switch_page("education_hub.py")
