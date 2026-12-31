"""Keep me logged in: only a hash is stored, and log out, expiry and password changes end it."""
import datetime as dt
from types import SimpleNamespace as NS

import pytest
import streamlit as st

from core import auth, remember


class Query:
    def __init__(self, rows):
        self.rows, self.filters, self.op, self.desc = rows, [], "select", False

    def select(self, *_): return self
    def limit(self, *_): return self
    def order(self, *_a, desc=False): self.desc = desc; return self
    def update(self, row): self.op, self.row = 'update', row; return self
    def delete(self): self.op = "delete"; return self
    def insert(self, row): self.op, self.row = "insert", {"created_at": len(self.rows), **row}; return self
    def eq(self, k, v): self.filters.append(lambda r: r[k] == v); return self
    def gt(self, k, v): self.filters.append(lambda r: r[k] > v); return self

    def execute(self):
        if self.op == "insert":
            self.rows.append(self.row)
            return NS(data=[self.row])
        hit = [r for r in self.rows if all(f(r) for f in self.filters)]
        if self.op == "update":
            [r.update(self.row) for r in hit]
        if self.op == "delete":
            self.rows[:] = [r for r in self.rows if r not in hit]
        return NS(data=sorted(hit, key=lambda r: r["created_at"], reverse=self.desc))


@pytest.fixture
def env(monkeypatch):
    rows, state, cookies = [], {}, {}
    admin = NS(get_user_by_id=lambda uid: NS(user=NS(email=uid + "@x.in")),
               generate_link=lambda p: NS(properties=NS(hashed_token=p["email"])))
    monkeypatch.setattr(remember, "_db", lambda: NS(table=lambda _n: Query(rows), auth=NS(admin=admin)))
    monkeypatch.setattr(st, "session_state", state)
    monkeypatch.setattr(remember, "_browser_code", lambda: cookies.get("c", ""))
    monkeypatch.setattr(remember, "_answer", lambda: "")
    shared = {}
    monkeypatch.setattr(remember, "_sessions", lambda: shared)

    def verify(token, _type):
        state["sb_user"] = {"id": token.split("@")[0]}
    monkeypatch.setattr(auth, "verify_email_link", verify)
    return NS(rows=rows, state=state, cookies=cookies, shared=shared)


def new_visit(env):
    env.state.clear()


def test_login_is_remembered_and_only_a_hash_is_stored(env):
    assert remember.remember("u1")
    code = env.state["_keep_code"]
    assert remember.CODE_RE.match(code) and env.state[remember.JOB_KEY]["code"] == code
    assert code not in str(env.rows) and env.rows[0]["token_hash"] == remember._hash(code)
    env.cookies["c"] = code
    new_visit(env)
    assert remember.restore() and env.state["sb_user"]["id"] == "u1"


def test_logout_ends_it(env):
    remember.remember("u1")
    env.cookies["c"] = env.state["_keep_code"]
    remember.forget()
    assert env.rows == [] and env.state[remember.JOB_KEY]["code"] == ""
    env.state.pop("sb_user", None)
    assert not remember.restore()          # same tab: not signed in again
    new_visit(env)
    assert not remember.restore() and "sb_user" not in env.state


def test_expired_or_unknown_code_does_not_sign_in(env):
    remember.remember("u1")
    env.cookies["c"] = env.state["_keep_code"]
    env.rows[0]["expires_at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)).isoformat()
    new_visit(env)
    assert not remember.restore()
    env.cookies["c"] = "x" * 43
    new_visit(env)
    assert not remember.restore() and "sb_user" not in env.state


def test_forget_all_only_touches_that_user_and_devices_are_limited(env):
    remember.remember("u2")
    for _ in range(12):
        remember.remember("u1")
    assert sum(r["user_id"] == "u1" for r in env.rows) == remember.MAX_DEVICES
    remember.forget_all("u1")
    assert [r["user_id"] for r in env.rows] == ["u2"]


def test_login_still_works_when_the_table_is_missing(env, monkeypatch):
    monkeypatch.setattr(remember, "_db", lambda: (_ for _ in ()).throw(RuntimeError("no table")))
    assert remember.remember("u1") is False and remember.JOB_KEY not in env.state
    env.cookies["c"] = "x" * 43
    assert remember.restore() is False


def test_every_visit_starts_the_days_again(env):
    remember.remember("u1")
    env.cookies["c"] = env.state["_keep_code"]
    env.rows[0]["expires_at"] = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=2)).isoformat()
    new_visit(env)
    assert remember.restore()
    left = dt.datetime.fromisoformat(env.rows[0]["expires_at"]) - dt.datetime.now(dt.timezone.utc)
    assert left > dt.timedelta(days=remember.DAYS - 1)


def test_the_app_waits_for_the_browser_and_never_forever(env, monkeypatch):
    monkeypatch.setattr(remember, "_answer", lambda: None)
    assert remember.waiting() and not remember.restore() and remember.TRIED_KEY not in env.state   # not given up yet
    monkeypatch.setattr(remember, "_answer", lambda: "")
    assert not remember.waiting() and not remember.restore() and env.state[remember.TRIED_KEY]
    monkeypatch.setattr(remember, "_answer", lambda: None)
    assert not remember.waiting()                                  # "Continue" or a first try ends the waiting


def test_a_refresh_uses_the_same_session_and_log_out_ends_it(env, monkeypatch):
    monkeypatch.setattr(remember, "_expiry", lambda token: {"new": 9e12, "old": 1}.get(token, 0))
    env.state.update(sb_user={"id": "u1", "email": "u1@x.in"}, sb_access_token="new", sb_refresh_token="r")
    remember.remember("u1")
    env.cookies["c"] = env.state["_keep_code"]
    monkeypatch.setattr(auth, "verify_email_link", lambda *_a: pytest.fail("a new session was started"))
    new_visit(env)
    assert remember.restore() and env.state["sb_access_token"] == "new"
    env.state["sb_access_token"] = "old"
    remember.adopt()
    assert env.state["sb_access_token"] == "new"
    remember.forget()
    assert not env.shared
    new_visit(env)
    assert not remember.restore()


def test_a_broken_session_is_replaced_but_not_forever(env):
    env.state.update(sb_user={"id": "u1", "email": "u1@x.in"}, sb_access_token="t", sb_refresh_token="r")
    remember.remember("u1")
    env.cookies["c"] = env.state["_keep_code"]
    for turn in (1, 2, 3):
        env.state[remember.TRIED_KEY] = True
        auth.clear_local_session()                       # Supabase refused the tokens
        assert "sb_user" not in env.state and not env.shared
        assert remember.restore() is (turn < 3)
        if turn == 3:
            break
    env.state.update(sb_user={"id": "u1"}, _keep_code=env.cookies["c"])
    remember.forget()
    auth.clear_local_session()                           # a log out stays a log out
    assert env.state[remember.TRIED_KEY] and not remember.restore()


def test_two_tabs_can_hold_two_accounts(env):
    env.state.update(sb_user={"id": "u1", "email": "u1@x.in"}, sb_access_token="t", sb_refresh_token="r")
    remember.remember("u1")
    first = env.state["_keep_code"]
    remember.another_account()                          # second tab: only the login form, nothing is logged out
    assert "sb_user" not in env.state and len(env.rows) == 1 and remember._hash(first) in env.shared
    assert env.state[remember.JOB_KEY]["kind"] == "out" and not env.state[remember.JOB_KEY]["old"]
    env.state["sb_user"] = {"id": "u2", "email": "u2@x.in"}
    remember.remember("u2")
    second = env.state["_keep_code"]
    remember.forget()                                   # log out of the second account
    assert [r["user_id"] for r in env.rows] == ["u1"] and env.state[remember.JOB_KEY]["old"] == second
    env.cookies["c"] = first
    new_visit(env)
    assert remember.restore() and env.state["sb_user"]["id"] == "u1"


def test_the_browser_is_asked_only_after_the_page_is_known():
    from pathlib import Path
    app = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
    assert app.rindex("st.navigation(") < app.index("remember.render_browser()") < app.index("if remember.waiting()")
