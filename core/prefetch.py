"""Asks the database for everything a page load needs in one go, instead of one question after another.

A refresh used to wait for about ten answers in a row. Here the same rows are read at the same time and put in the
caches that the ordinary functions use. If anything fails, that cache stays empty and the ordinary function asks itself."""
import concurrent.futures as cf
import logging
import time

import requests
import streamlit as st

log = logging.getLogger("orinnco.prefetch")
WAIT = 4


@st.cache_resource(show_spinner=False)
def _tools():
    http = requests.Session()
    http.mount("https://", requests.adapters.HTTPAdapter(pool_connections=4, pool_maxsize=24))
    return cf.ThreadPoolExecutor(16, thread_name_prefix="prefetch"), http


def _call(method, path, **kwargs):
    from core.billing import _secret
    key = _secret("SUPABASE_SERVICE_ROLE_KEY")
    resp = _tools()[1].request(method, _secret("SUPABASE_URL").rstrip("/") + path, timeout=WAIT,
                               headers={"apikey": key, "Authorization": f"Bearer {key}"}, **kwargs)
    resp.raise_for_status()
    return resp.json() if resp.content else None


def insert_later(table, row):
    """Save a row that nobody waits for (for example 'machine opened')."""
    def work():
        try:
            _call("POST", f"/rest/v1/{table}", json=row)
        except Exception as exc:
            log.info("%s row not saved: %s", table, type(exc).__name__)
    _tools()[0].submit(work)


def _avatar(uid):
    from core.profile_store import AVATAR_BUCKET, AVATAR_FILE, URL_LIFETIME, _avatar_path
    files = _call("POST", f"/storage/v1/object/list/{AVATAR_BUCKET}", json={"prefix": uid, "limit": 100, "offset": 0}) or []
    if not any(f.get("name") == AVATAR_FILE for f in files):
        return None
    signed = _call("POST", f"/storage/v1/object/sign/{AVATAR_BUCKET}/{_avatar_path(uid)}", json={"expiresIn": URL_LIFETIME})
    from core.billing import _secret
    return _secret("SUPABASE_URL").rstrip("/") + "/storage/v1/" + signed["signedURL"].lstrip("/")


def start(uid, email):
    """Send all questions about this user. Nothing is shown or stored before finish()."""
    from core.auth import clean_email
    from core.billing import _month_start
    mine = {"user_id": f"eq.{uid}"}
    email = clean_email(email or "").replace("\\", "").replace('"', "")
    month = _month_start().isoformat()
    asks = {
        "plan": lambda: _call("GET", "/rest/v1/subscriptions", params={**mine, "select": "*", "limit": 1}),
        "member": lambda: _call("GET", "/rest/v1/college_members",
                                params={"select": "*,college:colleges(*)", "or": f'(user_id.eq.{uid},email.eq."{email}")', "limit": 5}),
        "notes": lambda: _call("GET", "/rest/v1/college_notifications",
                               params={**mine, "select": "*", "order": "created_at.desc", "limit": 100}),
        "notices": lambda: _call("GET", "/rest/v1/user_notices",
                                 params={**mine, "select": "id,kind,message,created_at", "dismissed_at": "is.null",
                                         "order": "created_at.desc", "limit": 5}),
        "avatar": lambda: _avatar(uid),
        "credits": lambda: _call("GET", "/rest/v1/user_activity",
                                 params={**mine, "select": "kind", "created_at": f"gte.{month}", "limit": 5000}),
    }
    pool = _tools()[0]
    return {"uid": uid, "month": month, "jobs": {name: pool.submit(ask) for name, ask in asks.items()}}


def finish(job):
    """Fill this session's caches. Only call it when the signed-in user is really job['uid']."""
    from core import billing, college, profile_store
    uid, now, got = job["uid"], time.time(), {}
    end = now + WAIT
    for name, future in job["jobs"].items():
        try:
            got[name] = future.result(timeout=max(0.05, end - time.time()))
        except Exception as exc:
            log.info("%s not read ahead: %s", name, type(exc).__name__)
    s, plan_until = st.session_state, now + billing.PLAN_CACHE_SECONDS
    if "plan" in got:
        s["plan_cache"] = {"user": uid, "row": (got["plan"] or [None])[0], "until": plan_until}
    if "member" in got:
        row = next((r for r in got["member"] if r.get("user_id") == uid), None)
        if row or not got["member"]:   # an invitation that is not linked yet is left to my_membership()
            room = row.pop("college", None) if row else None
            s[college.MEMBER_CACHE] = {"user": uid, "value": {"member": row, "college": room} if room else None,
                                       "until": now + college.CACHE_SECONDS}
    if "notes" in got:
        s[college.NOTES_CACHE] = {"user": uid, "rows": got["notes"], "until": now + college.NOTES_SECONDS}
    if "notices" in got:
        s["notice_cache"] = {"user": uid, "rows": got["notices"], "until": plan_until}
    if "avatar" in got:
        s["avatar_cache"] = {"user": uid, "url": got["avatar"], "expires": now + profile_store.URL_LIFETIME - 600}
    if "credits" in got:
        used = sum(1 for r in got["credits"] if r.get("kind") in billing.CREDIT_KINDS)
        s[billing.CREDIT_CACHE] = {"user": uid, "month": job["month"], "used": used, "until": now + 60}


def load():
    """After an ordinary sign-in: read everything ahead once."""
    user = st.session_state.get("sb_user")
    if not user or (st.session_state.get("plan_cache") or {}).get("user") == user["id"]:
        return
    try:
        finish(start(user["id"], user.get("email")))
    except Exception as exc:
        log.info("nothing read ahead: %s", type(exc).__name__)
