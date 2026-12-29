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


def test_all_machines_are_listed_once():
    at = AppTest.from_string(LIST, default_timeout=60).run()
    keys = [b.key for b in at.button]
    assert not at.exception and sorted(keys) == sorted("lab_open_" + m["id"] for m in MACHINES)
    at.button(key="lab_open_autoclave").click().run()
    assert at.session_state["went"] == "autoclave"
    assert set(INTRO) == {c for c, _ in CATEGORIES}


def test_search_narrows_the_list():
    at = AppTest.from_string(LIST, default_timeout=60).run()
    at.text_input(key="lab_q").set_value("microscope").run()
    assert 3 < len(at.button) < 40


def test_a_machine_page_shows_only_that_machine():
    at = AppTest.from_string(ONE, default_timeout=60)
    at.query_params["machine"] = "autoclave"
    at.run()
    text = " ".join(m.value for m in at.markdown)
    assert "Autoclave" in text and "Compound Microscope" not in text and len(at.button) == 1
    at.query_params["machine"] = "nothing"
    at.run()
    assert at.warning
