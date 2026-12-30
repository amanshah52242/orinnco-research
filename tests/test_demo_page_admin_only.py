"""University Demonstration is the owner's page. Everybody else sees Virtual Lab Tools instead."""
import pytest
from streamlit.testing.v1 import AppTest

MENU = '''
import streamlit as st
from core import billing, topbar
billing.get_subscription = lambda *a, **k: None
billing.has_paid_plan = lambda row=None: False
billing.has_college_access = lambda: False
billing._is_admin_user = lambda: False
topbar.menu_panel(st.session_state["admin"])
'''


@pytest.mark.parametrize("admin", [True, False])
def test_menu(admin):
    at = AppTest.from_string(MENU, default_timeout=60)
    at.session_state["admin"] = admin
    at.run()
    labels = [b.label for b in at.button]
    assert not at.exception
    assert ("🧪 University Demonstration" in labels) is admin and ("🧪 Virtual Lab Tools" in labels) is not admin


def test_search(monkeypatch):
    from core import billing, topbar
    monkeypatch.setattr(billing, "has_research_access", lambda: True)
    monkeypatch.setattr(billing, "is_researcher", lambda: True)
    for admin in (True, False):
        names = " ".join(label for label, _ in topbar.search_items({"id": "u"}, admin))
        assert ("University Demonstration" in names) is admin


@pytest.mark.parametrize("email,opens", [("owner@example.com", True), ("student@example.com", False)])
def test_the_address_of_the_page_is_closed_too(monkeypatch, email, opens):
    went = []
    monkeypatch.setattr("core.admin_tools.admin_emails", lambda: {"owner@example.com"})
    import streamlit as st
    monkeypatch.setattr(st, "switch_page", lambda page, **k: (went.append(page), st.stop()))
    at = AppTest.from_file("../app_pages/University_Demonstration.py", default_timeout=60)
    at.session_state["sb_user"] = {"id": "u", "email": email}
    at.run()
    assert not at.exception and went == ([] if opens else ["lab_tools.py"])
    assert any("University Demonstration" in m.value for m in at.markdown) is opens
