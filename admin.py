"""🛠️ Founder Admin Dashboard (/admin). Opens only for the emails in ADMIN_EMAILS."""
import datetime as dt

import pandas as pd
import streamlit as st

from core import admin_tools as at
from core import billing

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def _d(v):
    t = at._time(v)
    return t.astimezone(IST).strftime("%d %b %Y, %I:%M %p") if t else "-"


if not at.verify_admin():
    st.error("This page is only for the ORINNCO admin.")
    st.stop()

if not billing.certificates_ready():  # same check: is the service key set?
    st.title("🛠️ Admin Dashboard")
    st.warning("**One step left:** the dashboard needs the Supabase *service key* to read all users and data.")
    st.markdown("""
1. Open **Supabase → Project Settings → API Keys**. Copy the **secret** key (older projects call it `service_role`).
2. Open **Streamlit Cloud → Manage app → Settings → Secrets** and add this line:
```
SUPABASE_SERVICE_ROLE_KEY = "paste the key here"
```
3. Click **Save**, then **Reboot app**.

This key can read and change everything, so keep it only in Streamlit secrets. Never put it on GitHub or share it.
""")
    st.stop()

st.title("🛠️ Admin Dashboard")
st.caption("Only you can see this page. Times are in IST.")
if st.button("🔄 Refresh data"):
    st.cache_data.clear()


@st.cache_data(ttl=60, show_spinner="Loading users...")
def load_users():
    return at.list_users()


try:
    users = load_users()
except Exception:
    users = []
    st.error("Could not load users. Check that SUPABASE_SERVICE_ROLE_KEY is the secret (service) key, not the anon key.")

subs = at.subscriptions_by_user()
now = dt.datetime.now(dt.timezone.utc)
new7 = sum(1 for u in users if u["created_at"] and u["created_at"] > now - dt.timedelta(days=7))
new30 = sum(1 for u in users if u["created_at"] and u["created_at"] > now - dt.timedelta(days=30))
active7 = sum(1 for u in users if u["last_sign_in_at"] and u["last_sign_in_at"] > now - dt.timedelta(days=7))


def _is_pro(row):
    if not row or row.get("status") != "active" or row.get("plan") not in billing.PRO_PLANS:
        return False
    end = at._time(row.get("current_period_end"))
    return end is None or end > now


pro_count = sum(1 for r in subs.values() if _is_pro(r))
ideas = at.fetch("idea_submissions")
enquiries = at.fetch("institution_enquiries")

c = st.columns(6)
c[0].metric("Total users", len(users))
c[1].metric("New (7 days)", new7)
c[2].metric("New (30 days)", new30)
c[3].metric("Active (7 days)", active7)
c[4].metric("New ideas", sum(1 for i in ideas if i.get("status") == "Submitted"))
c[5].metric("New college leads", sum(1 for e in enquiries if e.get("status") == "new"))

if billing.free_launch():
    st.info(f"🎉 **Free launch is ON**: everyone has every Pro feature. Paid Pro / college accounts on record: {pro_count}. "
            "To start charging, set `FREE_LAUNCH = False` in core/billing.py and add the Razorpay keys.")
else:
    st.info(f"💳 **Paid plans are ON**. Active Pro / college accounts: {pro_count}. "
            f"Razorpay keys: {'✅ set' if billing.payments_ready() else '❌ missing'}"
            f"{' (TEST mode)' if billing.is_test_mode() else ''}.")

t_over, t_users, t_ideas, t_leads, t_money = st.tabs(
    ["📊 Overview", "👥 Users & Pro", "💡 Ideas", "🏫 College enquiries", "💳 Payments & certificates"])

# ---------------- Overview ----------------
with t_over:
    st.subheader("Sign-ups in the last 30 days")
    days = pd.date_range(end=pd.Timestamp.now(tz=IST).normalize(), periods=30, freq="D")
    per_day = pd.Series(0, index=days.date)
    for u in users:
        if u["created_at"]:
            d = u["created_at"].astimezone(IST).date()
            if d in per_day.index:
                per_day[d] += 1
    st.bar_chart(per_day.rename("Sign-ups"))
    st.subheader("Activity in the app")
    cols = st.columns(4)
    for i, (table, label, icon) in enumerate(at.ACTIVITY_TABLES):
        n = at.count_rows(table)
        cols[i % 4].metric(f"{icon} {label}", "-" if n is None else n)
    st.caption("A dash (-) means that table has not been created in Supabase yet.")

# ---------------- Users & Pro ----------------
with t_users:
    search = st.text_input("Search by email", placeholder="e.g. gmail.com")
    rows = []
    for u in sorted(users, key=lambda x: x["created_at"] or now, reverse=True):
        if search and search.lower() not in (u["email"] or "").lower():
            continue
        s = subs.get(u["id"])
        plan = "Free"
        if _is_pro(s):
            plan = ("College" if s["plan"] == "college" else "Pro") + " until " + _d(s["current_period_end"])[:11]
        rows.append({"Email": u["email"], "Signed up": _d(u["created_at"]), "Last login": _d(u["last_sign_in_at"]),
                     "Email confirmed": "✅" if u["confirmed"] else "❌", "Plan": plan})
    st.caption(f"{len(rows)} users")
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    st.subheader("Give or remove Pro")
    by_email = {u["email"]: u for u in users if u["email"]}
    pick = st.selectbox("User", sorted(by_email), index=None, placeholder="Choose a user email")
    if pick:
        col1, col2, col3 = st.columns(3)
        days_n = col1.number_input("Days", min_value=1, max_value=3650, value=365)
        kind = col2.selectbox("Plan", ["pro", "college"])
        if col3.button("✅ Give Pro", type="primary", width="stretch"):
            end = at.grant_pro(by_email[pick]["id"], days_n, kind)
            st.success(f"{pick} now has {kind} until {_d(end)[:11]}.")
            st.cache_data.clear()
        if col3.button("❌ Remove Pro", width="stretch"):
            at.remove_pro(by_email[pick]["id"])
            st.success(f"Pro removed from {pick}.")
    st.caption("To block or delete a user, use Supabase → Authentication → Users.")

# ---------------- Ideas ----------------
with t_ideas:
    status_filter = st.multiselect("Show status", at.IDEA_STATUSES, default=at.IDEA_STATUSES)
    shown = [i for i in ideas if i.get("status") in status_filter or i.get("status") not in at.IDEA_STATUSES]
    st.caption(f"{len(shown)} of {len(ideas)} ideas")
    for idea in shown:
        with st.expander(f"{idea.get('status')} · {idea.get('title')} · {idea.get('applicant_name')} · {_d(idea.get('created_at'))[:11]}"):
            st.markdown(f"**Type:** {idea.get('submission_type')} · **Sector:** {idea.get('sector')} · **Stage:** {idea.get('stage')}")
            st.markdown(f"**Email:** {idea.get('email')} · **Institution:** {idea.get('institution') or '-'} · "
                        f"**Team size:** {idea.get('team_size') or '-'}")
            st.markdown(f"**Problem:** {idea.get('problem')}")
            st.markdown(f"**Solution:** {idea.get('solution')}")
            for key, label in [("novelty", "What is new"), ("target_users", "Target users"), ("team_details", "Team"),
                               ("funding_needed_inr", "Funding needed (₹)"), ("use_of_funds", "Use of funds"),
                               ("milestones", "Milestones"), ("ip_status", "IP status")]:
                if idea.get(key):
                    st.markdown(f"**{label}:** {idea[key]}")
            cur = idea.get("status") if idea.get("status") in at.IDEA_STATUSES else "Submitted"
            new = st.selectbox("Status", at.IDEA_STATUSES, index=at.IDEA_STATUSES.index(cur), key=f"idea_{idea['id']}")
            if new != cur and st.button("Save status", key=f"save_idea_{idea['id']}", type="primary"):
                at.set_status("idea_submissions", idea["id"], new)
                st.success(f"Status changed to {new}. The student sees it on their Submit Idea page.")
                st.rerun()

# ---------------- College enquiries ----------------
with t_leads:
    st.caption(f"{len(enquiries)} enquiries")
    for e in enquiries:
        with st.expander(f"{e.get('status')} · {e.get('institution')} · {e.get('city') or ''} · {_d(e.get('created_at'))[:11]}"):
            st.markdown(f"**Contact:** {e.get('contact_name')} ({e.get('role') or '-'}) · **Email:** {e.get('email')} · "
                        f"**Phone:** {e.get('phone') or '-'}")
            st.markdown(f"**Courses:** {e.get('courses') or '-'} · **Students:** {e.get('students') or '-'}")
            if e.get("message"):
                st.markdown(f"**Message:** {e['message']}")
            cur = e.get("status") if e.get("status") in at.ENQUIRY_STATUSES else "new"
            new = st.selectbox("Status", at.ENQUIRY_STATUSES, index=at.ENQUIRY_STATUSES.index(cur), key=f"enq_{e['id']}")
            if new != cur and st.button("Save status", key=f"save_enq_{e['id']}", type="primary"):
                at.set_status("institution_enquiries", e["id"], new)
                st.rerun()

# ---------------- Payments & certificates ----------------
with t_money:
    pays = at.fetch("payments")
    paid = [p for p in pays if p.get("status") == "paid"]
    m = st.columns(3)
    m[0].metric("Paid payments", len(paid))
    m[1].metric("Revenue", f"₹{sum(p['amount_paise'] for p in paid) // 100:,}")
    m[2].metric("Certificates", at.count_rows("certificates") or 0)
    if pays:
        st.dataframe(pd.DataFrame([{"Date": _d(p.get("created_at")), "Email": p.get("email"),
                                    "Plan": billing.PLANS.get(p.get("plan_id"), {}).get("name", p.get("plan_id")),
                                    "₹": p["amount_paise"] // 100, "Status": p.get("status")} for p in pays]),
                     width="stretch", hide_index=True)
    else:
        st.caption("No payments yet.")
    certs = at.fetch("certificates", order="issued_at")
    if certs:
        st.dataframe(pd.DataFrame([{"ID": c["id"], "Name": c["full_name"], "Course": c["course_title"],
                                    "Score %": c["score"], "Issued": _d(c["issued_at"])} for c in certs]),
                     width="stretch", hide_index=True)
