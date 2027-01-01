"""College screens, shown inside the Institutional page (core/institution_ui.py).

- The header button text for people of a college.
- The owner's view: every college, add a college with its two admins, change seats / dates /
  admins, open any college's dashboard, and activity across ORINNCO.
- A college admin's dashboard (Dean, HOD or Lab instructor): students, homework and classwork,
  submissions with grades and feedback, and each student's activity.
- A student's view: their tasks, an "Open machine" button, and their submissions.
- Joining a college with its link or code, and a sample dashboard for visitors.
- The "Submit to my college" box under a machine test result.
"""
import datetime as dt
import json
import logging
import re
import uuid
from collections import Counter
from urllib.parse import quote

import pandas as pd
import streamlit as st

from core import billing, college as C, college_brand as B, college_engage as E, keep_place
from core.college import ACTIVITY_LABELS, ADMIN_ROLES, KIND_LABELS, ROLE_LABELS, TIERS, CollegeError

OWNER_CACHE = "college_owner_ok"

CSS = """
<style>
.st-key-orinnco_subbtns { justify-content: center !important; flex-wrap: wrap !important; gap: 12px !important; }
.st-key-orinnco_subbtns > div { flex: 0 0 auto !important; width: auto !important; min-width: 0 !important; }
.st-key-orinnco_college { align-items: center !important; margin: 0 0 4px; width: 250px !important; }
.st-key-orinnco_college > div { width: 250px !important; }
.st-key-orinnco_college button {
    box-sizing: border-box !important; width: 250px !important; min-width: 250px !important; max-width: 250px !important;
    height: 36px !important; min-height: 36px !important; max-height: 36px !important;
    border-radius: 999px !important; padding: 4px 12px !important;
    font-size: 0.875rem !important; line-height: 1.2 !important; white-space: nowrap !important;
    background: linear-gradient(90deg, #0e7490, #6d28d9) !important; color: #fff !important; font-weight: 700 !important;
    border: 1px solid rgba(125,211,252,0.6) !important; box-shadow: 0 4px 18px rgba(56,189,248,0.35);
}
.cp-card { border: 1px solid rgba(56,189,248,0.35); border-radius: 14px; padding: 14px 18px; margin: 4px 0 12px;
    background: linear-gradient(135deg, rgba(14,116,144,0.18), rgba(109,40,217,0.14)); }
.cp-card h3 { margin: 0 0 4px; }
.cp-muted { color: #94a3b8; font-size: 0.9rem; }
.cp-badge { display: inline-block; padding: 1px 10px; margin-right: 6px; border-radius: 999px; font-size: 0.78rem;
    border: 1px solid #2b3550; background: #13203d; color: #bae6fd; }
.cp-badge.hw { background: #1e1b4b; border-color: #6366f1; color: #c7d2fe; }
.cp-badge.cw { background: #052e16; border-color: #22c55e; color: #bbf7d0; }
.cp-badge.late { background: #450a0a; border-color: #ef4444; color: #fecaca; }
.cp-code { font-family: monospace; font-size: 1.25rem; letter-spacing: 3px; color: #fde68a; }

/* ---------- Engaging dashboard (students and teachers) ---------- */
.ce-hero { display: flex; gap: 22px; align-items: center; justify-content: space-between; flex-wrap: wrap;
    border-radius: 20px; padding: 22px 26px; margin: 4px 0 14px; position: relative; overflow: hidden;
    background: radial-gradient(circle at 85% 20%, rgba(167,139,250,.35), transparent 45%),
                linear-gradient(120deg, #0b1e3f, #1e1b4b 60%, #3b0764);
    border: 1px solid rgba(125,211,252,.35); box-shadow: 0 10px 40px rgba(76,29,149,.35); }
.ce-hero > div:first-child { flex: 1 1 320px; min-width: 0; }
.ce-kicker { color: #7dd3fc; font-size: 11px; font-weight: 800; letter-spacing: 3px; text-transform: uppercase; }
.ce-hello { color: #fff; font-size: 30px; font-weight: 900; margin: 4px 0 2px; }
.ce-sub { color: #e9d5ff; font-size: 15px; font-weight: 700; }
.ce-xp { width: min(420px, 70vw); height: 12px; border-radius: 999px; background: rgba(255,255,255,.12); margin: 12px 0 6px; overflow: hidden; }
.ce-xp > div { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #22d3ee, #a78bfa, #f472b6);
    box-shadow: 0 0 14px rgba(167,139,250,.8); }
.ce-xp-text { color: #cbd5f5; font-size: 12.5px; }
.ce-ring { --p: 0; width: 118px; height: 118px; border-radius: 50%; display: grid; place-items: center; text-align: center;
    background: conic-gradient(#22d3ee calc(var(--p) * 1%), rgba(255,255,255,.12) 0); flex: 0 0 auto; }
.ce-ring > div { width: 92px; height: 92px; border-radius: 50%; background: #120f2e; display: grid; place-content: center; }
.ce-ring b { color: #fff; font-size: 24px; line-height: 1; } .ce-ring small { color: #a5b4fc; font-size: 10.5px; letter-spacing: 1px; }
.ce-tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin: 0 0 14px; }
.ce-tiles.five { grid-template-columns: repeat(5, minmax(0, 1fr)); }
.ce-tiles.six { grid-template-columns: repeat(3, minmax(0, 1fr)); }
@media (max-width: 640px) { .ce-tiles.five, .ce-tiles.six { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.ce-tile { border-radius: 16px; padding: 14px 16px; border: 1px solid rgba(148,163,184,.25);
    background: linear-gradient(145deg, rgba(15,23,42,.92), rgba(30,27,75,.85)); }
.ce-tile .ic { font-size: 22px; } .ce-tile .v { color: #fff; font-size: 26px; font-weight: 900; line-height: 1.15; }
.ce-tile .l { color: #94a3b8; font-size: 11.5px; font-weight: 700; letter-spacing: 1px; text-transform: uppercase; }
.ce-tile.fire { border-color: rgba(251,146,60,.55); background: linear-gradient(145deg, rgba(67,20,7,.9), rgba(30,27,75,.85)); }
.ce-tile.gold { border-color: rgba(250,204,21,.55); background: linear-gradient(145deg, rgba(66,32,6,.9), rgba(30,27,75,.85)); }
.ce-tile.cyan { border-color: rgba(34,211,238,.5); } .ce-tile.pink { border-color: rgba(244,114,182,.5); }
.ce-card { border-radius: 16px; padding: 16px 18px; margin-bottom: 10px; border: 1px solid rgba(125,211,252,.3);
    background: linear-gradient(135deg, rgba(14,116,144,.22), rgba(109,40,217,.18)); }
.ce-card h4 { margin: 0 0 4px; color: #fff; } .ce-card .m { color: #cbd5f5; font-size: 13.5px; }
.ce-card.done { border-color: rgba(34,197,94,.55); background: linear-gradient(135deg, rgba(5,46,22,.7), rgba(30,27,75,.6)); }
.ce-pill { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 800; margin-right: 6px;
    background: rgba(250,204,21,.16); color: #fde68a; border: 1px solid rgba(250,204,21,.45); }
.ce-pill.red { background: rgba(239,68,68,.16); color: #fecaca; border-color: rgba(239,68,68,.5); }
.ce-pill.green { background: rgba(34,197,94,.16); color: #bbf7d0; border-color: rgba(34,197,94,.5); }
.ce-row { display: flex; align-items: center; gap: 12px; padding: 9px 14px; border-radius: 12px; margin-bottom: 6px;
    background: rgba(255,255,255,.04); border: 1px solid rgba(148,163,184,.18); }
.ce-row .rk { width: 34px; text-align: center; font-size: 18px; font-weight: 900; color: #a5b4fc; }
.ce-row .nm { flex: 1; color: #e2e8ff; font-weight: 700; } .ce-row .pt { color: #fde68a; font-weight: 900; }
.ce-row.me { border-color: #22d3ee; background: rgba(34,211,238,.10); box-shadow: 0 0 0 1px rgba(34,211,238,.35); }
.ce-badges { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }
.ce-badge { border-radius: 16px; padding: 14px 10px; text-align: center; border: 1px solid rgba(250,204,21,.5);
    background: linear-gradient(160deg, rgba(120,53,15,.55), rgba(76,29,149,.45)); }
.ce-badge .i { font-size: 34px; } .ce-badge b { display: block; color: #fff; margin-top: 4px; }
.ce-badge small { color: #cbd5f5; font-size: 11.5px; }
.ce-badge.locked { filter: grayscale(1); opacity: .45; border-color: rgba(148,163,184,.3); background: rgba(255,255,255,.03); }
.ce-heat { display: flex; gap: 5px; margin: 6px 0 4px; }
.ce-col { display: flex; flex-direction: column; gap: 5px; }
.ce-cell { width: 18px; height: 18px; border-radius: 5px; background: rgba(255,255,255,.07); }
.ce-cell.l1 { background: #164e63; } .ce-cell.l2 { background: #0e7490; } .ce-cell.l3 { background: #22d3ee; }
.ce-cell.l4 { background: #a78bfa; box-shadow: 0 0 8px rgba(167,139,250,.8); }
.ce-bar { height: 9px; border-radius: 999px; background: rgba(255,255,255,.1); overflow: hidden; margin: 4px 0 2px; }
.ce-bar > div { height: 100%; background: linear-gradient(90deg, #22d3ee, #a78bfa); border-radius: 999px; }
.ce-muted { color: #94a3b8; font-size: 12.5px; }
.cp-logo { pointer-events: none; flex: 0 0 auto; width: 96px; height: 96px; object-fit: contain; background: #fff; border-radius: 16px; padding: 8px; }
.ce-hero > .cp-logo + div { flex: 1 1 320px; min-width: 0; }

/* ---------- Teacher and student workspace refinement ---------- */
.ce-workspace-head { display:flex; align-items:flex-end; justify-content:space-between; gap:14px; flex-wrap:wrap;
    padding:4px 0 13px; margin:8px 0 14px; border-bottom:1px solid rgba(125,211,252,.18); }
.ce-workspace-head h3 { margin:0; color:#f8fafc; font-size:20px; letter-spacing:-.4px; }
.ce-workspace-head p { margin:4px 0 0; color:#94a3b8; font-size:12.5px; }
.ce-workspace-tag { display:inline-flex; align-items:center; gap:6px; padding:6px 11px; border-radius:999px;
    border:1px solid rgba(56,189,248,.3); background:rgba(14,116,144,.14); color:#bae6fd; font-size:11px; font-weight:800; }
.ce-task-create { border:1px solid rgba(56,189,248,.28); border-radius:18px; padding:4px 12px;
    background:linear-gradient(135deg,rgba(8,47,73,.22),rgba(49,46,129,.16)); margin:10px 0 16px; }
.ce-task-card { border:1px solid rgba(125,211,252,.22); border-radius:17px; padding:16px 18px; margin:10px 0;
    background:linear-gradient(145deg,rgba(15,23,42,.92),rgba(20,29,61,.86)); }
.ce-task-card:hover { border-color:rgba(34,211,238,.55); box-shadow:0 8px 24px rgba(2,8,23,.18); }
.ce-task-meta { display:flex; flex-wrap:wrap; gap:7px; margin:8px 0; color:#a5b4fc; font-size:11.5px; }
.ce-task-meta span { border:1px solid rgba(148,163,184,.2); border-radius:999px; padding:4px 9px; background:rgba(255,255,255,.035); }
.ce-task-progress { height:7px; background:rgba(148,163,184,.15); border-radius:999px; overflow:hidden; margin:8px 0 4px; }
.ce-task-progress div { height:100%; background:linear-gradient(90deg,#22d3ee,#818cf8); border-radius:999px; }
.ce-student-intro { color:#cbd5e1; font-size:13px; margin:-4px 0 12px; }
div[data-testid="stTabs"] button { border-radius:11px 11px 0 0; font-weight:700; }
div[data-testid="stForm"] { border:1px solid rgba(125,211,252,.18); border-radius:16px; padding:16px; background:rgba(15,23,42,.32); }
div[data-testid="stExpander"] { border-color:rgba(125,211,252,.2); border-radius:14px; }
@media(max-width:640px) {
 .ce-task-card { padding:13px; }
 .ce-workspace-head h3 { font-size:18px; }
}

/* ---------- Institutional workspace polish ---------- */
.ce-hero {
    min-height: 174px; padding: 26px 30px; border-radius: 22px;
    background:
      radial-gradient(ellipse at 82% 18%, rgba(34,211,238,.22), transparent 34%),
      radial-gradient(ellipse at 100% 100%, rgba(167,139,250,.22), transparent 42%),
      linear-gradient(118deg, #08172f 0%, #111c43 52%, #25134d 100%);
    border-color: rgba(125,211,252,.28);
    box-shadow: 0 16px 42px rgba(2,8,23,.28), inset 0 1px 0 rgba(255,255,255,.07);
}
.ce-kicker { letter-spacing: 2.4px; font-size: 10px; }
.ce-hello { font-size: clamp(25px, 3vw, 34px); letter-spacing: -.7px; line-height: 1.15; }
.ce-sub { color: #dbeafe; font-size: 13.5px; font-weight: 600; margin-top: 7px; }
.ce-xp { max-width: 480px; height: 8px; background: rgba(255,255,255,.13); }
.ce-ring { width: 108px; height: 108px; background: conic-gradient(#22d3ee calc(var(--p) * 1%), rgba(255,255,255,.10) 0); }
.ce-ring > div { width: 84px; height: 84px; background: #0c1633; }
.ce-tiles { gap: 13px; margin: 14px 0 20px; }
.ce-tile {
    min-height: 116px; padding: 17px 18px; border-radius: 17px;
    background: linear-gradient(145deg, rgba(15,23,42,.96), rgba(21,31,65,.92));
    box-shadow: 0 7px 20px rgba(2,8,23,.14), inset 0 1px 0 rgba(255,255,255,.045);
    transition: transform .18s ease, border-color .18s ease;
}
.ce-tile:hover { transform: translateY(-2px); border-color: rgba(125,211,252,.65); }
.ce-tile .ic { font-size: 20px; margin-bottom: 8px; }
.ce-tile .v { font-size: clamp(23px, 2vw, 28px); letter-spacing: -.5px; }
.ce-tile .l { font-size: 10px; letter-spacing: .9px; line-height: 1.4; }
.ce-card { border-radius: 17px; padding: 18px 20px; }
.ce-row { border-radius: 13px; padding: 11px 14px; }
.ce-section-head {
    display:flex; align-items:flex-end; justify-content:space-between; gap:12px; flex-wrap:wrap;
    margin: 2px 0 15px; padding: 0 0 12px;
    border-bottom: 1px solid rgba(148,163,184,.18);
}
.ce-section-head h3 { margin:0; color:#f8fafc; font-size:19px; letter-spacing:-.35px; }
.ce-section-head p { margin:3px 0 0; color:#94a3b8; font-size:12.5px; }
.stTabs [data-baseweb="tab-list"] {
    gap: 7px; padding: 7px; border-radius: 15px;
    background: rgba(15,23,42,.58); border: 1px solid rgba(148,163,184,.16);
}
.stTabs [data-baseweb="tab"] {
    border-radius: 10px; padding: 9px 13px; height: auto;
    color: #aab8d0; font-weight: 650;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(110deg, rgba(14,116,144,.38), rgba(109,40,217,.34));
    color: #f8fafc !important;
}
.stTabs [data-baseweb="tab-highlight"] { background: #22d3ee; height: 2px; }
div[data-testid="stDataFrame"] { border: 1px solid rgba(148,163,184,.18); border-radius: 13px; overflow: hidden; }
div[data-testid="stPlotlyChart"], div[data-testid="stVegaLiteChart"] {
    border: 1px solid rgba(148,163,184,.14); border-radius: 15px; padding: 8px;
    background: rgba(15,23,42,.22);
}
@media (max-width: 700px) {
    .ce-hero { padding: 20px; gap: 16px; }
    .ce-ring { width: 84px; height: 84px; }
    .ce-ring > div { width: 66px; height: 66px; }
    .ce-ring b { font-size: 19px; }
    .ce-tiles.six { grid-template-columns: repeat(2, minmax(0,1fr)); }
    .stTabs [data-baseweb="tab-list"] { overflow-x: auto; }
    .stTabs [data-baseweb="tab"] { white-space: nowrap; padding: 8px 10px; }
}


/* Who is where: gold = College Dashboard (admins), green = Student Dashboard */
.who-bar { display:flex; align-items:center; gap:12px; flex-wrap:wrap; border-radius:14px; padding:11px 18px; margin:2px 0 12px;
    font-weight:900; letter-spacing:2px; font-size:17px; }
.who-bar small { margin-left:auto; font-weight:600; letter-spacing:0; font-size:12.5px; }
.who-bar.admin { color:#fde68a; border:1px solid #f59e0b; border-left:8px solid #f59e0b; background:linear-gradient(90deg,#3b2506,#1c1a3a); }
.who-bar.student { color:#a7f3d0; border:1px solid #10b981; border-left:8px solid #10b981; background:linear-gradient(90deg,#053b2c,#0f1f3d); }
.who-bar.admin small { color:#fef3c7; } .who-bar.student small { color:#d1fae5; }
.ce-hero.admin { border-color:rgba(245,158,11,.6);
    background:radial-gradient(ellipse at 88% 15%, rgba(245,158,11,.26), transparent 42%), linear-gradient(118deg,#1b1408,#15193c 55%,#2b1a06); }
.ce-hero.admin .ce-kicker { color:#fcd34d; }
.ce-hero.student { border-color:rgba(16,185,129,.55);
    background:radial-gradient(ellipse at 88% 15%, rgba(16,185,129,.26), transparent 42%), linear-gradient(118deg,#04231c,#0d1f3d 55%,#06302a); }
.ce-hero.student .ce-kicker { color:#6ee7b7; }

/* Compact corner menu for college workspace sections */
.ce-menu-note { color:#94a3b8; font-size:12px; }
div[data-testid="stPopover"] > button {
    border-radius: 12px !important; min-height: 42px !important;
    border: 1px solid rgba(34,211,238,.42) !important;
    background: linear-gradient(110deg, rgba(14,116,144,.28), rgba(109,40,217,.26)) !important;
    color: #e0f2fe !important; font-weight: 750 !important;
}

</style>
"""


# ------------------------------------------------------------------ who is looking
def _me():
    return st.session_state.get("sb_user") or {}


def _is_owner():
    """The ORINNCO owner (Admin panel email, checked with Supabase). Cached for 5 minutes."""
    from core.admin_tools import looks_like_admin, verify_admin
    if not looks_like_admin():
        return False
    cached = st.session_state.get(OWNER_CACHE)
    now = dt.datetime.now().timestamp()
    if cached and cached["email"] == _me().get("email") and now < cached["until"]:
        return cached["ok"]
    ok = verify_admin()
    st.session_state[OWNER_CACHE] = {"email": _me().get("email"), "ok": ok, "until": now + 300}
    return ok


def _name(m):
    return m.get("full_name") or m["email"]


def _who(m):
    """Name with the roll number, for students."""
    return _name(m) + (f" ({m['roll_no']})" if m.get("roll_no") else "")


def _roll_key(m):
    roll = (m.get("roll_no") or "").lower()
    return (roll == "", [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", roll)])


def _machines():
    from core.labdata import MACHINES
    return sorted(MACHINES, key=lambda m: (m["category"], m["name"]))


def _machine_name(mid):
    from core.labdata import BY_ID
    return BY_ID[mid]["name"] if mid in BY_ID else (mid or "")


def _due_text(a):
    if not a.get("due_at"):
        return "No due date"
    return "Due " + C.ist(a["due_at"])


def _is_late(a, sub=None):
    due = C.parse_time(a.get("due_at"))
    if not due:
        return False
    when = C.parse_time(sub["submitted_at"]) if sub else C._now()
    return bool(when and when > due)


def _kind_badge(kind):
    return f'<span class="cp-badge {"hw" if kind == "homework" else "cw"}">{KIND_LABELS.get(kind, kind)}</span>'


# ------------------------------------------------------------------ header button and page (inside /institutional)
def enabled():
    """The owner's switch in Admin > System & controls."""
    return billing._truthy(billing.app_setting("feature_college_portal", "true")) is not False


def role():
    """Who is looking: 'owner', 'admin' (Dean, HOD, lab instructor), 'student' or None."""
    if not _me() or not enabled():
        return None
    mem = C.my_membership()
    if C.is_student_member(mem):  # a college's student is only ever a student here
        return "student"
    if _is_owner():
        return "owner"
    return "admin" if C.is_admin_member(mem) else "student" if C.is_student_member(mem) else None


def header_label():
    """(text, help) of the header button for people of a college; None for everybody else."""
    try:
        who = role()
        if who == "owner":
            return "🏫 Colleges", "All colleges and agreements"
        if who == "admin":
            return "🏛️ College Dashboard", "Your college: students, homework, results and reports"
        if who == "student":
            n = C.pending_count()
            return f"🎓 Student Dashboard · {n}" if n else "🎓 Student Dashboard", f"{n} tasks to do" if n else "Your tasks, points and progress"
    except Exception:
        pass
    return None


def _who_bar(kind, right=""):
    """The first line of both dashboards: nobody should have to guess which one this is."""
    name = "🏛️ COLLEGE DASHBOARD" if kind == "admin" else "🎓 STUDENT DASHBOARD"
    st.markdown(f'<div class="who-bar {kind}">{name}<small>{_esc(right)}</small></div>', unsafe_allow_html=True)


def _tab_title(kind):
    try:   # also in the browser tab
        st.set_page_config(page_title=("College" if kind == "admin" else "Student") + " Dashboard | ORINNCO",
                           page_icon="🏛️" if kind == "admin" else "🎓")
    except Exception:
        pass


def render_dashboard(who, owner_section="🏫 All colleges"):
    """The live workspace: the owner's list, a college admin's dashboard or a student's page."""
    st.markdown(CSS, unsafe_allow_html=True)
    if who == "owner":
        _owner_view(owner_section)
        return
    mem = C.my_membership()
    if who == "student":
        # Clear stale admin profile state before rendering a student session.
        for key in list(st.session_state):
            if str(key).startswith("cp_show_profile_") or str(key).startswith("cp_profile_avatar_"):
                st.session_state.pop(key, None)
        _student_view(mem)
    elif C.college_active(mem["college"]):
        _tab_title("admin")
        _dashboard(mem["college"], actor=mem["member"], owner=False)
    else:
        st.subheader(f"🔒 {mem['college']['name']}")
        st.warning("Your plan is paused or has ended. Your students, homework and results are safe. Open "
                   "**Agreement & payments** above to pay or renew, and this dashboard opens again.")


# ------------------------------------------------------------------ joining a college
def render_join(code=""):
    """Students: join with the college's link (?join=CODE) or by typing the code."""
    college = None
    if code:
        try:
            college = C.college_by_code(code)
        except Exception:
            college = None
        if not college:
            st.warning("This joining link does not work any more. Please ask your teacher for a new one.")
    if college:
        st.markdown(f"### 🎓 Join {_esc(college['name'])}")
    if not _me():
        st.info("Log in or create a free account first. Then you only need your roll number.")
        if st.button("Log in or sign up to join", type="primary", key="cp_join_login"):
            from core.topbar import login_dialog
            login_dialog()
        return
    with st.form("cp_join"):
        if not college:
            code = st.text_input("College code *", placeholder="e.g. K7M2QX9P", max_chars=12)
        roll = st.text_input("Your roll number *", placeholder="e.g. 21BMLT045", max_chars=40)
        if st.form_submit_button("Join my college", type="primary", width="stretch"):
            try:
                joined = C.join_with_code(code, roll)
                st.session_state["auth_flash"] = ("success", f"🎓 You joined {joined['name']}. This is your Student Dashboard.")
                st.query_params.clear()
                st.rerun()
            except CollegeError as exc:
                st.warning(str(exc))
            except Exception:
                st.error("Could not join right now. Please try again.")


def _render_dashboard_preview():
    """Read-only illustrative college dashboard. No real college/student data or actions."""
    st.markdown("### 🏫 College Dashboard · Preview")
    st.caption("Illustrative demo only — sample records, not live student data. All controls are disabled.")
    st.warning("Preview mode · Purchase and activation are required to manage your real college.")
    t_overview, t_students, t_tasks, t_submissions, t_activity, t_admins = st.tabs(
        ["📊 Overview", "👩‍🎓 Students", "📝 Homework & classwork", "📥 Submissions", "📈 Activity", "👥 Admins"]
    )
    with t_overview:
        a, b, c, d = st.columns(4)
        a.metric("Student seats", "1 / 100")
        b.metric("Assignments", "3")
        c.metric("Submissions", "2")
        d.metric("Active students", "1")
        st.markdown("**College workspace at a glance**")
        st.progress(0.01, text="1 of 100 student seats used · demo")
        st.info("The real Overview shows your plan, seat usage, student activity, pending submissions and college validity.")
    with t_students:
        st.markdown("**Manage student access**")
        st.dataframe(pd.DataFrame([
            {"Student": "Aarav Sharma", "Email": "aarav@example.edu", "Roll no.": "BIO2026001", "Class": "B.Sc. Biochemistry", "Status": "Joined"},
            {"Student": "Priya Verma", "Email": "priya@example.edu", "Roll no.": "BIO2026002", "Class": "B.Sc. Biochemistry", "Status": "Invitation pending"},
            {"Student": "Rahul Singh", "Email": "rahul@example.edu", "Roll no.": "BIO2026003", "Class": "B.Sc. Biotechnology", "Status": "Joined"},
        ]), hide_index=True, width="stretch")
        st.markdown("**How students are added**")
        st.markdown("1. Open **Students → Add students**.\n2. Enter each student's name, email and roll number, or paste a list in bulk.\n3. Send the invitation. Students who already have ORINNCO accounts are linked immediately; others are linked when they sign up with the same email.\n4. Share the college join code so students can join themselves, subject to available seats.")
        st.button("＋ Add student (Preview)", disabled=True, key="cp_preview_add_student")
    with t_tasks:
        st.markdown("**Create and assign learning tasks**")
        st.dataframe(pd.DataFrame([
            {"Type": "Homework", "Title": "Microscope parts & functions", "Class": "B.Sc. Biochemistry", "Due": "26 Dec 2026", "Status": "Open"},
            {"Type": "Classwork", "Title": "pH meter practical", "Class": "All students", "Due": "28 Dec 2026", "Status": "Open"},
            {"Type": "Homework", "Title": "Centrifugation principles", "Class": "B.Sc. Biotechnology", "Due": "30 Dec 2026", "Status": "Open"},
        ]), hide_index=True, width="stretch")
        st.markdown("**Process**")
        st.markdown("1. Choose **Homework** or **Classwork**.\n2. Add a title, instructions and target class.\n3. Select a virtual lab machine when it is a practical task.\n4. Set a due date and publish. Students see the task in their College area.")
        st.button("＋ Create assignment (Preview)", disabled=True, key="cp_preview_create_task")
    with t_submissions:
        st.dataframe(pd.DataFrame([
            {"Student": "Aarav Sharma", "Assignment": "pH meter practical", "Submitted": "23 Dec 2026", "Grade": "Pending review"},
            {"Student": "Priya Verma", "Assignment": "Microscope parts & functions", "Submitted": "23 Dec 2026", "Grade": "A"},
        ]), hide_index=True, width="stretch")
        st.markdown("Teachers open a submission to inspect the student's answer or actual virtual-lab result, then add a grade and feedback.")
        st.button("Review submission (Preview)", disabled=True, key="cp_preview_review")
    with t_activity:
        st.dataframe(pd.DataFrame([
            {"Student": "Aarav Sharma", "Last active": "Today", "Tests run (7 days)": 5, "Machines practised": 3},
            {"Student": "Priya Verma", "Last active": "Yesterday", "Tests run (7 days)": 2, "Machines practised": 2},
        ]), hide_index=True, width="stretch")
        st.caption("The live dashboard tracks real student activity, practicals, tests and submissions.")
        st.markdown("**📄 Every month:** a report as PDF, and day-by-day practical attendance for Excel.")
    with t_admins:
        st.markdown("**Two college administrator roles**")
        st.markdown("- **Dean / Primary Admin:** manages the college workspace, students and academic tasks.\n- **HOD / Lab Instructor:** supports student management, practical assignments and submission review.")
        st.info("Admin accounts are provisioned by ORINNCO during college activation.")
    st.caption("This preview is illustrative. Your live workspace is configured for the exact seat count you purchase.")


def render_preview():
    st.markdown("#### See how the College Dashboard works")
    st.write("Explore the sample workspace before purchasing. Previewing is free and does not create or change any real records.")
    if st.button("👀 Preview College Dashboard", type="primary", key="cp_open_dashboard_preview"):
        st.session_state["cp_show_dashboard_preview"] = True
    if st.session_state.get("cp_show_dashboard_preview"):
        _render_dashboard_preview()


# ------------------------------------------------------------------ owner
def _owner_view(section="🏫 All colleges"):
    """Owner-only workspace sections, selected by the top Institutional menu."""
    if section == "💳 Subscription & Billing Matrix":
        _subscription_billing_matrix()
        return
    if section == "📋 Records":
        st.markdown("### 📋 ORINNCO records")
        _records()
        return
    if section == "📈 Activity across ORINNCO":
        st.markdown("### 📈 Activity across ORINNCO")
        _all_activity()
        return

    rows = C.college_overview_rows()
    if section == "⚙️ Owner controls":
        st.markdown("### ⚙️ Owner controls")
        if not rows:
            st.info("No active college workspaces are available to manage yet.")
            return
        names = [r["college"]["name"] for r in rows]
        i = st.selectbox("Select a college to manage", range(len(rows)),
                         format_func=names.__getitem__, key="cp_owner_controls_pick")
        college = rows[i]["college"]
        st.caption(f"Manage access, seats, validity, administrators and deletion for **{college['name']}**.")
        B.render_editor(college, _me().get("email", ""))
        _owner_controls(college)
        return

    # The selected college gets its own screen. Never render its data below the college directory.
    ids = [str(r["college"]["id"]) for r in rows]
    keep_place.bind("open", "cp_owner_open_college", ids, None)
    keep_place.save("open", "cp_owner_open_college", None)
    opened_id = st.session_state.get("cp_owner_open_college")
    opened = next((r for r in rows if str(r["college"]["id"]) == str(opened_id)), None)
    if opened:
        college = opened["college"]
        back_col, title_col = st.columns([1, 4], vertical_alignment="center")
        if back_col.button("← All colleges", key="cp_owner_back_to_colleges"):
            st.session_state.pop("cp_owner_open_college", None)
            st.rerun()
        # The college name is already shown in the dashboard hero; avoid repeating it here.
        _dashboard(college, actor=None, owner=True)
        return

    with st.popover("🏛️  Institution Hub", use_container_width=True):
        st.caption("ORINNCO OWNER WORKSPACE")
        st.markdown("**Institution Hub**")
        st.write("Manage and access all institution workspaces from one place.")
        st.caption(f"{len(rows)} institution workspace(s) available.")

    st.caption("Select a college below to open its dedicated dashboard. College data is shown only inside that college's workspace.")
    if not rows:
        st.info("No colleges yet. They appear here as soon as a college buys College Premium.")
        return
    for idx, row in enumerate(rows):
        college = row["college"]
        with st.container(border=True):
            name_col, detail_col, action_col = st.columns([2.5, 2.4, 1.2], vertical_alignment="center")
            logo = B.logo_html(B.get_brand(college["id"]), college["name"])
            if logo:
                name_col.markdown(logo, unsafe_allow_html=True)
            name_col.markdown(f"**🏫 {_esc(college['name'])}**")
            name_col.caption(f"{TIERS.get(college['tier'], ('College',))[0]} · "
                             f"{'Active' if C.college_active(college) else 'Paused / ended'}")
            detail_col.markdown(f"**{row['students']} / {college['seat_limit']} students**")
            detail_col.caption(f"{row['active_7d']} active this week · {row['pending']} invited · {row['admins']} admins")
            if action_col.button("Open dashboard →", key=f"cp_owner_open_{college['id']}", type="primary", width="stretch"):
                st.session_state["cp_owner_open_college"] = college["id"]
                st.rerun()


def _subscription_billing_matrix():
    """Owner-only overview of ORINNCO plans, entitlements and billing health."""
    from core import country_pricing, institution as I

    st.markdown("### 💳 Subscription & Billing Matrix")
    st.caption("Central view of individual plans, institutional pricing, subscription activity and payment readiness.")

    context = country_pricing.pricing_context()
    currency = context.get("currency", "INR")
    student_price = billing.local_plan_price("student_year", context)
    researcher_price = billing.local_plan_price("researcher_year", context)
    college_price = billing.college_seat_price(context)
    configured = billing.payment_option_added()
    mode = "Test mode" if billing.is_test_mode() else ("Live mode" if configured else "Not configured")

    active_subs = []
    contracts = []
    query_error = None
    if configured:
        try:
            active_subs = billing.service_client().table("subscriptions").select(
                "plan,status,current_period_end"
            ).limit(5000).execute().data or []
        except Exception as exc:
            query_error = "Individual subscription records could not be loaded."
            logging.exception("Owner billing matrix: subscription query failed")
        try:
            contracts = billing.service_client().table("institution_contracts").select(
                "status,kind,seats,added_seats,paid_until,currency,rate"
            ).limit(5000).execute().data or []
        except Exception:
            logging.exception("Owner billing matrix: institution contract query failed")

    now = billing._now()
    active_subs = [r for r in active_subs if r.get("status") == "active" and
                   (not billing._parse_time(r.get("current_period_end")) or
                    billing._parse_time(r.get("current_period_end")) > now)]
    active_individual = sum(1 for r in active_subs if r.get("plan") in ("pro", "researcher"))
    active_students = sum(1 for r in active_subs if r.get("plan") == "pro")
    active_researchers = sum(1 for r in active_subs if r.get("plan") == "researcher")
    active_contracts = [r for r in contracts if r.get("status") == "active" and
                        (not billing._parse_time(r.get("paid_until")) or
                         billing._parse_time(r.get("paid_until")) > now)]
    active_seats = sum(int(r.get("seats") or 0) + int(r.get("added_seats") or 0)
                       for r in active_contracts)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Active individual plans", f"{active_individual:,}")
    m2.metric("Student subscriptions", f"{active_students:,}")
    m3.metric("Researcher subscriptions", f"{active_researchers:,}")
    m4.metric("Active institutional seats", f"{active_seats:,}")

    left, right = st.columns(2)
    with left:
        st.markdown("#### Payment gateway")
        st.markdown(f"**Razorpay:** {'🟢 Configured' if configured else '🟠 Not configured'}")
        st.caption(f"Environment: {mode}")
        st.caption("API credentials are never displayed here.")
    with right:
        st.markdown("#### Billing data")
        st.markdown(f"**Individual subscriptions:** {len(active_subs):,} active")
        st.markdown(f"**Institution agreements:** {len(contracts):,} total · {len(active_contracts):,} active")
        if query_error:
            st.warning(query_error)
        if not configured:
            st.info("Add Razorpay Key ID, Razorpay Key Secret and Supabase Service Role Key in Streamlit Secrets to enable paid checkout and live billing records.")

    st.divider()
    st.markdown("#### Individual subscription matrix")
    india = {"country": "IN", "currency": "INR", "rate": 1.0}
    abroad = {"country": country_pricing.UNKNOWN, "currency": "INR", "rate": 1.0}

    def yearly(plan_id, where):
        return country_pricing.format_price(billing.local_plan_price(plan_id, where), "INR")
    plans = [
        {"Plan": "Free", "India price": "₹0", "International base": "₹0",
         "Labs": f"{billing.free_lab_credits()} monthly credits", "3D practicals": "Limited",
         "Research suite": "Basic access", "AI Research Assistant": "No"},
        {"Plan": "Student", "India price": yearly("student_year", india) + "/year", "International base": yearly("student_year", abroad) + "/year",
         "Labs": "All 182 lab machines", "3D practicals": "Guided 3D practicals",
         "Research suite": "Not included", "AI Research Assistant": "No"},
        {"Plan": "Researcher / College Student", "India price": yearly("researcher_year", india) + "/year", "International base": yearly("researcher_year", abroad) + "/year",
         "Labs": "All 182 lab machines", "3D practicals": "All guided practicals",
         "Research suite": "Full research & bioinformatics suite", "AI Research Assistant": "Included"},
    ]
    st.dataframe(pd.DataFrame(plans), hide_index=True, width="stretch")
    st.caption("International base prices are converted into supported local currencies at checkout. Country-based pricing rules apply.")

    st.markdown("#### Institutional billing matrix")
    st.dataframe(pd.DataFrame([
        {"Item": "College seat", "India rate": yearly(billing.COLLEGE_SEAT_PLAN, india) + " / student / year",
         "International base": yearly(billing.COLLEGE_SEAT_PLAN, abroad) + " / student / year", "Billing": "Per licensed student seat"},
        {"Item": "1-year agreement", "Discount": "0%", "Payment schedule": "One annual payment",
         "Renewal": "Renew annually"},
        {"Item": "2-year agreement", "Discount": "8% on full advance", "Payment schedule": "Yearly or full advance",
         "Renewal": "Annual renewal if yearly billing"},
        {"Item": "3-year agreement", "Discount": "10% on full advance", "Payment schedule": "Yearly or full advance",
         "Renewal": "Annual renewal if yearly billing"},
    ]), hide_index=True, width="stretch")
    st.caption(f"Current detected region: {context.get('country', '—')} · Current display currency: {currency} · "
               f"Indicative current-region rates: Student {country_pricing.format_price(student_price, currency)}/year, "
               f"Researcher {country_pricing.format_price(researcher_price, currency)}/year, "
               f"College {country_pricing.format_price(college_price, currency)}/seat/year.")
    st.caption("Institutional agreement prices are stored per contract. Approved quotations, discounts, taxes and payment schedules remain the source of truth for each college.")

    if contracts:
        st.markdown("#### Institutional agreement status")
        status_counts = {}
        for row in contracts:
            label = str(row.get("status") or "unknown").replace("_", " ").title()
            status_counts[label] = status_counts.get(label, 0) + 1
        st.dataframe(pd.DataFrame([{"Status": k, "Agreements": v}
                                   for k, v in sorted(status_counts.items())]),
                     hide_index=True, width="stretch")
    st.caption("This page is an owner reporting view. It does not change prices, renew subscriptions or collect payments.")


def _records():
    """Owner: every college purchase, every join and every deletion, with CSV downloads."""
    st.caption("A permanent record of who joined ORINNCO through a college. Colleges can only join by paying "
               "for College Premium, and students can only join a college whose plan is active.")
    try:
        orders = (billing.service_client().table("college_plan_orders").select("*")
                  .order("created_at", desc=True).limit(1000).execute().data or [])
    except Exception:
        orders = []
    st.markdown("**💳 College purchases**")
    if orders:
        live = {c["id"] for c in C.list_colleges()}
        from core.payment_reporting import format_payment
        df = pd.DataFrame([{
            "Ordered": C.ist(o.get("created_at"), "%d %b %Y"), "Paid": C.ist(o.get("paid_at"), "%d %b %Y") if o.get("paid_at") else "",
            "College": o.get("institution_name"), "Seats": o.get("seat_limit"), "Amount": format_payment(o),
            "Status": {"pending": "Not paid", "paid": "Paid · needs activation", "activated": "Paid · active",
                       "cancelled": "Cancelled"}.get(o.get("status"), o.get("status")),
            "Workspace": ("Live" if o.get("college_id") in live else "Deleted") if o.get("status") == "activated" else "",
            "Dean / admin": o.get("dean_email"), "Billing email": o.get("buyer_email"), "Order": o.get("reference_id"),
        } for o in orders])
        st.dataframe(df, hide_index=True, width="stretch")
        from core.pdf_export import Doc, download
        download("📄 Download purchases (PDF)", lambda: Doc("College purchases", f"{len(df)} orders", kind="OWNER RECORDS").table(df),
                 "ORINNCO_college_purchases.pdf", key="cp_rec_orders_pdf")
        with st.expander("Spreadsheet file (CSV)"):
            st.download_button("⬇️ Download purchases (CSV)", df.to_csv(index=False).encode(), "orinnco_college_purchases.csv",
                               "text/csv", key="cp_rec_orders")
    else:
        st.caption("No college purchases yet.")
    st.markdown("**🎓 Joins and deletions**")
    try:
        rows = (C._db().table("user_activity").select("*").in_("kind", ["joined_college", "college_deleted"])
                .order("created_at", desc=True).limit(2000).execute().data or [])
    except Exception:
        rows = []
    if rows:
        emails = {u["id"]: e for e, u in C._users_by_email().items()}
        df = pd.DataFrame([{
            "When": C.ist(r.get("created_at")), "What": ACTIVITY_LABELS.get(r["kind"], r["kind"]),
            "Who": emails.get(r.get("user_id"), (r.get("user_id") or "")[:8]), "College / detail": r.get("detail") or "",
        } for r in rows])
        st.dataframe(df, hide_index=True, width="stretch", height=380)
        from core.pdf_export import Doc, download
        download("📄 Download joins (PDF)", lambda: Doc("College joins and deletions", f"{len(df)} records", kind="OWNER RECORDS").table(df),
                 "ORINNCO_college_joins.pdf", key="cp_rec_joins_pdf")
        with st.expander("Spreadsheet file (CSV)"):
            st.download_button("⬇️ Download joins (CSV)", df.to_csv(index=False).encode(), "orinnco_college_joins.csv",
                               "text/csv", key="cp_rec_joins")
    else:
        st.caption("No joins recorded yet.")


def _owner_controls(college):
    with st.expander(f"⚙️ Owner controls for {college['name']}"):
        with st.form(f"cp_edit_{college['id']}"):
            c1, c2, c3 = st.columns(3)
            seats = c1.number_input("Student seats", min_value=1, max_value=100000, value=int(college["seat_limit"]))
            until = c2.date_input("Valid until", value=(C.parse_time(college["valid_until"]) or C._now()).astimezone(C.IST).date())
            status = c3.selectbox("Status", ["active", "paused"], index=0 if college["status"] == "active" else 1,
                                  format_func=str.title)
            name = st.text_input("College name", value=college["name"])
            city = st.text_input("City", value=college.get("city") or "")
            note = st.text_area("Private note", value=college.get("note") or "", height=70)
            if st.form_submit_button("Save changes"):
                try:
                    C.update_college(college, name=name, seat_limit=seats, valid_until=until, status=status, city=city, note=note)
                    st.success("Saved. The Premium of everyone in the college now follows these dates and status.")
                    st.rerun()
                except CollegeError as exc:
                    st.warning(str(exc))
        st.markdown("**Change an admin** (the person who had that admin slot leaves the college)")
        with st.form(f"cp_admin_{college['id']}"):
            a1, a2, a3 = st.columns([1, 2, 2])
            role = a1.selectbox("Admin", ADMIN_ROLES, format_func=ROLE_LABELS.get)
            email = a2.text_input("Email")
            full_name = a3.text_input("Name")
            if st.form_submit_button("Set admin"):
                try:
                    C.set_admin(college, role, email, full_name, by=_me().get("email", ""))
                    st.success(f"{ROLE_LABELS[role]} set to {email}.")
                    st.rerun()
                except CollegeError as exc:
                    st.warning(str(exc))
        if college.get("note"):
            st.caption(f"Note: {college['note']}")
        st.markdown("**🗑️ Delete this college**")
        st.caption("Deletes the college with its members, homework, classwork and submissions. Premium that came "
                   "from the college ends; plans people bought themselves stay. This cannot be undone. "
                   "A record of the deletion stays in Records.")
        with st.form(f"cp_delete_{college['id']}"):
            typed = st.text_input(f"Type the college name to confirm: {college['name']}")
            if st.form_submit_button("🗑️ Delete college", type="primary"):
                if typed.strip() != college["name"].strip():
                    st.warning("The name does not match, so nothing was deleted.")
                else:
                    try:
                        C.delete_college(college, by=_me().get("email", ""))
                        st.session_state.pop("cp_owner_pick", None)
                        st.success(f"{college['name']} was deleted.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not delete the college: {exc}")


def _all_activity():
    rows = C.all_activity(days=7, limit=500)
    if not rows:
        st.info("No activity in the last 7 days yet. Activity is recorded from now on, when people open machines and run tests.")
        return
    names = {}
    try:
        from core.admin_tools import list_users
        names = {u["id"]: (u.get("name") or u["email"]) for u in list_users()}
    except Exception:
        pass
    colleges = {c["id"]: c["name"] for c in C.list_colleges()}
    st.dataframe(pd.DataFrame([{
        "Time": C.ist(a["created_at"]), "User": names.get(a["user_id"], a["user_id"][:8]),
        "College": colleges.get(a.get("college_id"), "-"), "What": ACTIVITY_LABELS.get(a["kind"], a["kind"]),
        "Machine": _machine_name(a.get("machine_id")), "Detail": a.get("detail") or "",
    } for a in rows]), hide_index=True, width="stretch", height=480)


# ------------------------------------------------------------------ engagement (points, board, badges)
def _esc(value):
    import html
    return html.escape(str(value if value is not None else ""))


def _engagement(college, members=None, activity=None, subs=None, tasks=None):
    """Everything the leaderboard and challenge need for one college (one round of reads)."""
    members = members if members is not None else C.list_members(college["id"])
    students = [m for m in members if m["role"] == "student"]
    activity = activity if activity is not None else C.college_activity(college["id"], days=30)
    subs = subs if subs is not None else C.list_submissions(college["id"])
    tasks = tasks if tasks is not None else C.list_assignments(college["id"])
    tasks_by_id = {t["id"]: t for t in tasks}
    machine_ids = [m["id"] for m in _machines()]
    week = C._now() - dt.timedelta(days=7)
    board_week = E.leaderboard(students, activity, subs, tasks_by_id, college["id"], machine_ids, week)
    board_month = E.leaderboard(students, activity, subs, tasks_by_id, college["id"], machine_ids, None)
    return {"members": members, "students": students, "activity": activity, "subs": subs, "tasks": tasks,
            "tasks_by_id": tasks_by_id, "machine_ids": machine_ids, "week": week,
            "board_week": board_week, "board_month": board_month,
            "challenge": E.challenge_machine(E.today(), college["id"], machine_ids)}


def _board_html(rows, me=None, limit=10, show=None):
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    out, shown = [], set()
    for r in rows[:limit]:
        shown.add(r["user_id"])
        name = show(r) if show else r["name"]
        out.append(f'<div class="ce-row{" me" if r["user_id"] == me else ""}"><div class="rk">{medals.get(r["rank"], r["rank"]) if r["points"] else "–"}</div>'
                   f'<div class="nm">{_esc(name)}{" · you" if r["user_id"] == me else ""}</div><div class="pt">{r["points"]} pts</div></div>')
    mine = next((r for r in rows if r["user_id"] == me), None)
    if mine and me not in shown:
        out.append('<div class="ce-muted" style="text-align:center">⋯</div>')
        out.append(f'<div class="ce-row me"><div class="rk">{mine["rank"]}</div><div class="nm">{_esc(mine["name"])} · you</div>'
                   f'<div class="pt">{mine["points"]} pts</div></div>')
    return "".join(out) or '<div class="ce-muted">No points yet this week. Run a machine test to get on the board!</div>'


def _countdown(a):
    due = C.parse_time(a.get("due_at"))
    if not due:
        return '<span class="ce-pill green">No deadline</span>'
    left = due - C._now()
    if left.total_seconds() < 0:
        return '<span class="ce-pill red">Overdue</span>'
    hours = int(left.total_seconds() // 3600)
    text = f"{hours} h left" if hours < 48 else f"{left.days} days left"
    return f'<span class="ce-pill{" red" if hours < 24 else ""}">⏳ {text}</span>'


# ------------------------------------------------------------------ college dashboard (admins and owner)
def _dashboard(college, actor, owner):
    # Hard role boundary: this admin/owner dashboard must never render for a student,
    # even if another caller accidentally routes a student here.
    if not owner and actor and actor.get("role") == "student":
        mem = C.my_membership(force=True)
        for key in list(st.session_state):
            if str(key).startswith("cp_show_profile_") or str(key).startswith("cp_profile_avatar_"):
                st.session_state.pop(key, None)
        _student_view(mem)
        return
    if not (role() == "owner" if owner else actor and actor.get("role") in ADMIN_ROLES and actor.get("college_id") == college["id"]):
        st.error("This dashboard is only for the admins of this college.")
        return
    by = (actor or {}).get("email") or _me().get("email", "")
    members = C.list_members(college["id"])
    students = [m for m in members if m["role"] == "student"]
    admins = [m for m in members if m["role"] in ADMIN_ROLES]
    activity = C.college_activity(college["id"], days=30)
    subs = C.list_submissions(college["id"])
    tasks = C.list_assignments(college["id"])
    stats = C.member_stats(members, activity, subs)
    eng = _engagement(college, members, activity, subs, tasks)

    who = f"{ROLE_LABELS[actor['role']]} · {_name(actor)}" if actor else "ORINNCO owner view"
    seats = len(students)
    menu_key = f"cp_section_{college['id']}"
    _who_bar("admin", f"{_me().get('email', '')} · {ROLE_LABELS[actor['role']] if actor else 'ORINNCO owner'}")

    # STUDENT_OPENED: an admin clicked a student. Only students of this very college can be opened, and nothing can be changed.
    open_key = f"cp_open_student_{college['id']}"
    by_id = {str(m["id"]): m for m in students}
    keep_place.bind("student", open_key, list(by_id), None)
    opened = by_id.get(str(st.session_state.get(open_key)))
    keep_place.save("student", open_key, None)
    if opened:
        if st.button("← Back to College Dashboard", key=f"cp_student_back_{college['id']}"):
            st.session_state[open_key] = None
            st.rerun()
        # The list was further down the page: show the student from the top.
        st.html(f"<script>/* {_esc(opened['id'])} */ const m = document.querySelector('[data-testid=\"stMain\"]'); if (m) m.scrollTo(0, 0);</script>",
                unsafe_allow_javascript=True)
        _student_for_admin(college, opened, eng)
        return
    names = ["📊 Overview", "🏆 Leaderboard", "👩‍🎓 Students", "📝 Homework & classwork",
             "📥 Submissions", "📈 Activity", "👥 Admins"]
    first = "📊 Overview" if students else "👩‍🎓 Students"
    keep_place.bind("section", menu_key, names, first)
    keep_place.save("section", menu_key, first)
    # Only authorised college admins and the ORINNCO owner can open/edit this profile.
    can_manage_profile = bool(owner or (actor and actor.get("role") in ADMIN_ROLES and actor.get("role") != "student"))
    profile_screen_key = f"cp_show_profile_{college['id']}"
    if can_manage_profile and st.session_state.get(profile_screen_key):
        back_col, spacer_col = st.columns([1, 5])
        if back_col.button("← Back to dashboard", key=f"cp_profile_back_{college['id']}"):
            st.session_state[profile_screen_key] = False
            st.rerun()
        st.markdown(
            '<div class="ce-section-head"><div><h3>College profile</h3>'
            '<p>Manage your institution identity, photo and contact information.</p></div></div>',
            unsafe_allow_html=True)
        _college_profile(college, owner=owner, actor=actor)
        return

    avatar_key = f"cp_profile_avatar_{college['id']}"
    photo_url = college.get("profile_photo_url") or ""
    safe_photo = json.dumps(photo_url) if photo_url.startswith(("https://", "http://")) else "none"
    initials = "".join(part[0] for part in str(college.get("name") or "C").split()[:2]).upper()
    st.markdown(
        f'<style>.st-key-{avatar_key} {{ width:100% !important; }} '
        f'.st-key-{avatar_key} button {{ width:100% !important; height:170px !important; '
        'min-height:170px !important; border-radius:20px !important; padding:0 !important; '
        'display:flex !important; align-items:center !important; justify-content:center !important; '
        'border:1px solid rgba(125,211,252,.55) !important; '
        'background:radial-gradient(circle at 85% 20%, rgba(167,139,250,.35), transparent 45%), '
        'linear-gradient(120deg,#0b1e3f,#1e1b4b 60%,#3b0764) !important; '
        f'background-image:{"url(" + safe_photo + ")" if safe_photo != "none" else "none"} !important; '
        'background-size:cover !important; background-position:center !important; '
        'box-shadow:0 10px 40px rgba(76,29,149,.30) !important; '
        f'font-size:42px !important; font-weight:900 !important; color:{"transparent" if safe_photo != "none" else "#fff"} !important; '
        'transition:transform .18s ease, box-shadow .18s ease !important; } '
        f'.st-key-{avatar_key} button:hover {{ transform:translateY(-2px); '
        'box-shadow:0 12px 44px rgba(34,211,238,.35) !important; }}</style>',
        unsafe_allow_html=True)
    if can_manage_profile:
        if st.button(initials or "🏫", key=avatar_key, help="Open college profile"):
            st.session_state[profile_screen_key] = True
            st.rerun()
    else:
        # Students may see the institution photo, but it is deliberately non-interactive.
        if photo_url.startswith(("https://", "http://")):
            st.image(photo_url, width=170)
        else:
            st.markdown(f'<div class="ce-card" style="width:170px;text-align:center;font-size:38px">🏫 { _esc(initials) }</div>',
                        unsafe_allow_html=True)

    pct = min(100, round(100 * seats / max(1, college["seat_limit"])))
    st.markdown(
        f'<div class="ce-hero admin">{B.logo_html(B.get_brand(college["id"]), college["name"])}<div><div class="ce-kicker">College dashboard · {_esc(who)}</div>'
        f'<div class="ce-hello">{_esc(college["name"])}</div>'
        f'<div class="ce-sub">{seats} / {college["seat_limit"]} student seats · valid until {C.ist(college["valid_until"], "%d %b %Y")}</div>'
        f'<div class="ce-xp"><div style="width:{pct}%"></div></div>'
        f'<div class="ce-xp-text">Today\'s class challenge: <b>{_esc(_machine_name(eng["challenge"]))}</b> '
        f'(+{E.CHALLENGE_BONUS} bonus points for every student who practises it today)</div></div>'
        f'<div class="ce-ring" style="--p:{pct}"><div><b>{pct}%</b><small>SEATS USED</small></div></div></div>',
        unsafe_allow_html=True)
    if owner or C.college_active(college):
        B.render_editor(college, by)
    if not C.college_active(college):
        st.error("This college's plan is paused or has ended, so its students do not have Premium now. "
                 + ("Change it in Owner controls." if owner else "Open Agreement & payments above to pay or renew."))
    if C.college_active(college):
        code_col, btn_col = st.columns([4, 1])
        code_col.markdown(f'Students can join themselves with this college code: <span class="cp-code">{college["join_code"]}</span>',
                          unsafe_allow_html=True)
        if btn_col.button("New code", key=f"cp_code_{college['id']}", help="Make a new code. The old code and the old joining link stop working."):
            C.regenerate_join_code(college)
            st.rerun()
    else:
        st.caption("Student join code and enrollment methods unlock after the college plan is activated.")

    # College sections are visible as aligned buttons, not hidden inside a menu.
    # College workspace content starts directly with its section navigation.

    # Two balanced rows keep all eight sections visible and easy to select.
    for row_start in (0, 4):
        nav_cols = st.columns(4, gap="small")
        for offset, item in enumerate(names[row_start:row_start + 4]):
            item_index = row_start + offset
            with nav_cols[offset]:
                active = st.session_state[menu_key] == item
                if st.button(
                    item,
                    key=f"cp_nav_{college['id']}_{item_index}",
                    type="primary" if active else "secondary",
                    use_container_width=True,
                ):
                    st.session_state[menu_key] = item
                    st.rerun()

    selected = st.session_state[menu_key]
    if selected == "📊 Overview":
        _overview(college, students, activity, subs, tasks, stats, eng)
    elif selected == "🏆 Leaderboard":
        _admin_leaderboard(college, eng)
    elif selected == "👩‍🎓 Students":
        _students_tab(college, students, stats, by)
    elif selected == "📝 Homework & classwork":
        _tasks_tab(college, students, tasks, subs, by)
    elif selected == "📥 Submissions":
        _submissions_tab(college, members, students, tasks, subs)
    elif selected == "📈 Activity":
        _report_box(college, students)
        _activity_tab(members, activity)
    elif selected == "👥 Admins":
        _admins_tab(college, admins, owner=owner, actor=actor)



def _admins_tab(college, admins, owner=False, actor=None):
    """Manage college leadership without exposing or storing account passwords."""
    st.markdown("### 👥 College administrators")
    st.caption("Manage the Dean and second administrator (HOD / Lab Instructor). Password changes use secure email reset links.")
    rows = [{"Role": ROLE_LABELS[m["role"]], "Name": m.get("full_name") or "",
             "Email": m["email"], "Account": "Active" if m.get("user_id") else "Invitation pending"}
            for m in admins]
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    else:
        st.info("No college administrators have been assigned yet.")

    can_manage = owner or bool(actor and actor.get("role") in ADMIN_ROLES)
    if not can_manage:
        st.info("Only an authorised college administrator can manage leadership accounts.")
        return

    st.markdown("#### Change / replace an administrator")
    dean = next((m for m in admins if m["role"] == "dean"), {})
    second = next((m for m in admins if m["role"] in ("hod", "lab_instructor")), {})
    with st.form(f"cp_leadership_form_{college['id']}"):
        st.markdown("**Dean**")
        c1, c2 = st.columns(2)
        dean_name = c1.text_input("Dean name", value=dean.get("full_name") or "", key=f"cp_dean_name_{college['id']}")
        dean_email = c2.text_input("Dean email", value=dean.get("email") or "", key=f"cp_dean_email_{college['id']}")
        st.markdown("**Second administrator**")
        c3, c4, c5 = st.columns([1, 1.5, 1.5])
        second_role = c3.selectbox("Position", ["hod", "lab_instructor"],
                                   index=0 if second.get("role", "hod") == "hod" else 1,
                                   format_func=ROLE_LABELS.get, key=f"cp_second_role_{college['id']}")
        second_name = c4.text_input("HOD / Instructor name", value=second.get("full_name") or "",
                                    key=f"cp_second_name_{college['id']}")
        second_email = c5.text_input("HOD / Instructor email", value=second.get("email") or "",
                                     key=f"cp_second_email_{college['id']}")
        save = st.form_submit_button("Save leadership changes", type="primary", width="stretch")
    if save:
        try:
            if dean_email.strip():
                C.set_admin(college, "dean", dean_email.strip(), dean_name.strip(), by=_me().get("email", ""))
            if second_email.strip():
                C.set_admin(college, second_role, second_email.strip(), second_name.strip(), by=_me().get("email", ""))
            st.success("Leadership details updated. Replaced administrators lose access to this college.")
            st.rerun()
        except CollegeError as exc:
            st.warning(str(exc))
        except Exception as exc:
            st.error(f"Could not update administrators: {str(exc)[:180]}")

    st.markdown("#### Password reset")
    st.caption("Send a secure reset link to an administrator's registered email. Passwords are never visible to college staff.")
    for m in admins:
        left, right = st.columns([3, 1])
        left.markdown(f"**{ROLE_LABELS[m['role']]}**  \n{m['email']}")
        if right.button("Send reset link", key=f"cp_pw_reset_{college['id']}_{m['id']}",
                        disabled=not bool(m.get("user_id")), use_container_width=True):
            try:
                C._db().auth.reset_password_for_email(m["email"])
                st.success(f"Password reset link requested for {m['email']}.")
            except Exception as exc:
                st.error(f"Could not send reset link: {str(exc)[:180]}")


def _college_profile(college, owner=False, actor=None):
    """College admins maintain the public-facing identity shown in their workspace."""
    # Defence in depth: never render profile details or edit controls for students.
    try:
        C.require_manager(college["id"], owner_only=owner)
    except CollegeError as exc:
        st.error(str(exc))
        return
    st.markdown("### 🏛️ College profile")
    st.caption("Keep your institution's information current. Changes are saved to the college profile.")
    photo_col, info_col = st.columns([1, 2.5], vertical_alignment="top")
    with photo_col:
        photo = college.get("profile_photo_url")
        if photo:
            st.image(photo, width=190)
        else:
            st.markdown(
                '<div style="width:170px;height:170px;border-radius:22px;display:grid;place-items:center;'
                'background:linear-gradient(135deg,#0e7490,#312e81);border:1px solid #38bdf8;'
                'font-size:54px">🏫</div>', unsafe_allow_html=True)
        st.caption("Institution logo / profile photo")
    with info_col:
        st.markdown(f"**{_esc(college['name'])}**")
        st.caption(f"{_esc(college.get('city') or 'Location not added')} · "
                   f"{'Owner-managed' if owner else 'College-managed'} profile")
        if photo:
            st.markdown("[Open current profile image](" + _esc(photo) + ")")
    can_edit = owner or bool(actor and actor.get("role") in ADMIN_ROLES)
    if not can_edit:
        st.info("Only this college's Dean, HOD or Lab Instructor can edit its profile.")
        return
    uploaded = st.file_uploader("Upload / change profile photo", type=["png", "jpg", "jpeg", "webp"],
                                key=f"cp_profile_photo_{college['id']}",
                                help="Square logo or institution photo recommended. Maximum 5 MB.")
    with st.form(f"cp_profile_form_{college['id']}"):
        name = st.text_input("Institution / college name", value=college.get("name") or "", max_chars=150)
        city = st.text_input("City and state", value=college.get("city") or "", max_chars=120)
        website = st.text_input("Official website", value=college.get("profile_website") or "",
                                placeholder="https://college.edu", max_chars=250)
        email = st.text_input("Official contact email", value=college.get("profile_email") or "",
                              max_chars=150)
        phone = st.text_input("Contact phone", value=college.get("profile_phone") or "", max_chars=40)
        description = st.text_area("About the institution", value=college.get("profile_description") or "",
                                   max_chars=1200, height=110,
                                   placeholder="Write a short introduction to your institution...")
        submitted = st.form_submit_button("Save college profile", type="primary", width="stretch")
    if uploaded:
        st.image(uploaded, width=150, caption="New profile photo preview")
    if submitted:
        if not name.strip():
            st.warning("College name cannot be empty.")
        elif website and not re.match(r"^https?://", website.strip(), re.I):
            st.warning("Website must start with https:// or http://.")
        elif email and not C.valid_email(email.strip()):
            st.warning("Please enter a valid contact email.")
        elif uploaded and uploaded.size > 5 * 1024 * 1024:
            st.warning("Image must be 5 MB or smaller.")
        else:
            try:
                C.require_manager(college["id"])
                photo_url = college.get("profile_photo_url")
                if uploaded:
                    suffix = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}.get(uploaded.type)
                    if not suffix:
                        raise ValueError("Please upload a PNG, JPG or WEBP image.")
                    path = f"{college['id']}/profile-{int(dt.datetime.now().timestamp())}.{suffix}"
                    db = C._db()
                    db.storage.from_("college-profiles").upload(
                        path, uploaded.getvalue(),
                        file_options={"content-type": uploaded.type, "upsert": "true"})
                    photo_url = db.storage.from_("college-profiles").get_public_url(path)
                C.update_college(
                    college, name=name.strip(), city=city.strip(),
                    profile_website=website.strip(), profile_email=email.strip(),
                    profile_phone=phone.strip(), profile_description=description.strip(),
                    profile_photo_url=photo_url)
                st.success("College profile updated successfully.")
                st.rerun()
            except Exception as exc:
                st.error(f"Profile could not be saved: {str(exc)[:220]}")

def _overview(college, students, activity, subs, tasks, stats, eng):
    st.markdown(
        '<div class="ce-section-head"><div><h3>Institution overview</h3>'
        '<p>A live snapshot of student participation, practical learning and academic follow-up.</p></div></div>',
        unsafe_allow_html=True)
    week = C._now() - dt.timedelta(days=7)
    recent = [a for a in activity if (C.parse_time(a["created_at"]) or week) >= week]
    student_ids = {m["user_id"] for m in students if m.get("user_id")}
    active = {a["user_id"] for a in recent if a["user_id"] in student_ids}
    open_tasks = [x for x in tasks if x["status"] == "open"]
    done = Counter(s["assignment_id"] for s in subs)

    def expected(a):
        return [m for m in students if m.get("user_id") and
                (not a.get("class_name") or (m.get("class_name") or "").lower() == a["class_name"].lower())]

    exp_total = sum(len(expected(a)) for a in open_tasks)
    done_total = sum(min(done.get(a["id"], 0), len(expected(a))) for a in open_tasks)
    completion = round(100 * done_total / exp_total) if exp_total else 0
    tiles = [
        ("👩‍🎓", f"{len(student_ids)}/{len(students)}", "Students joined", "cyan"),
        ("⚡", len(active), "Active this week", "fire"),
        ("🧪", sum(1 for a in recent if a["kind"] == "test_run" and a["user_id"] in student_ids), "Tests this week", ""),
        ("📝", len(open_tasks), "Open tasks", "pink"),
        ("✅", f"{completion}%", "Task completion", "gold"),
        ("📥", sum(1 for s in subs if not s.get("reviewed_at")), "Waiting for review", ""),
    ]
    st.markdown('<div class="ce-tiles six">' + "".join(
        f'<div class="ce-tile {cls}"><div class="ic">{ic}</div><div class="v">{v}</div><div class="l">{lbl}</div></div>'
        for ic, v, lbl, cls in tiles) + "</div>", unsafe_allow_html=True)

    left, right = st.columns([3, 2])
    with left:
        days = [(dt.date.today() - dt.timedelta(days=i)) for i in range(13, -1, -1)]
        per_day = Counter(C.parse_time(a["created_at"]).astimezone(C.IST).date() for a in activity
                          if a["kind"] == "test_run" and a["user_id"] in student_ids and C.parse_time(a["created_at"]))
        st.markdown("**🧪 Tests run by students, last 14 days**")
        st.bar_chart(pd.DataFrame({"Tests run": [per_day.get(d, 0) for d in days]},
                                  index=[d.strftime("%d %b") for d in days]), height=230, color="#22d3ee")
    with right:
        st.markdown("**🏆 Top students this week**")
        st.markdown(_board_html(eng["board_week"], limit=5), unsafe_allow_html=True)

    a1, a2 = st.columns(2)
    with a1:
        st.markdown("**📝 Task completion**")
        if not open_tasks:
            st.caption("No open tasks. Give homework or classwork in the Homework & classwork tab.")
        for a in open_tasks[:6]:
            n, total = min(done.get(a["id"], 0), len(expected(a))), len(expected(a))
            pct = round(100 * n / total) if total else 0
            st.markdown(f'<div class="ce-muted"><b style="color:#e2e8ff">{_esc(a["title"])}</b> · {n}/{total} submitted · '
                        f'{_countdown(a)}</div><div class="ce-bar"><div style="width:{pct}%"></div></div>',
                        unsafe_allow_html=True)
    with a2:
        st.markdown("**⚠️ Needs attention**")
        quiet = [m for m in students if m.get("user_id") and m["user_id"] not in active]
        overdue = Counter()
        for a in open_tasks:
            due = C.parse_time(a.get("due_at"))
            if due and due < C._now():
                got = {s["user_id"] for s in subs if s["assignment_id"] == a["id"]}
                for m in expected(a):
                    if m["user_id"] not in got:
                        overdue[m["user_id"]] += 1
        rows = []
        for m in sorted(quiet, key=_roll_key)[:8]:
            last = (stats.get(m["user_id"]) or {}).get("last")
            rows.append(f'<div class="ce-row"><div class="nm">{_esc(_who(m))}</div>'
                        f'<span class="ce-pill red">{"Last active " + C.ist(last, "%d %b") if last else "Not active yet"}</span></div>')
        for uid, n in overdue.most_common(5):
            m = next((x for x in students if x.get("user_id") == uid), None)
            if m and m not in quiet:
                rows.append(f'<div class="ce-row"><div class="nm">{_esc(_who(m))}</div>'
                            f'<span class="ce-pill red">{n} overdue task{"s" if n > 1 else ""}</span></div>')
        st.markdown("".join(rows) or '<div class="ce-muted">Everyone is active and on time. 🎉</div>', unsafe_allow_html=True)
        not_joined = sum(1 for m in students if not m.get("user_id"))
        if not_joined:
            st.caption(f"{not_joined} invited student{'s have' if not_joined > 1 else ' has'} not signed up yet.")

    top = Counter(a["machine_id"] for a in recent if a.get("machine_id") and a["user_id"] in student_ids)
    if top:
        st.markdown("**🔬 Most practised machines this week**")
        st.dataframe(pd.DataFrame([{"Machine": _machine_name(mid), "Actions": n} for mid, n in top.most_common(8)]),
                     hide_index=True, width="stretch")
    if not student_ids:
        st.info("No student has joined yet. Add their emails in the Students tab, or share the college code.")


def _admin_leaderboard(college, eng):
    by_uid = {m["user_id"]: m for m in eng["students"] if m.get("user_id")}
    period = st.radio("Period", ["This week", "Last 30 days"], horizontal=True, key=f"cp_board_{college['id']}")
    rows = eng["board_week"] if period == "This week" else eng["board_month"]
    st.caption(f"Points: test run {E.POINTS['test_run']} (up to {E.DAILY_TEST_CAP} a day) · hands-on practical "
               f"{E.POINTS['practical_open']} · saved result {E.POINTS['result_saved']} · submission {E.POINTS['submission']} "
               f"(+{E.ON_TIME_BONUS} on time) · daily challenge +{E.CHALLENGE_BONUS} · certificate {E.POINTS['certificate']}. "
               "Students see only first names and last initials of classmates.")
    st.markdown(_board_html(rows, limit=50, show=lambda r: _who(by_uid[r["user_id"]]) if r["user_id"] in by_uid else r["name"]),
                unsafe_allow_html=True)


def _show_added(out):
    if out["added"]:
        st.success(f"✅ {len(out['added'])} students added. They have access now.")
    if out["invited"]:
        st.info(f"✉️ {len(out['invited'])} students saved. They get access when they sign up or log in with that email.")
    for e in out["errors"][:30]:
        st.warning(e)


def _add_students(college, students, by):
    """Three easy ways: share one link, paste a list from Excel, or add one student."""
    cid = college["id"]
    left = max(0, int(college["seat_limit"]) - len(students))
    st.markdown(f"#### Add students · {left} seats left")
    done = st.session_state.pop(f"cp_added_{cid}", None)
    if done:
        _show_added(done)
    link = f"{billing.site_link('institutional')}?join={college['join_code']}"
    with st.container(border=True):
        st.markdown("**1. Easiest: send this link to your class.** Students open it, log in and type only their roll number.")
        st.code(link, language=None)
        text = f"Join {college['name']} on ORINNCO virtual lab: {link}"
        st.link_button("💬 Share on WhatsApp", "https://wa.me/?text=" + quote(text), type="primary")
    paste, one = st.tabs(["📋 2. Paste your class list", "➕ 3. Add one student"])
    with paste:
        key = f"cp_people_{cid}"
        rows = st.session_state.get(key)
        if rows is None:
            st.caption("Copy the rows from Excel or Google Sheets and paste them here. Name, email, roll number and class can be in any order.")
            text = st.text_area("Class list", height=150, key=f"cp_paste_{cid}", placeholder="Riya Sharma\triya@example.com\t21BMLT045\tBMLT 2nd year")
            file = st.file_uploader("Or choose a CSV file", type=["csv", "txt"], key=f"cp_csv_{cid}")
            if st.button("Check the list", type="primary", key=f"cp_check_{cid}"):
                if file is not None:
                    raw = file.getvalue()
                    try:
                        text = raw.decode("utf-8-sig")
                    except UnicodeDecodeError:
                        text = raw.decode("cp1252", errors="replace")
                found, errors = C.parse_people(text)
                if found:
                    st.session_state[key] = found
                    st.session_state[key + "_e"] = errors
                    st.rerun()
                st.warning("No student with an email was found. " + " ".join(errors[:3]))
        else:
            for e in st.session_state.get(key + "_e", [])[:10]:
                st.warning(e)
            st.caption("Please check the list. You can correct any cell, add a row, or delete one.")
            edited = st.data_editor(pd.DataFrame(rows, columns=["full_name", "email", "roll_no", "class_name"]), hide_index=True, width="stretch",
                                    num_rows="dynamic", key=f"cp_edit_people_{cid}",
                                    column_config={"full_name": "Name", "email": "Email", "roll_no": "Roll number", "class_name": "Class"})
            people = [{k: str(v or "") for k, v in r.items()} for r in edited.fillna("").to_dict("records") if any(str(v or "").strip() for v in r.values())]
            a, b = st.columns([3, 1])
            if a.button(f"Add {len(people)} students", type="primary", width="stretch", key=f"cp_add_people_{cid}", disabled=not people):
                try:
                    st.session_state[f"cp_added_{cid}"] = C.add_people(college, people, by=by)
                    st.session_state.pop(key, None)
                    st.rerun()
                except CollegeError as exc:
                    st.warning(str(exc))
            if b.button("Start again", width="stretch", key=f"cp_again_{cid}"):
                st.session_state.pop(key, None)
                st.rerun()
    with one:
        with st.form(f"cp_manual_student_{cid}", clear_on_submit=True):
            a, b = st.columns(2)
            row = {"full_name": a.text_input("Student name"), "email": b.text_input("Student email *"),
                   "roll_no": a.text_input("Roll number *"), "class_name": b.text_input("Class", placeholder="e.g. BMLT 2nd year")}
            if st.form_submit_button("Add student", type="primary", width="stretch"):
                try:
                    st.session_state[f"cp_added_{cid}"] = C.add_people(college, [row], by=by)
                    st.rerun()
                except CollegeError as exc:
                    st.warning(str(exc))


def _students_tab(college, students, stats, by):
    if not students:
        st.caption("No students yet.")
        _enrol(college, students, by)
        return
    students = sorted(students, key=_roll_key)
    open_key = f"cp_open_student_{college['id']}"
    st.markdown("**👆 Click a student to open their dashboard**")
    found = st.selectbox("Find a student", range(len(students)), index=None, key=f"cp_find_{college['id']}", label_visibility="collapsed",
                         format_func=lambda n: f"{_who(students[n])} · {students[n]['email']}", placeholder="🔍 Type a roll number, name or email")
    picked = st.dataframe(pd.DataFrame([{
        "Roll no": m.get("roll_no") or "", "Name": m.get("full_name") or "", "Email": m["email"], "Class": m.get("class_name") or "",
        "Joined": "Yes" if m.get("user_id") else "Invited",
        "Last active": C.ist(stats.get(m.get("user_id"), {}).get("last")) if stats.get(m.get("user_id"), {}).get("last") else "-",
        "Tests (7 days)": stats.get(m.get("user_id"), {}).get("tests", 0),
        "Machines (7 days)": len(stats.get(m.get("user_id"), {}).get("machines", ())),
        "Saved results": stats.get(m.get("user_id"), {}).get("saved", 0),
        "Submissions": stats.get(m.get("user_id"), {}).get("subs", 0),
    } for m in students]), hide_index=True, width="stretch", key=f"cp_list_{college['id']}", on_select="rerun", selection_mode="single-cell")
    cells = picked.selection.cells
    row = found if found is not None else cells[0][0] if cells else None
    if row is not None and row < len(students):
        st.session_state[open_key] = str(students[row]["id"])
        st.rerun()
    with st.expander("✏️ Change a student's roll number or class, or remove a student"):
        labels = [f"{_who(m)} · {m['email']}" for m in students]
        i = st.selectbox("Student", range(len(students)), format_func=labels.__getitem__, key=f"cp_stu_{college['id']}")
        m = students[i]
        r1, r2 = st.columns(2)
        new_roll = r1.text_input("Roll number", value=m.get("roll_no") or "", key=f"cp_sturoll_{m['id']}", max_chars=40)
        new_cls = r2.text_input("Class / batch", value=m.get("class_name") or "", key=f"cp_stucls_{m['id']}")
        a, b = st.columns(2)
        if a.button("Save student", key=f"cp_stusave_{m['id']}"):
            try:
                C.update_member(college, m["id"], class_name=new_cls, roll_no=new_roll)
                st.rerun()
            except CollegeError as exc:
                st.warning(str(exc))
        sure = b.checkbox("Yes, remove this student", key=f"cp_stusure_{m['id']}")
        if b.button("Remove from college", key=f"cp_sturm_{m['id']}", disabled=not sure):
            C.remove_member(college, m["id"])
            st.success("Removed. Their Premium through the college has ended.")
            st.rerun()
    st.divider()
    _enrol(college, students, by)


def _enrol(college, students, by):
    if not C.college_active(college):
        st.warning("Student enrollment is available only while the college plan is active. Complete or renew the college purchase to enable these options.")
    else:
        _add_students(college, students, by)


def _class_names(students):
    return sorted({m["class_name"] for m in students if m.get("class_name")})


def _tasks_tab(college, students, tasks, subs, by):
    machines = _machines()
    done = Counter(s["assignment_id"] for s in subs)
    open_count = sum(1 for task in tasks if task.get("status") == "open")
    st.markdown(
        f'<div class="ce-workspace-head"><div><h3>Homework &amp; classwork</h3>'
        f'<p>Create practical or written tasks, track submissions and review student work.</p></div>'
        f'<span class="ce-workspace-tag">📝 {open_count} active · {len(tasks)} total</span></div>',
        unsafe_allow_html=True)
    with st.expander("＋ Create and assign new work", expanded=not bool(tasks)):
        st.markdown('<div class="ce-student-intro">Set instructions, choose a class, and add a deadline. Students will see the task in their workspace.</div>', unsafe_allow_html=True)
        with st.form(f"cp_new_task_{college['id']}", clear_on_submit=True):
            st.markdown("**Give new homework or classwork**")
            k1, k2 = st.columns([1, 3])
            kind = k1.radio("Type", list(KIND_LABELS), format_func=KIND_LABELS.get, horizontal=True)
            title = k2.text_input("Title *", placeholder="e.g. Run a PCR and note the band size")
            mi = st.selectbox("Machine", range(len(machines) + 1),
                              format_func=lambda i: "No machine (students write an answer)" if i == 0 else
                              f"{machines[i - 1]['name']} · {machines[i - 1]['category']}")
            classes = _class_names(students)
            c1, c2, c3 = st.columns(3)
            cls = c1.selectbox("For", [""] + classes, format_func=lambda c: c or "All students")
            due_d = c2.date_input("Due date", value=dt.date.today() + dt.timedelta(days=3))
            due_t = c3.time_input("Due time", value=dt.time(23, 59))
            instr = st.text_area("Instructions", height=90,
                                 placeholder="What should students do, and what should they write in their note?")
            if st.form_submit_button("📝 Give task", type="primary"):
                try:
                    m = machines[mi - 1] if mi else None
                    C.create_assignment(college, kind, title, instr, m and m["id"], m and m["name"], cls,
                                        dt.datetime.combine(due_d, due_t), by=by)
                    st.success("Task given. Students see it on their Student Dashboard"
                               + (" and under the result of that machine." if m else "."))
                    st.rerun()
                except CollegeError as exc:
                    st.warning(str(exc))
    if not tasks:
        st.info("No assignments yet. Create your first homework or classwork task above.")
        return
    st.markdown("#### Assigned work")
    for a in tasks:
        expected = sum(1 for m in students if m.get("user_id") and
                       (not a.get("class_name") or (m.get("class_name") or "").lower() == a["class_name"].lower()))
        with st.container():
            st.markdown('<div class="ce-task-card">', unsafe_allow_html=True)
            st.markdown(_kind_badge(a["kind"]) + f'<b>{_esc(a["title"])}</b>' +
                        ('' if a["status"] == "open" else ' <span class="cp-badge">Closed</span>'), unsafe_allow_html=True)
            progress = round(100 * min(done.get(a["id"], 0), expected) / expected) if expected else 0
            meta = [
                f"🔬 {a['machine_name']}" if a.get("machine_name") else "✍️ Written submission",
                f"👥 {a['class_name']}" if a.get("class_name") else "👥 All students",
                f"📅 {_due_text(a)}",
                f"📥 {done.get(a['id'], 0)} / {expected} submitted",
            ]
            st.markdown('<div class="ce-task-meta">' + ''.join(f'<span>{_esc(item)}</span>' for item in meta) + '</div>'
                        + f'<div class="ce-task-progress"><div style="width:{progress}%"></div></div>',
                        unsafe_allow_html=True)
            if a.get("instructions"):
                st.markdown(a["instructions"])
            b1, b2, b3 = st.columns([1, 1, 2])
            if a["status"] == "open":
                if b1.button("Close task", key=f"cp_close_{a['id']}", help="Students cannot submit after this."):
                    C.set_assignment_status(college, a["id"], "closed")
                    st.rerun()
            elif b1.button("Reopen", key=f"cp_open_{a['id']}"):
                C.set_assignment_status(college, a["id"], "open")
                st.rerun()
            sure = b3.checkbox("Delete with its submissions", key=f"cp_delsure_{a['id']}")
            if b2.button("Delete", key=f"cp_del_{a['id']}", disabled=not sure):
                C.delete_assignment(college, a["id"])
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)


def _submissions_tab(college, members, students, tasks, subs):
    if not tasks:
        st.caption("Give a task first. Submissions appear here.")
        return
    by_user = {m["user_id"]: m for m in members if m.get("user_id")}
    labels = [f"{KIND_LABELS[a['kind']]}: {a['title']}" for a in tasks]
    i = st.selectbox("Task", range(len(tasks)), format_func=labels.__getitem__, key=f"cp_subtask_{college['id']}")
    a = tasks[i]
    these = [s for s in subs if s["assignment_id"] == a["id"]]
    expected = [m for m in students if m.get("user_id") and
                (not a.get("class_name") or (m.get("class_name") or "").lower() == a["class_name"].lower())]
    st.caption(f"{len(these)} of {len(expected)} students submitted · {_due_text(a)}")
    if these:
        st.dataframe(pd.DataFrame([{
            "Roll no": (by_user.get(s["user_id"]) or {}).get("roll_no") or "",
            "Student": _name(by_user[s["user_id"]]) if s["user_id"] in by_user else s["user_id"][:8],
            "Submitted": C.ist(s["submitted_at"]) + (" (late)" if _is_late(a, s) else ""),
            "Test": s.get("test_name") or "", "Sample": s.get("sample") or "", "Result": s.get("headline") or "",
            "Check": {"good": "✅ Good", "warn": "⚠️ Check", "bad": "❌ Problem"}.get(s.get("verdict_level") or "", ""),
            "Readings": "; ".join(f"{x}: {y}" for x, y in (s.get("metrics") or [])[:4]),
            "Practical assessment": "; ".join(
                f"{x}: {y}" for x, y in (s.get("metrics") or [])
                if x in ("Practical accuracy", "Correct actions", "Recorded mistakes", "Safety mistakes", "Assessment duration")
            ),
            "Notes & action sequence": s.get("note") or "", "Attachment": s.get("attachment_name") or "",
            "Grade": s.get("grade") or "", "Feedback": s.get("feedback") or "",
        } for s in these]), hide_index=True, width="stretch")
        for submission in these:
            if submission.get("attachment_path"):
                student_label = _who(by_user[submission["user_id"]]) if submission["user_id"] in by_user else submission["user_id"][:8]
                with st.expander(f"📎 {student_label} · {submission.get('attachment_name') or 'Attached file'}"):
                    try:
                        signed = C._db().storage.from_("college-submissions").create_signed_url(
                            submission["attachment_path"], 3600)
                        signed_url = signed.get("signedURL") or signed.get("signedUrl") or ""
                        if signed_url:
                            st.link_button("⬇️ Download submitted file", signed_url)
                        else:
                            st.warning("A download link could not be generated.")
                    except Exception as exc:
                        st.warning(f"File link unavailable: {str(exc)[:140]}")
        with st.form(f"cp_review_{a['id']}"):
            st.markdown("**Grade and feedback**")
            names = [_who(by_user[s["user_id"]]) if s["user_id"] in by_user else s["user_id"][:8] for s in these]
            j = st.selectbox("Submission", range(len(these)), format_func=names.__getitem__)
            g1, g2 = st.columns([1, 3])
            grade = g1.text_input("Grade", placeholder="e.g. A or 8/10", max_chars=20)
            fb = g2.text_input("Feedback", placeholder="Shown to the student")
            if st.form_submit_button("Save"):
                C.review_submission(college, these[j]["id"], grade, fb)
                st.success("Saved. The student sees it on the Student Dashboard.")
                st.rerun()
    missing = [m for m in expected if m["user_id"] not in {s["user_id"] for s in these}]
    if missing:
        st.markdown("**Not submitted yet:** " + ", ".join(_who(m) for m in sorted(missing, key=_roll_key)))


def _report_box(college, students):
    """Monthly report and attendance. The rows are read only when a download is pressed."""
    from core import college_report as R
    with st.container(border=True):
        st.markdown("**📄 Monthly report and practical attendance**")
        if not students:
            st.caption("Add students first. Then you can download a report for every month.")
            return
        a, b = st.columns(2)
        opts = R.months()
        first = a.selectbox("Month", opts, format_func=lambda d: d.strftime("%B %Y"), key=f"cp_rep_month_{college['id']}")
        classes = sorted({m["class_name"] for m in students if m.get("class_name")})
        cls = b.selectbox("Class", ["All classes"] + classes, key=f"cp_rep_class_{college['id']}")
        chosen = students if cls == "All classes" else [m for m in students if m.get("class_name") == cls]
        cid, info, label = college["id"], {"name": college["name"]}, "" if cls == "All classes" else cls

        def pdf():
            rows, complete = R.month_activity(cid, first)
            return R.report_pdf(info, chosen, rows, first, _machine_name, complete, label)

        def sheet():
            return R.attendance_csv(chosen, R.month_activity(cid, first)[0], first)

        stamp = first.strftime("%Y-%m")
        c, d = st.columns(2)
        c.download_button("⬇️ Monthly report (PDF)", pdf, file_name=f"ORINNCO_report_{stamp}.pdf", mime="application/pdf",
                          key=f"cp_rep_pdf_{cid}", on_click="ignore", type="primary", width="stretch")
        d.download_button("⬇️ Attendance (Excel, CSV)", sheet, file_name=f"ORINNCO_attendance_{stamp}.csv", mime="text/csv",
                          key=f"cp_rep_csv_{cid}", on_click="ignore", width="stretch")
        st.caption("P means the student did practical work in ORINNCO that day: a test, saved result, submission, viva, exam or lab record. "
                   "Only opening a page does not count.")


def _activity_tab(members, activity):
    people = [m for m in members if m.get("user_id")]
    by_user = {m["user_id"]: m for m in people}
    labels = ["All people"] + [_who(m) if m["role"] == "student" else f"{_name(m)} ({ROLE_LABELS[m['role']]})" for m in people]
    i = st.selectbox("Show", range(len(labels)), format_func=labels.__getitem__, key="cp_act_who")
    rows = activity if i == 0 else [a for a in activity if a["user_id"] == people[i - 1]["user_id"]]
    if not rows:
        st.info("No activity in the last 30 days.")
        return
    st.caption("Last 30 days. Recorded when someone opens a machine, opens its hands-on practical, runs a test, saves a result, submits work or earns a certificate.")
    st.dataframe(pd.DataFrame([{
        "Time": C.ist(a["created_at"]), "Who": _who(by_user[a["user_id"]]) if a["user_id"] in by_user else "-",
        "What": ACTIVITY_LABELS.get(a["kind"], a["kind"]), "Machine": _machine_name(a.get("machine_id")),
        "Detail": a.get("detail") or "",
    } for a in rows[:500]]), hide_index=True, width="stretch", height=460)


# ------------------------------------------------------------------ students
def _open_machine(mid, task=None):
    from core.labtools_ui import STUDENT_HOME, open_machine
    open_machine(mid, back=STUDENT_HOME, task=task)


def _student_for_admin(college, member, eng):
    """What a Dean, HOD, lab instructor or the ORINNCO owner sees after clicking a student."""
    cells = [("Roll no", member.get("roll_no")), ("Email", member["email"]), ("Class", member.get("class_name"))]
    st.markdown(f'<div class="ce-card"><div class="ce-kicker">👁️ You are viewing a student · read only</div><h4>{_esc(_name(member))}</h4>'
                f'<div class="m">{" · ".join(f"{k}: <b>{_esc(v)}</b>" for k, v in cells if v)}</div></div>', unsafe_allow_html=True)
    if not member.get("user_id"):
        st.info("This student is invited but has not signed up yet. The dashboard fills up after the first sign-in.")
        return
    _student_view({"college": college, "member": member}, admin=True, eng=eng)


def _student_view(mem, admin=False, eng=None):
    """A student's own dashboard. admin=True: the same page for the college's admin, without any button that does something."""
    college, member = mem["college"], mem["member"]
    uid = member["user_id"]
    if not admin:
        _tab_title("student")
        _who_bar("student", f"{_me().get('email', '')} · {college['name']}")
    if not C.college_active(college) and not admin:
        st.warning("Your college's ORINNCO plan is not active right now. Please tell your teacher.")
    eng = eng or _engagement(college)
    tasks_by_id, machine_ids = eng["tasks_by_id"], eng["machine_ids"]
    mine_all = C.college_activity(college["id"], days=365, limit=5000, user_id=uid)
    my_subs = [x for x in eng["subs"] if x.get("user_id") == uid]
    total = E.points(mine_all, my_subs, tasks_by_id, college["id"], machine_ids)
    week_pts = E.points(mine_all, my_subs, tasks_by_id, college["id"], machine_ids, since=eng["week"])
    days = E.active_days(mine_all)
    streak, best = E.streak(days), E.best_streak(days)
    n, lname, licon, floor, nxt = E.level(total)
    rank = next((r["rank"] for r in eng["board_week"] if r["user_id"] == uid), None)
    try:
        from core.certificates import my_certificates
        certs = len(my_certificates(uid))
    except Exception:
        certs = 0
    earned = E.badges(mine_all, my_subs, tasks_by_id, rank if week_pts else None, total, certs, best)
    week_tests = sum(1 for a in mine_all if a["kind"] == "test_run" and (C.parse_time(a["created_at"]) or eng["week"]) >= eng["week"])
    goal_pct = min(100, round(100 * week_tests / E.WEEKLY_GOAL))
    xp_pct = 100 if nxt is None else round(100 * (total - floor) / (nxt - floor))
    first = (member.get("full_name") or ({} if admin else _me().get("user_metadata") or {}).get("full_name") or "").split()
    hello = first[0].title() if first else "Scientist"
    open_tasks = C.tasks_of(member, college["id"], "open") if admin else C.my_tasks("open")[1]
    todo = [(a, s) for a, s in open_tasks if not s]
    # Student sees only the college's photo; this is a plain image, never a profile link/button.
    college_photo = college.get("profile_photo_url") or ""
    brand = B.get_brand(college["id"])
    logo = B.logo_html(brand, college["name"])
    if not logo and college_photo.startswith(("https://", "http://")):
        logo = f'<img class="cp-logo" alt="" src="{_esc(college_photo)}">'
    st.markdown(
        f'<div class="ce-hero student">{logo}<div><div class="ce-kicker">{"STUDENT" if admin else "MY COLLEGE"} · {_esc(college["name"])}'
        + (f' · {_esc(brand["department"])}' if brand and brand.get("department") else "")
        + (f' · Roll {_esc(member["roll_no"])}' if member.get("roll_no") else "")
        + (f' · {_esc(member["class_name"])}' if member.get("class_name") else "")
        + f'</div><div class="ce-hello">{_esc(_name(member)) if admin else f"Hi {_esc(hello)} 👋"}</div>'
        f'<div class="ce-sub">Level {n} · {licon} {lname}</div>'
        f'<div class="ce-xp"><div style="width:{xp_pct}%"></div></div>'
        f'<div class="ce-xp-text">{total} points'
        + (f' · {nxt - total} more to reach {E.LEVELS[n][2]} {E.LEVELS[n][1]}' if nxt else " · top level reached!")
        + f'</div></div><div class="ce-ring" style="--p:{goal_pct}"><div><b>{min(week_tests, E.WEEKLY_GOAL)}/{E.WEEKLY_GOAL}</b>'
        f'<small>{"GOAL DONE ✓" if week_tests >= E.WEEKLY_GOAL else "WEEKLY GOAL"}</small></div></div></div>', unsafe_allow_html=True)
    about = [_esc(college[k]) for k in ("city", "profile_website", "profile_email") if college.get(k)]
    if not admin and (about or college.get("profile_description")):  # plain text only: nothing here can be clicked or changed
        st.markdown(f'<div class="ce-card"><div class="ce-kicker">About my college</div><div class="m">{" · ".join(about)}</div>'
                    f'<div class="m">{_esc(college.get("profile_description") or "")}</div></div>', unsafe_allow_html=True)
    tiles = [("🔥", f"{streak} day{'s' if streak != 1 else ''}", "Streak", "fire"),
             ("⭐", week_pts, "Points this week", "gold"),
             ("🏆", f"#{rank}" if rank and week_pts else "–", f"Rank of {len(eng['board_week'])}", "cyan"),
             ("📝", f"{len(open_tasks) - len(todo)}/{len(open_tasks)}", "Tasks done", "pink"),
             ("🎖️", f"{sum(1 for b in earned if b[3])}/{len(earned)}", "Badges", "")]
    st.markdown('<div class="ce-tiles five">' + "".join(
        f'<div class="ce-tile {cls}"><div class="ic">{ic}</div><div class="v">{v}</div><div class="l">{lbl}</div></div>'
        for ic, v, lbl, cls in tiles) + "</div>", unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        ch = eng["challenge"]
        done_today = any(a.get("machine_id") == ch and a["kind"] in ("test_run", "practical_open")
                         and E.ist_day(a["created_at"]) == E.today() for a in mine_all)
        from core.labdata import BY_ID
        info = BY_ID.get(ch, {})
        st.markdown(f'<div class="ce-card{" done" if done_today else ""}"><div class="ce-kicker">🎯 Today\'s challenge</div>'
                    f'<h4>{info.get("cat_icon", "🔬")} {_esc(info.get("name", ch))}</h4>'
                    f'<div class="m">{_esc(info.get("category", ""))} · Practise it today for '
                    f'<span class="ce-pill">+{E.CHALLENGE_BONUS} bonus</span></div>'
                    + ('<div class="m" style="margin-top:6px">✅ Done! Come back tomorrow for a new machine.</div>' if done_today else "")
                    + '</div>', unsafe_allow_html=True)
        if ch and not done_today and not admin and st.button("🚀 Start today's challenge", key="ce_challenge", type="primary", width="stretch"):
            _open_machine(ch)
    with c2:
        nxt_task = sorted(todo, key=lambda x: x[0].get("due_at") or "9999")[:1]
        if nxt_task:
            a = nxt_task[0][0]
            st.markdown(f'<div class="ce-card"><div class="ce-kicker">⏰ Next deadline</div><h4>{_esc(a["title"])}</h4>'
                        f'<div class="m">{_countdown(a)} {_esc(_due_text(a))}</div></div>', unsafe_allow_html=True)
            if a.get("machine_id") and not admin and st.button(f"📤 Do it now · {a.get('machine_name') or _machine_name(a['machine_id'])}",
                                                 key="ce_next_task", width="stretch"):
                _open_machine(a["machine_id"], a["id"])
        else:
            st.markdown('<div class="ce-card done"><div class="ce-kicker">⏰ Deadlines</div><h4>All caught up! 🎉</h4>'
                        '<div class="m">No pending homework or classwork. Try the challenge or explore a new machine.</div></div>',
                        unsafe_allow_html=True)

    st.markdown(
        '<div class="ce-workspace-head"><div><h3>' + ("Learning record" if admin else "My learning workspace") + '</h3>'
        '<p>Track assignments, practical learning, achievements and academic progress.</p></div>'
        f'<span class="ce-workspace-tag">📚 {len(todo)} pending tasks</span></div>',
        unsafe_allow_html=True)
    if not admin:
        st.markdown('<div class="ce-student-intro">Your personal academic space · Your submissions and feedback stay linked to your college account.</div>', unsafe_allow_html=True)
    t_tasks, t_board, t_badges, t_progress = st.tabs(
        ["📝 Assignments" if admin else f"📝 Assignments ({len(todo)})", "🏆 Leaderboard", "🎖️ Achievements", "📈 Progress"], key="ce_student_tabs")
    with t_tasks:
        if admin:
            _student_work(open_tasks + C.tasks_of(member, college["id"], "closed"))
        else:
            _student_tasks(open_tasks, college, uid)
    with t_board:
        period = st.radio("Period", ["This week", "Last 30 days"], horizontal=True, key="ce_board_period")
        rows = eng["board_week"] if period == "This week" else eng["board_month"]
        st.markdown(_board_html(rows, me=uid, limit=10), unsafe_allow_html=True)
        st.caption(f"Earn points: run a test (+{E.POINTS['test_run']}), open a hands-on practical (+{E.POINTS['practical_open']}), "
                   f"save a result (+{E.POINTS['result_saved']}), submit a task (+{E.POINTS['submission']}, "
                   f"+{E.ON_TIME_BONUS} if on time), today's challenge (+{E.CHALLENGE_BONUS}), certificate (+{E.POINTS['certificate']}).")
    with t_badges:
        st.markdown('<div class="ce-badges">' + "".join(
            f'<div class="ce-badge{"" if got else " locked"}"><div class="i">{ic}</div><b>{_esc(name)}</b>'
            f'<small>{"Earned ✓" if got else _esc(how)}</small></div>' for ic, name, how, got in earned) + "</div>",
            unsafe_allow_html=True)
    with t_progress:
        per_day = Counter(E.ist_day(a["created_at"]) for a in mine_all)
        st.markdown(f"**🗓️ {'Last' if admin else 'Your last'} 6 weeks** (one square a day, brighter = more practice)")
        st.markdown(E.heatmap_html(per_day), unsafe_allow_html=True)
        st.caption(f"Best streak: {best} day{'s' if best != 1 else ''} · Active days in the last 30 days: "
                   f"{sum(1 for d in days if d >= E.today() - dt.timedelta(days=29))}")
        week_rows = [a for a in mine_all if (C.parse_time(a["created_at"]) or eng["week"]) >= eng["week"]]
        m1, m2, m3 = st.columns(3)
        m1.metric("Tests this week", week_tests)
        m2.metric("Machines practised", len({x["machine_id"] for x in week_rows if x.get("machine_id")}))
        m3.metric("Results saved", sum(1 for x in week_rows if x["kind"] == "result_saved"))
        tried = {a.get("machine_id") for a in mine_all if a.get("machine_id")}
        popular = Counter(a["machine_id"] for a in eng["activity"] if a.get("machine_id") and a["machine_id"] not in tried)
        ideas = [mid for mid, _n in popular.most_common(3)]
        if admin:
            _activity_table(mine_all[:200])
        elif ideas:
            st.markdown("**💡 Your classmates are practising these, try them next**")
            for i, mid in enumerate(ideas):
                if st.button(f"🔬 {_machine_name(mid)}", key=f"ce_try_{i}", width="stretch"):
                    _open_machine(mid)
    if not admin:
        st.caption("Your college's admins can see your activity and submissions on ORINNCO. "
               "Classmates see only your first name, last initial and points.")


def _activity_table(rows):
    if rows:
        st.markdown("**🕘 Latest activity**")
        st.dataframe(pd.DataFrame([{"Time": C.ist(a["created_at"]), "What": ACTIVITY_LABELS.get(a["kind"], a["kind"]),
                                    "Machine": _machine_name(a.get("machine_id")), "Detail": a.get("detail") or ""} for a in rows]),
                     hide_index=True, width="stretch")


def _student_work(tasks):
    """A student's homework and classwork for the admin: what was given, sent in and graded."""
    if not tasks:
        st.info("No homework or classwork has been given to this student yet.")
        return
    for a, s in tasks:
        with st.container(border=True):
            st.markdown(_kind_badge(a["kind"]) + f"<b>{_esc(a['title'])}</b> "
                        + ('<span class="ce-pill green">Submitted</span>' if s else _countdown(a) if a["status"] == "open"
                           else '<span class="ce-pill red">Not submitted</span>')
                        + (' <span class="cp-badge late">Late</span>' if s and _is_late(a, s) else ""), unsafe_allow_html=True)
            if s:
                st.caption(f"Submitted {C.ist(s['submitted_at'])}" + (f" · Result: {s['headline']}" if s.get("headline") else "")
                           + (f" · File: {s['attachment_name']}" if s.get("attachment_name") else ""))
                if s.get("note"):
                    st.text(s["note"])
                st.caption(f"Grade: {s.get('grade') or '-'} · Feedback: {s.get('feedback') or '-'}" if s.get("reviewed_at")
                           else "Waiting for review. Grade it in 📥 Submissions.")
            else:
                st.caption(_due_text(a))


def _student_tasks(tasks, college, uid):
    if not tasks:
        st.info("You're all caught up. New homework and classwork from your teachers will appear here.")
        return
    st.markdown('<div class="ce-student-intro">Complete written assignments here or open the assigned virtual instrument to submit practical results.</div>', unsafe_allow_html=True)
    for a, s in sorted(tasks, key=lambda x: (x[1] is not None, x[0].get("due_at") or "9999")):
        with st.container(border=True):
            late = _is_late(a, s)
            st.markdown(_kind_badge(a["kind"]) + f"<b>{_esc(a['title'])}</b> " +
                        ('<span class="ce-pill green">Submitted</span>' if s else _countdown(a)) +
                        (' <span class="cp-badge late">Late</span>' if late and not s else ""), unsafe_allow_html=True)
            st.caption(" · ".join(filter(None, [f"Machine: {a['machine_name']}" if a.get("machine_name") else "Written answer",
                                                _due_text(a)])))
            if a.get("instructions"):
                st.markdown(a["instructions"])
            if s:
                st.success(f"Submitted on {C.ist(s['submitted_at'])}" + (f" · Result: {s['headline']}" if s.get("headline") else ""))
                if s.get("reviewed_at"):
                    st.info(f"Grade: **{s.get('grade') or '-'}** · Feedback: {s.get('feedback') or '-'}")
            if a.get("machine_id"):
                name = a["machine_name"] or _machine_name(a["machine_id"])
                if s and s.get("reviewed_at"):
                    st.caption("Your teacher has graded this, so it cannot be changed any more.")
                    if st.button(f"🔬 Practise again · {name}", key=f"cp_go_{a['id']}"):
                        _open_machine(a["machine_id"])
                else:
                    st.caption("Do every step of the practical in the right order. **📤 Submit to my college** then appears right under the machine."
                               + (" Submitting again replaces your earlier submission." if s else ""))
                    if st.button(f"🔁 Do it again & submit · {name}" if s else f"📤 Start & submit · {name}", key=f"cp_go_{a['id']}",
                                 type="secondary" if s else "primary"):
                        _open_machine(a["machine_id"], a["id"])
            else:
                if s and s.get("attachment_name"):
                    st.caption(f"Previously submitted file: {s['attachment_name']}")
                with st.form(f"cp_ans_{a['id']}"):
                    ans = st.text_area("Your answer", value=(s or {}).get("note") or "", height=110,
                                       placeholder="Type your answer here (optional if you attach a file).")
                    attachment = st.file_uploader(
                        "Attach assignment file",
                        type=["pdf", "doc", "docx", "jpg", "jpeg", "png", "webp"],
                        accept_multiple_files=False,
                        key=f"cp_answer_file_{a['id']}",
                        help="Upload a PDF, Word document or photo. Maximum 10 MB.")
                    st.caption("You can submit typed text, an uploaded file, or both.")
                    if st.form_submit_button("📤 Submit assignment", type="primary"):
                        try:
                            attachment_path = None
                            attachment_name = None
                            if attachment:
                                if attachment.size > 10 * 1024 * 1024:
                                    raise CollegeError("File must be 10 MB or smaller.")
                                ext = attachment.name.rsplit(".", 1)[-1].lower() if "." in attachment.name else ""
                                if ext not in {"pdf", "doc", "docx", "jpg", "jpeg", "png", "webp"}:
                                    raise CollegeError("Please upload a PDF, Word document or image.")
                                safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", attachment.name)[:120]
                                attachment_path = f"{college['id']}/{uid}/{a['id']}/{uuid.uuid4().hex}_{safe_name}"
                                C._db().storage.from_("college-submissions").upload(
                                    attachment_path, attachment.getvalue(),
                                    file_options={"content-type": attachment.type or "application/octet-stream",
                                                  "upsert": "false"})
                                attachment_name = safe_name
                            C.submit_note(a, ans, attachment_path=attachment_path,
                                          attachment_name=attachment_name)
                            st.success("Assignment submitted. Your teacher can now review your answer and file.")
                            st.rerun()
                        except CollegeError as exc:
                            st.warning(str(exc))
                        except Exception as exc:
                            st.error(f"Could not submit the assignment: {str(exc)[:180]}")
    _c, closed = C.my_tasks("closed")
    if closed:
        with st.expander(f"Closed tasks ({len(closed)})"):
            for a, s in closed:
                st.markdown(f"- {KIND_LABELS[a['kind']]}: **{a['title']}** · "
                            + (f"submitted, grade {s.get('grade') or '-'}" if s else "not submitted"))


# ------------------------------------------------------------------ under a machine result
def render_submit_box(m, data, prefix):
    """'Submit to my college' under a test result, for a student with an open task on this machine."""
    if not _me() or not data:
        return
    try:
        if not C.ready():
            return
        mem = C.my_membership()
        if not C.is_student_member(mem):
            return
        college, tasks = C.open_tasks_for_machine(m["id"])
    except Exception:
        return
    if data.get("assignment_id"):
        tasks = [(a, s) for a, s in tasks if str(a.get("id")) == str(data["assignment_id"])]
    if not tasks:
        return
    action_assessment = data.get("assessment") if isinstance(data, dict) else {}
    source = data.get("assessment_source") if isinstance(data, dict) else None
    verified_run = (
        isinstance(data, dict)
        and source == "browser_action_exam_verified"
        and data.get("machine_id") == m.get("id")
        and bool(data.get("run_id"))
        and data.get("prepared") is True
        and not data.get("skipped")
        and bool(data.get("res"))
        and bool(data.get("test"))
        and bool(data.get("sample"))
        and isinstance(action_assessment, dict)
        and action_assessment.get("steps_verified") is True
        and int(action_assessment.get("accuracy", 0)) >= 80
        and int(action_assessment.get("safety_mistakes", 1)) == 0
        and int(action_assessment.get("missed_steps", 1)) == 0
    )
    if not verified_run:
        return   # a practice test; the notice above the machine explains how to submit
    with st.container(border=True):
        st.markdown(f"**📤 Submit this result to {college['name']}**")
        labels = [f"{KIND_LABELS[a['kind']]}: {a['title']} · {_due_text(a)}" + (" (already submitted, this replaces it)" if s else "")
                  for a, s in tasks]
        i = st.selectbox("Task", range(len(tasks)), format_func=labels.__getitem__, key=f"{prefix}_cp_task_{m['id']}") \
            if len(tasks) > 1 else 0
        if len(tasks) == 1:
            st.caption(labels[0])
        note = st.text_input("Note for your teacher (optional)", key=f"{prefix}_cp_note_{m['id']}", max_chars=3000)
        if st.button("📤 Submit to my college", key=f"{prefix}_cp_submit_{m['id']}", type="primary"):
            try:
                C.submit_result(
                    tasks[i][0], data.get("test"), data.get("sample"), data.get("values"), data["res"], note,
                    assessment={
                        **(data.get("assessment") or {}),
                        "source": data.get("assessment_source"),
                        "machine_id": data.get("machine_id"),
                        "run_id": data.get("run_id"),
                        "prepared": data.get("prepared"),
                    },
                )
                from core.labtools_ui import TASK
                st.session_state[TASK] = None
                st.session_state["_college_sent"] = m["id"]
                st.rerun()
            except CollegeError as exc:
                st.warning(str(exc))
            except Exception:
                st.error("Could not submit right now. Please try again.")
