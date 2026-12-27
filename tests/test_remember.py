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
    def delete(self): self.op = "delete"; return self
    def insert(self, row): self.op, self.row = "insert", {"created_at": len(self.rows), **row}; return self
    def eq(self, k, v): self.filters.append(lambda r: r[k] == v); return self
    def gt(self, k, v): self.filters.append(lambda r: r[k] > v); return self

    def execute(self):
        if self.op == "insert":
            self.rows.append(self.row)
            return NS(data=[self.row])
        hit = [r for r in self.rows if all(f(r) for f in self.filters)]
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

    def verify(token, _type):
        state["sb_user"] = {"id": token.split("@")[0]}
    monkeypatch.setattr(auth, "verify_email_link", verify)
    return NS(rows=rows, state=state, cookies=cookies)


def new_visit(env):
    env.state.clear()


def test_login_is_remembered_and_only_a_hash_is_stored(env):
    assert remember.remember("u1")
    code = env.state["_keep_code"]
    assert remember.CODE_RE.match(code) and code in env.state[remember.SCRIPT_KEY]
    assert code not in str(env.rows) and env.rows[0]["token_hash"] == remember._hash(code)
    env.cookies["c"] = code
    new_visit(env)
    assert remember.restore() and env.state["sb_user"]["id"] == "u1"


def test_logout_ends_it(env):
    remember.remember("u1")
    env.cookies["c"] = env.state["_keep_code"]
    remember.forget()
    assert env.rows == [] and "Max-Age=0" in env.state[remember.SCRIPT_KEY]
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
    assert remember.remember("u1") is False and remember.SCRIPT_KEY not in env.state
    env.cookies["c"] = "x" * 43
    assert remember.restore() is False
