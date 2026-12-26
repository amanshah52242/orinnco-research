"""Institutions button and popup on the main page, next to Body Lens."""
import streamlit as st

from core import billing

PAGE = "institutional.py"
BROCHURE = "https://orinnco.com/brochure/"
CSS = """<style>
.st-key-open_institutions button { background: linear-gradient(100deg, #0e7490, #6d28d9) !important; color: #fff !important;
  border: 1px solid rgba(125,211,252,.55) !important; font-weight: 700 !important; border-radius: 999px !important; white-space: nowrap !important; }
</style>"""


@st.dialog("🏛️ ORINNCO for colleges and institutions")
def institutions_dialog():
    price = billing.PLANS[billing.COLLEGE_SEAT_PLAN]["price"]
    st.markdown(f"Virtual labs, Body Lens, research tools and a teaching dashboard for your whole institution, "
                f"from **₹{price} per student per year** in India.")
    for label, icon in (("See prices and apply", "📝"), ("Try a free pilot first", "🧪"),
                        ("Open my college dashboard", "🏫"), ("Student? Join your college", "🎓")):
        if st.button(f"{icon} {label}", key=f"inst_pop_{icon}", width="stretch", type="primary" if icon == "📝" else "secondary"):
            st.switch_page(PAGE)
    st.link_button("📘 Read the brochure", BROCHURE, width="stretch")
    st.caption(f"Questions? Write to {billing.support_email()}")


def render_button():
    st.markdown(CSS, unsafe_allow_html=True)
    if st.button("🏛️ Institutions · plans & dashboard", key="open_institutions", width="stretch",
                 help="Prices, free pilot, college dashboard and brochure"):
        institutions_dialog()
