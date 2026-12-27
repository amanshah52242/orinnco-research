"""Saving Laboratory Tools results (per user, Supabase table lab_results) and equipment enquiries.

If the table is not there yet (migration not run) or the user is not signed in, results are
kept for this browser session only, and the user can still download them.
"""
import json
import logging

import pandas as pd
import streamlit as st

log = logging.getLogger("orinnco.labtools")
TABLE = "lab_results"
LOCAL = "labtools_local_results"


def _user_id():
    return (st.session_state.get("sb_user") or {}).get("id")


def _jsonable(x):
    return json.loads(json.dumps(x, default=str))


def result_record(m, sample, values, res, title=""):
    table = res.get("table")
    if isinstance(table, pd.DataFrame):
        table = table.to_dict("records")
    return {
        "machine_id": m["id"], "machine_name": m["name"], "sample": sample, "settings": _jsonable(values),
        "headline": res["headline"][:300], "verdict": res["verdict"][1][:500],
        "metrics": _jsonable([[a, b] for a, b in res.get("metrics", [])]), "result_table": _jsonable(table or []),
        "notes": _jsonable(res.get("notes", [])), "title": (title or f"{m['name']} test")[:150],
    }


def save_result(m, sample, values, res, title=""):
    """Returns (saved_to_account, message)."""
    rec = result_record(m, sample, values, res, title)
    uid = _user_id()
    if uid:
        try:
            from core.auth import get_authenticated_supabase_client
            client = get_authenticated_supabase_client()
            client.table(TABLE).insert(dict(rec, user_id=uid)).execute()
            return True, "Saved to your account. Find it under 'My saved results'."
        except Exception as e:  # table missing or network problem
            log.warning("lab result not saved to Supabase: %s", e)
    rec["created_at"] = pd.Timestamp.now("UTC").strftime("%Y-%m-%d %H:%M UTC")
    rec["id"] = f"local-{len(st.session_state.get(LOCAL, []))}"
    st.session_state.setdefault(LOCAL, []).insert(0, rec)
    msg = "Saved for this session. Sign in to keep results in your account." if not uid else \
        "Saved for this session (account storage is not ready yet). Download it to keep a copy."
    return False, msg


def list_results(machine_id=None, limit=100):
    rows = []
    if _user_id():
        try:
            from core.auth import get_authenticated_supabase_client
            q = get_authenticated_supabase_client().table(TABLE).select("*").order("created_at", desc=True).limit(limit)
            if machine_id:
                q = q.eq("machine_id", machine_id)
            rows = q.execute().data or []
        except Exception as e:
            log.warning("could not list lab results: %s", e)
    local = [r for r in st.session_state.get(LOCAL, []) if not machine_id or r["machine_id"] == machine_id]
    return local + rows


def delete_result(row_id):
    if str(row_id).startswith("local-"):
        st.session_state[LOCAL] = [r for r in st.session_state.get(LOCAL, []) if r["id"] != row_id]
        return
    from core.auth import get_authenticated_supabase_client
    get_authenticated_supabase_client().table(TABLE).delete().eq("id", row_id).execute()


def report_text(rec):
    lines = [f"ORINNCO Research · Virtual Laboratory result", "=" * 46, f"Machine: {rec['machine_name']}",
             f"Sample: {rec.get('sample') or '-'}", f"Date: {str(rec.get('created_at') or pd.Timestamp.now())[:16]}", "",
             f"Result: {rec['headline']}", f"Verdict: {rec['verdict']}", "", "Settings:"]
    lines += [f"  - {k}: {v}" for k, v in (rec.get("settings") or {}).items()]
    if rec.get("metrics"):
        lines += ["", "Measurements:"] + [f"  - {a}: {b}" for a, b in rec["metrics"]]
    if rec.get("result_table"):
        lines += ["", "Data table:"] + ["  " + " | ".join(f"{k}: {v}" for k, v in row.items()) for row in rec["result_table"]]
    if rec.get("notes"):
        lines += ["", "Notes:"] + [f"  - {n}" for n in rec["notes"]]
    lines += ["", "This is a learning simulation from orinnco.com, not a real laboratory report."]
    return "\n".join(lines)


def save_enquiry(data):
    from core.auth import get_supabase_client
    from postgrest.types import ReturnMethod
    get_supabase_client().table("equipment_enquiries").insert(data, returning=ReturnMethod.minimal).execute()
