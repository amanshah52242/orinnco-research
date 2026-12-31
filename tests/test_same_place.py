"""After a refresh the person is where they were, and a page load does not ask the database one question after another."""
import time

import streamlit as st

from core import college, keep_place, prefetch

VIEWS = ["🏫 All colleges", "📋 Records", "📄 Agreements"]


def _fresh(monkeypatch, address=None):
    monkeypatch.setattr(st, "session_state", {})
    monkeypatch.setattr(st, "query_params", dict(address or {}))


def test_the_section_is_in_the_address_and_comes_back(monkeypatch):
    _fresh(monkeypatch)
    keep_place.bind("view", "k", VIEWS, VIEWS[0])
    assert st.session_state["k"] == VIEWS[0]
    st.session_state["k"] = VIEWS[1]
    keep_place.save("view", "k", VIEWS[0])
    assert st.query_params == {"view": "records"}
    _fresh(monkeypatch, {"view": "records"})
    keep_place.bind("view", "k", VIEWS, VIEWS[0])
    assert st.session_state["k"] == VIEWS[1]


def test_an_unknown_section_opens_the_first_one(monkeypatch):
    _fresh(monkeypatch, {"view": "someone-elses-college"})
    keep_place.bind("view", "k", VIEWS, None)
    keep_place.save("view", "k", None)
    assert st.session_state["k"] is None and st.query_params == {}


def test_the_bell_asks_the_database_once_and_never_shows_another_persons_notices(monkeypatch):
    _fresh(monkeypatch)
    st.session_state[college.NOTES_CACHE] = {"user": "a", "rows": [{"title": "for a"}], "until": time.time() + 60}
    asked = []
    monkeypatch.setattr(college, "_db", lambda: asked.append(1) or (_ for _ in ()).throw(RuntimeError()))
    assert college.list_notifications("a") == [{"title": "for a"}] and not asked
    assert college.list_notifications("b") == [] and asked


def test_a_failed_answer_is_left_to_the_ordinary_function(monkeypatch):
    _fresh(monkeypatch)
    pool = prefetch.cf.ThreadPoolExecutor(2)
    bad, good = pool.submit(lambda: 1 / 0), pool.submit(lambda: [])
    prefetch.finish({"uid": "a", "month": "m", "jobs": {"plan": bad, "notes": good}})
    assert "plan_cache" not in st.session_state and st.session_state[college.NOTES_CACHE]["rows"] == []


def test_an_unlinked_invitation_is_not_stored_as_no_college(monkeypatch):
    _fresh(monkeypatch)
    job = prefetch.cf.ThreadPoolExecutor(1).submit(lambda: [{"user_id": None, "college": {"id": "c"}}])
    prefetch.finish({"uid": "a", "month": "m", "jobs": {"member": job}})
    assert college.MEMBER_CACHE not in st.session_state


def test_things_drawn_only_sometimes_do_not_move_the_page():
    """The login cookie is drawn on the first run only. Outside a container it moved the login form: typed passwords were lost."""
    from pathlib import Path
    lines = (Path(__file__).parents[1] / "app.py").read_text(encoding="utf-8").splitlines()
    for name in ("clear_legacy_login_cookie()", "remember.render_browser()", "show_auth_flash()", "render_password_recovery()", "render_notices()"):
        assert [ln for ln in lines if ln.strip() == name and ln.startswith("    ")], name
        assert name not in lines, name
