"""Messages from the ORINNCO owner to one user (sent from the Admin panel), shown under the header."""
import html

import streamlit as st

from core import billing

STYLE = {"upgrade": ("⭐", "#f59e0b"), "gift": ("🎁", "#34d399"), "info": ("📣", "#38bdf8")}


def render_notices():
    for notice in billing.my_notices():
        icon, color = STYLE.get(notice.get("kind"), STYLE["info"])
        with st.container(border=True, key=f"notice_{notice['id']}"):
            st.markdown(
                f"<div style='border-left:4px solid {color};padding-left:12px'>"
                f"<b>{icon} Message from ORINNCO</b><br>{html.escape(notice.get('message') or '')}</div>",
                unsafe_allow_html=True,
            )
            cols = st.columns([1, 1, 4])
            if notice.get("kind") == "upgrade" and cols[0].button("⭐ See plans", key=f"notice_go_{notice['id']}"):
                billing.dismiss_notice(notice["id"])
                st.switch_page("pricing.py")
            if cols[1].button("Dismiss", key=f"notice_x_{notice['id']}"):
                billing.dismiss_notice(notice["id"])
                st.rerun()
