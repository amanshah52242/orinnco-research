"""Institution admin login, separate dashboards, and an admin who opens a student."""
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from core import landing


@pytest.fixture(autouse=True)
def put_back():
    """The pages below replace functions of the real modules; the other tests need them unchanged."""
    from core import auth, auth_ui, certificates, college, college_brand, college_ui, remember
    kept = [(m, dict(vars(m))) for m in (auth, auth_ui, certificates, college, college_brand, college_ui, remember)]
    yield
    for module, before in kept:
        vars(module).update(before)


LOGIN = '''
import streamlit as st
from core import auth_ui as A, auth, college as C, college_ui as U, remember
ROLE = st.session_state["role_in_db"]
def sign_in(email, password):
    st.session_state["sb_user"] = {"id": "u1", "email": email}
    return st.session_state["sb_user"]
def sign_out():
    st.session_state.pop("sb_user", None)
A.sign_in, auth.sign_out = sign_in, sign_out
C.my_membership = lambda force=False: None
U.role = lambda: ROLE if st.session_state.get("sb_user") else None
remember.remember = lambda uid: True
if st.session_state.get("sb_user"):
    st.write("SIGNED IN")
else:
    A.render_auth_forms("home")
'''


@pytest.mark.parametrize("role,enters", [("admin", True), ("owner", True), ("student", False), (None, False)])
def test_institution_login_lets_only_admins_in(role, enters):
    at = AppTest.from_string(LOGIN, default_timeout=60)
    at.session_state["role_in_db"] = role
    at.session_state["home_who"] = "🏛️ Institution admin"
    at.run()
    assert not at.exception
    at.text_input(key="home_admin_email").input("a@college.edu")
    at.text_input(key="home_admin_password").input("secret123")
    at.button(key="home_admin_submit").click().run()
    assert not at.exception
    assert ("sb_user" in at.session_state) is enters
    assert ("_open_dashboard" in at.session_state) is enters
    if not enters:
        assert "only for the admins" in at.warning[0].value


def test_ordinary_login_still_works():
    at = AppTest.from_string(LOGIN, default_timeout=60)
    at.session_state["role_in_db"] = "student"
    at.run()
    at.text_input(key="home_login_email").input("s@college.edu")
    at.text_input(key="home_login_password").input("secret123")
    at.button(key="home_login_submit").click().run()
    assert not at.exception and "sb_user" in at.session_state and "_open_dashboard" not in at.session_state


@pytest.fixture
def visit(monkeypatch):
    state, params = {"sb_user": {"id": "u1"}}, {}
    monkeypatch.setattr(st, "session_state", state)
    monkeypatch.setattr(st, "query_params", params)
    return state, params


def test_people_of_a_college_start_on_their_dashboard_once(visit):
    state, params = visit
    assert landing.wanted(True, "student")
    assert not landing.wanted(True, "student")          # later they may open the tools page
    landing.again()
    assert landing.wanted(True, "student")


def test_everybody_else_and_every_direct_link_stay_where_they_are(visit):
    state, params = visit
    assert not landing.wanted(True, None)
    landing.again()
    assert not landing.wanted(True, "owner")
    landing.again()
    assert not landing.wanted(False, "student")         # a link to a machine
    landing.again()
    params["orinnco"] = "home|Dashboard"                # refresh on the tools page
    assert not landing.wanted(True, "student")


def test_admin_login_opens_the_dashboard_from_every_page_but_never_for_a_student(visit):
    state, params = visit
    state[landing.LANDED] = "u1"
    state[landing.FORCE] = True
    assert landing.wanted(False, "admin")
    state[landing.FORCE] = True
    assert not landing.wanted(False, "student")


DASH = '''
import datetime as dt
import streamlit as st
from core import college as C, college_ui as U, college_brand as B, certificates
now = dt.datetime.now(dt.timezone.utc).isoformat()
WHO = st.session_state["who"]
room = {"id": "c1", "name": "Test College", "seat_limit": 50, "join_code": "ABCDEFGH", "status": "active",
        "valid_until": "2099-01-01T00:00:00+00:00"}
def person(i, role, **more):
    return dict({"id": f"m{i}", "user_id": f"u{i}", "college_id": "c1", "role": role, "email": f"p{i}@x.edu", "full_name": f"Person {i}",
                 "roll_no": f"R{i}" if role == "student" else None, "class_name": None, "created_at": now}, **more)
people = [person(1, "dean"), person(2, "student"), person(3, "student"), person(4, "student", user_id=None)]
me = people[0] if WHO == "admin" else people[1]
task = {"id": "t1", "title": "Centrifuge homework", "kind": "homework", "status": "open", "class_name": None, "machine_id": None,
        "machine_name": None, "due_at": None, "instructions": "", "created_at": now}
sub = {"id": "s1", "assignment_id": "t1", "user_id": "u3", "submitted_at": now, "headline": "", "note": "MY ANSWER", "reviewed_at": None}
st.session_state["sb_user"] = {"id": me["user_id"], "email": me["email"]}
C.my_membership = lambda force=False: {"member": me, "college": room}
C.college_active = lambda c: True
C.list_members = lambda cid: people
C.college_activity = lambda cid, days=30, limit=3000, user_id=None: []
C.list_submissions = lambda cid, assignment_id=None: [sub]
C.list_assignments = lambda cid, status=None: [task] if status != "closed" else []
C.tasks_of = lambda m, cid, status="open": [(task, sub if m["user_id"] == "u3" else None)] if status == "open" else []
C.my_tasks = lambda status="open": (room, C.tasks_of(me, "c1", status))
B.get_brand = lambda cid: None
B.render_editor = lambda *a, **k: None
certificates.my_certificates = lambda uid: []
U.role = lambda: WHO
U._is_owner = lambda: False
U.render_dashboard(WHO)
'''


def page(who, **params):
    at = AppTest.from_string(DASH, default_timeout=60)
    at.session_state["who"] = who
    for k, v in params.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, at.exception
    return at, " ".join(m.value for m in at.markdown)


def test_each_dashboard_says_which_one_it_is():
    _, admin = page("admin")
    _, student = page("student")
    assert "🏛️ COLLEGE DASHBOARD" in admin and "🎓 STUDENT DASHBOARD" not in admin
    assert "🎓 STUDENT DASHBOARD" in student and "🏛️ COLLEGE DASHBOARD" not in student


def test_admin_opens_a_student_and_comes_back():
    at, _ = page("admin", section="students")
    at.selectbox(key="cp_find_c1").select_index(1).run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "read only" in text and "Person 3" in text and "MY ANSWER" in " ".join(t.value for t in at.text)
    assert [b.label for b in at.button] == ["← Back to College Dashboard"]   # nothing that could act as the student
    at.button(key="cp_student_back_c1").click().run()
    assert not at.exception and "read only" not in " ".join(m.value for m in at.markdown)


def test_an_invited_student_without_an_account_can_be_opened():
    at, text = page("admin", student="m4")
    assert "Person 4" in text and "not signed up yet" in at.info[0].value


def test_a_student_cannot_open_another_student_or_the_college_by_address():
    at, text = page("student", student="m3", section="students")
    assert "🎓 STUDENT DASHBOARD" in text and "read only" not in text and "p3@x.edu" not in text
    assert "MY ANSWER" not in " ".join(x.value for x in at.text)
    assert "ABCDEFGH" not in text                        # the joining code belongs to the admins
    assert not [s for s in at.selectbox if s.key == "cp_find_c1"]


def test_an_unknown_student_in_the_address_opens_nothing():
    _, text = page("admin", student="somebody-else")
    assert "read only" not in text and "🏛️ COLLEGE DASHBOARD" in text
