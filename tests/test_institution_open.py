"""The partnership page stays open: without an account and for a person who has no college yet."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGE = '''
import streamlit as st
from core import college_ui as CU, institution as I, institution_ui as U
if st.session_state.get("signed_in"):
    st.session_state["sb_user"] = {"id": "u1", "email": "dean@example.edu"}
CU.role = lambda: None
CU.render_preview = CU.render_join = lambda *a, **k: None
I.ready = lambda: True
I.mine = lambda email: []
U.render_page()
'''


def test_logged_out_visitors_have_the_page():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    logged_out = app[app.rindex("st.navigation("):].split("\n")[0]
    assert "institutional_page" in logged_out and "college_page" in logged_out


@pytest.mark.parametrize("signed_in", [False, True])
def test_a_college_can_reach_the_application_form(signed_in):
    at = AppTest.from_string(PAGE, default_timeout=60)
    at.session_state["signed_in"] = signed_in
    at.run()
    assert not at.exception
    at.button(key="inst_apply_agreement").click().run()
    assert not at.exception and "Institution name *" in [t.label for t in at.text_input]
