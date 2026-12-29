"""Free accounts: a fixed number of lab credits each month. Paid plans, colleges and the owner are unlimited."""
import pytest
from streamlit.testing.v1 import AppTest

from core import billing

APP = '''
import streamlit as st
from core import billing, labtools_ui as U
from core import college as C
C.my_membership = lambda force=False: None
C.ready = lambda: False
U._activity = lambda *a, **k: None
U._credits_left = lambda: st.session_state["left"]
U.render_machine_page()
'''


@pytest.fixture
def free(monkeypatch):
    monkeypatch.setattr(billing, "_is_admin_user", lambda: False)
    monkeypatch.setattr(billing, "has_paid_plan", lambda row=None: False)
    monkeypatch.setattr(billing, "has_college_access", lambda: False)
    monkeypatch.setattr(billing, "app_setting", lambda key, default=None: default)
    return monkeypatch


def test_free_account_counts_down_to_zero(free):
    for used, left in ((0, 15), (14, 1), (15, 0), (40, 0)):
        free.setattr(billing, "_credits_used", lambda u=used: u)
        assert billing.lab_credits_left() == left


@pytest.mark.parametrize("name", ["_is_admin_user", "has_paid_plan", "has_college_access"])
def test_everybody_else_is_unlimited(free, name):
    free.setattr(billing, "_credits_used", lambda: 99)
    free.setattr(billing, name, lambda *a: True)
    assert billing.lab_credits_left() is None


def _page(left):
    at = AppTest.from_string(APP, default_timeout=60)
    at.session_state["left"] = left
    at.query_params["machine"] = "autoclave"
    return at.run()


def test_the_machine_page_tells_and_stops():
    ok = _page(7)
    assert not ok.exception and any("7 of 15 monthly credits left" in c.value for c in ok.caption)
    out = _page(0)
    assert any("0 of 15 monthly credits left" in c.value for c in out.caption)
    next(b for b in out.button if "Run test" in b.label).click().run()
    assert not out.exception and any("used all 15 monthly credits" in w.value for w in out.warning)
    assert "labrun_autoclave" not in out.session_state  # nothing was run
    assert not any("credits left" in c.value for c in _page(None).caption)
