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


def test_a_flood_of_applications_is_stopped(monkeypatch):
    from core import institution as I

    class Table:
        def __init__(self): self.mail = False
        def table(self, name): return Table()
        def select(self, *a): return self
        def eq(self, *a): self.mail = True; return self
        def gte(self, *a): return self
        def limit(self, n): self.n = n; return self
        def execute(self): return type("R", (), {"data": [] if self.mail else [{"id": 1}] * self.n})
        def insert(self, row): pytest.fail("the application was saved")

    monkeypatch.setattr(I, "_db", Table)
    with pytest.raises(I.ContractError, match="many applications"):
        I.submit_application({"institution_name": "Example College", "contact_name": "Asha", "designation": "HOD",
                              "contact_email": "a@example.edu", "seats": 10, "months": 12, "model": "annual"})
