"""Every machine is on the lab page once, and each opens a page of its own."""
from streamlit.testing.v1 import AppTest

from core.labdata import CATEGORIES, MACHINES
from core.labtools_ui import INTRO

LIST = '''
import streamlit as st
from core import labtools_ui as U
U.open_machine = lambda mid, back=U.PAGE: st.session_state.update(went=mid)
U.render_catalog()
'''
ONE = '''
import streamlit as st
from core import labtools_ui as U
U._machine = lambda mid, prefix: None
U.render_machine_page()
'''


def machines(at):
    return [b.key[9:] for b in at.button if b.key.startswith("lab_open_")]


def test_machines_show_only_after_a_click_on_their_group():
    at = AppTest.from_string(LIST, default_timeout=60).run()
    assert not at.exception and machines(at) == [] and len(at.button) == len(CATEGORIES)
    seen = []
    for n, (name, _) in enumerate(CATEGORIES):
        at.button(key=f"lab_group_{n}").click().run()
        assert machines(at) == [m["id"] for m in MACHINES if m["category"] == name]  # the group before it has closed
        seen += machines(at)
    assert sorted(seen) == sorted(m["id"] for m in MACHINES)
    at.button(key=f"lab_group_{n}").click().run()
    assert machines(at) == []
    assert set(INTRO) == {c for c, _ in CATEGORIES}


def test_search_narrows_the_list():
    at = AppTest.from_string(LIST, default_timeout=60).run()
    at.text_input(key="lab_q").set_value("microscope").run()
    assert 3 < len(machines(at)) < 40


def test_a_machine_page_shows_only_that_machine():
    at = AppTest.from_string(ONE, default_timeout=60)
    at.query_params["machine"] = "autoclave"
    at.run()
    text = " ".join(m.value for m in at.markdown)
    assert "Autoclave" in text and "Compound Microscope" not in text and len(at.button) == 1
    at.query_params["machine"] = "nothing"
    at.run()
    assert at.warning
