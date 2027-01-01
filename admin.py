"""🛠️ Founder Admin Dashboard (/admin). Opens only for the emails in ADMIN_EMAILS."""
import datetime as dt

import pandas as pd
import streamlit as st

from core import admin_tools as at
from core import billing
from core.payment_reporting import format_payment, format_revenue, format_revenue_totals, revenue_transaction_count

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

st.markdown("""
<style>
/* Admin workspace polish */
div[data-testid="stTabs"] button[role="tab"] {
    border-radius: 10px 10px 0 0; padding: 10px 13px; font-weight: 650;
}
div[data-testid="stMetric"] {
    background: linear-gradient(145deg, rgba(15,23,42,.055), rgba(59,130,246,.045));
    border: 1px solid rgba(100,116,139,.20); border-radius: 14px;
    padding: 13px 15px; min-height: 105px;
}
div[data-testid="stMetricLabel"] p { font-size: 12px; font-weight: 650; }
div[data-testid="stMetricValue"] { font-size: 25px; font-weight: 800; }
.admin-hero {
    border: 1px solid rgba(59,130,246,.24); border-radius: 18px;
    padding: 20px 23px; margin: 4px 0 18px;
    background: linear-gradient(115deg, rgba(8,47,73,.96), rgba(30,27,75,.96));
}
.admin-kicker { color:#7dd3fc; font-size:11px; font-weight:800; letter-spacing:2px; }
.admin-heading { color:#f8fafc; font-size:26px; font-weight:850; margin-top:4px; }
.admin-sub { color:#cbd5e1; font-size:13px; margin-top:4px; }
.admin-section {
    font-size:18px; font-weight:800; padding:3px 0 9px;
    border-bottom:1px solid rgba(100,116,139,.22); margin:12px 0 14px;
}
.premium-panel {
    border:1px solid rgba(59,130,246,.28); border-radius:16px;
    padding:16px 18px; background:linear-gradient(120deg,rgba(37,99,235,.08),rgba(124,58,237,.07));
    margin:5px 0 14px;
}
</style>
<div class="admin-hero">
  <div class="admin-kicker">ORINNCO • FOUNDER WORKSPACE</div>
  <div class="admin-heading">Admin Control Panel</div>
  <div class="admin-sub">Manage users, Premium access, platform activity and support from one place · All times in IST</div>
</div>
""", unsafe_allow_html=True)
if st.button("🔄 Refresh data"):
    st.cache_data.clear()

with st.expander("🔑 Change my login email"):
    st.caption("Log in with a different email from now on. Your account, data and password stay the same, "
               "and the new email works at once (no confirmation mail).")
    with st.form("admin_change_email"):
        new_login = st.text_input("New login email", placeholder="hello@orinnco.com")
        login_pw = st.text_input("Current password", type="password", autocomplete="current-password")
        change_login = st.form_submit_button("Change login email", type="primary")
    if change_login:
        try:
            done_email = at.change_own_email(new_login, login_pw)
            st.success(f"Done. From now on log in with **{done_email}** and your same password.")
        except ValueError as exc:
            st.warning(str(exc))
        except Exception as exc:  # admin-only page: show the real reason
            st.error(f"Could not change the email: {str(exc)[:400]}")
            st.info("You can use the second way below instead: Supabase sends a confirmation link.")
    st.markdown("**Or change it with a confirmation email**")
    st.caption("Supabase sends a link to the new email (and to your current email too if 'Secure email change' is on "
               "in Supabase). Open the link in each mail; then log in with the new email and your same password.")
    with st.form("admin_change_email_link"):
        new_login2 = st.text_input("New login email ", placeholder="hello@orinnco.com")
        login_pw2 = st.text_input("Current password ", type="password", autocomplete="current-password")
        send_link = st.form_submit_button("Send confirmation link")
    if send_link:
        try:
            sent_to = at.request_own_email_change(new_login2, login_pw2)
            st.success(f"Link sent to **{sent_to}**. Check that inbox (and your current inbox), open the link, "
                       "then log in with the new email.")
        except ValueError as exc:
            st.warning(str(exc))
        except Exception as exc:
            st.error(f"Could not send the link: {str(exc)[:400]}")


with st.expander("🔒 Change my admin password"):
    st.caption("Update the password used to sign in to ORINNCO. This changes your Supabase login password; it does not change your Zoho Mail password.")
    with st.form("admin_change_password"):
        current_admin_pw = st.text_input("Current password", type="password", autocomplete="current-password")
        new_admin_pw = st.text_input("New password", type="password", autocomplete="new-password")
        confirm_admin_pw = st.text_input("Confirm new password", type="password", autocomplete="new-password")
        save_admin_pw = st.form_submit_button("Update admin password", type="primary")
    if save_admin_pw:
        try:
            at.change_own_password(current_admin_pw, new_admin_pw, confirm_admin_pw)
            st.success("Admin login password updated successfully. Use the new password next time you sign in.")
        except ValueError as exc:
            st.warning(str(exc))
        except Exception as exc:
            st.error(f"Could not change the password: {str(exc)[:350]}")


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
    return billing.has_paid_plan(row) if row else False


pro_count = sum(1 for r in subs.values() if _is_pro(r))
ideas = at.fetch("idea_submissions")
enquiries = at.fetch("institution_enquiries")
feedback_items = at.fetch("user_feedback")
support_tickets = at.fetch("support_tickets")

admin_sections = [
    "📊 Overview", "👥 Users & Premium", "💡 Ideas", "💬 Feedback",
    "🛟 Support tickets", "🏫 College enquiries", "🧪 Equipment enquiries",
    "💳 Payments & certificates", "⚙️ System & controls", "📄 Agreements"
]
# The same left drawer as the main ☰ menu, with the sections in groups.
ADMIN_MENU = [
    ("📊 OVERVIEW", ["📊 Overview"]),
    ("👥 PEOPLE & PREMIUM", ["👥 Users & Premium", "🛟 Support tickets", "💬 Feedback", "💡 Ideas"]),
    ("📨 ENQUIRIES", ["🏫 College enquiries", "🧪 Equipment enquiries"]),
    ("💳 MONEY", ["📄 Agreements", "💳 Payments & certificates"]),
    ("⚙️ SYSTEM", ["⚙️ System & controls"]),
]
ADMIN_COUNTS = {"🛟 Support tickets": len(support_tickets), "💬 Feedback": len(feedback_items),
                "💡 Ideas": len(ideas), "🏫 College enquiries": len(enquiries)}
if st.session_state.get("admin_section_nav") not in admin_sections:
    st.session_state["admin_section_nav"] = admin_sections[0]
admin_section = st.session_state["admin_section_nav"]

st.markdown("""
<style>
/* Admin bar under the ORINNCO header, styled like the main bar */
.st-key-admin_bar {
    background: linear-gradient(90deg, rgba(15,20,36,.97), rgba(18,15,38,.97));
    border: 1px solid #2b3550; border-radius: 14px; padding: 8px 12px; margin-bottom: 10px;
    box-shadow: 0 8px 30px rgba(0,0,0,.25); position: relative;
}
.st-key-admin_bar::after {
    content: ""; position: absolute; left: 12px; right: 12px; bottom: -1px; height: 1px;
    background: linear-gradient(90deg, transparent, #38bdf8 30%, #a78bfa 70%, transparent); opacity: .55;
}
.st-key-admin_bar > div { width: auto !important; flex: 0 0 auto; }
.st-key-admin_menu_btn button {
    min-height: 38px !important; border-radius: 10px !important; white-space: nowrap !important;
    color: #e2e8ff !important; background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(255,255,255,0.18) !important; font-weight: 700 !important;
}
.st-key-admin_menu_btn button:hover { border-color: #7dd3fc !important; }
.admin-bar-kicker { color: #7dd3fc; font-size: 10px; font-weight: 800; letter-spacing: 3px; line-height: 1.1; }
.admin-bar-title { color: #e2e8ff; font-size: 17px; font-weight: 800; line-height: 1.3; }
/* Drawer: same look as the main ☰ menu */
[role="dialog"]:has(.st-key-admin_menu_panel) {
    position: fixed !important; left: 0 !important; top: 0 !important;
    margin: 0 !important; height: 100vh !important; max-height: 100vh !important;
    width: 360px !important; max-width: 92vw !important;
    border-radius: 0 18px 18px 0 !important;
    background: linear-gradient(180deg, #0f1424, #120f26) !important; overflow-y: auto !important;
}
[role="dialog"]:has(.st-key-admin_menu_panel) h2 { color: #7dd3fc !important; letter-spacing: 2px; }
.st-key-admin_menu_panel [data-testid="stCaptionContainer"] { color: #7dd3fc !important; letter-spacing: 2px; font-weight: 700; }
.st-key-admin_menu_panel button {
    justify-content: flex-start !important; padding: 8px 14px !important; border-radius: 12px !important;
    background: rgba(255,255,255,0.04) !important; border: 1px solid #2b3550 !important; color: #e2e8ff !important;
}
.st-key-admin_menu_panel button > div, .st-key-admin_menu_panel button p {
    justify-content: flex-start !important; text-align: left !important; width: 100%; }
.st-key-admin_menu_panel button:hover { border-color: #7dd3fc !important; background: rgba(56,189,248,0.08) !important; }
.st-key-admin_menu_panel button[kind="primary"] {
    background: linear-gradient(90deg, #1769aa, #7045b5) !important; border: none !important; color: #fff !important; }
.st-key-admin_menu_panel p { color: #e2e8ff; }
</style>
""", unsafe_allow_html=True)


@st.dialog("ORINNCO · ADMIN")
def admin_menu():
    """Left drawer with every admin section, like the main ☰ menu."""
    with st.container(key="admin_menu_panel"):
        for group, names in ADMIN_MENU:
            st.caption(group)
            for name in names:
                count = ADMIN_COUNTS.get(name)
                label = name + (f"  ·  {count}" if count else "")
                active = name == st.session_state.get("admin_section_nav")
                if st.button(label, key="admin_nav_" + str(admin_sections.index(name)), width="stretch",
                             type="primary" if active else "secondary"):
                    st.session_state["admin_section_nav"] = name
                    st.rerun()
        st.caption("ORINNCO · COMMAND CENTRE")


with st.container(key="admin_bar", horizontal=True, vertical_alignment="center", gap="medium"):
    if st.button("☰  Admin menu", key="admin_menu_btn", help="All admin sections"):
        admin_menu()
    st.markdown(f'<div class="admin-bar-kicker">ADMIN · COMMAND CENTRE</div>'
                f'<div class="admin-bar-title">{admin_section}</div>', unsafe_allow_html=True)


# ---------------- Overview ----------------
if admin_section == admin_sections[0]:
    overview_payments = at.fetch("payments")
    successful_payments = [
        p for p in overview_payments
        if str(p.get("status", "")).lower() in ("paid", "captured", "success", "successful")
    ]
    try:
        overview_college_orders = (billing.service_client().table("college_plan_orders")
                                   .select("amount_paise,amount_minor,currency,country,status")
                                   .in_("status", ["paid", "activated"]).limit(1000).execute().data or [])
    except Exception:
        overview_college_orders = []
    try:
        revenue_totals = (billing.service_client().rpc("orinnco_revenue_totals", {}).execute().data or [])
        revenue_display = format_revenue_totals(revenue_totals)
        revenue_transactions = revenue_transaction_count(revenue_totals)
    except Exception:
        revenue_display = format_revenue(successful_payments + overview_college_orders)
        revenue_transactions = len(successful_payments) + len(overview_college_orders)
    free_users = max(0, len(users) - pro_count)

    st.markdown("""
    <style>
    .oc-hero {
      background:linear-gradient(112deg,#10172d 0%,#17183b 58%,#102d3d 100%);
      border:1px solid rgba(129,140,248,.27); border-radius:18px;
      padding:17px 20px; margin:2px 0 15px;
    }
    .oc-kicker {font-size:10px;letter-spacing:2px;font-weight:800;color:#67e8f9;}
    .oc-title {font-size:25px;line-height:1.25;font-weight:850;color:#f8fafc;margin-top:4px;}
    .oc-sub {font-size:12px;color:#a5b4c9;margin-top:4px;}
    .oc-kpi {
      min-height:122px;border-radius:15px;padding:15px 16px;
      border:1px solid rgba(148,163,184,.22);
      background:linear-gradient(145deg,rgba(26,35,65,.96),rgba(16,24,45,.96));
      margin-bottom:12px;
    }
    .oc-kpi-label {font-size:11px;font-weight:700;color:#b5c2d7;letter-spacing:.45px;}
    .oc-kpi-value {font-size:25px;font-weight:850;color:#f8fafc;margin:8px 0 3px;}
    .oc-kpi-note {font-size:10px;color:#94a3b8;}
    .oc-kpi-a {border-color:rgba(192,132,252,.48);background:linear-gradient(145deg,rgba(76,29,149,.34),rgba(17,24,48,.96));}
    .oc-kpi-b {border-color:rgba(103,232,249,.42);background:linear-gradient(145deg,rgba(8,105,120,.30),rgba(17,24,48,.96));}
    .oc-kpi-c {border-color:rgba(167,139,250,.45);background:linear-gradient(145deg,rgba(91,33,182,.28),rgba(17,24,48,.96));}
    .oc-kpi-d {border-color:rgba(45,212,191,.42);background:linear-gradient(145deg,rgba(13,98,91,.28),rgba(17,24,48,.96));}
    .oc-panel {
      background:linear-gradient(145deg,rgba(18,27,49,.96),rgba(13,20,38,.96));
      border:1px solid rgba(148,163,184,.20);border-radius:16px;
      padding:14px 16px;margin:0 0 12px;
    }
    .oc-panel-title {font-size:14px;font-weight:800;color:#eaf2ff;margin-bottom:2px;}
    .oc-panel-sub {font-size:10px;color:#94a3b8;}
    </style>
    <div class="oc-hero">
      <div class="oc-kicker">ORINNCO • FOUNDER COMMAND CENTRE</div>
      <div class="oc-title">Platform Overview</div>
      <div class="oc-sub">A live snapshot of your research platform · refreshed with current account and payment records</div>
    </div>
    """, unsafe_allow_html=True)

    k = st.columns(4)
    kpis = [
        ("TOTAL USERS", f"{len(users):,}", "All registered accounts", "oc-kpi-a"),
        ("TOTAL REVENUE", revenue_display, f"{revenue_transactions} successful payments / orders", "oc-kpi-b"),
        ("ACTIVE USERS", f"{active7:,}", "Signed in during last 7 days", "oc-kpi-c"),
        ("PREMIUM USERS", f"{pro_count:,}", "Active paid or gifted plans", "oc-kpi-d"),
    ]
    for col, (label, value, note, style) in zip(k, kpis):
        with col:
            st.markdown(
                f'<div class="oc-kpi {style}"><div class="oc-kpi-label">{label}</div>'
                f'<div class="oc-kpi-value">{value}</div><div class="oc-kpi-note">{note}</div></div>',
                unsafe_allow_html=True
            )

    st.markdown('<div class="oc-panel-title">Growth & account mix</div>', unsafe_allow_html=True)
    left, right = st.columns([1.8, 1])
    with left:
        st.markdown('<div class="oc-panel"><div class="oc-panel-title">User Growth</div><div class="oc-panel-sub">New registrations · last 30 days</div></div>', unsafe_allow_html=True)
        days = pd.date_range(end=pd.Timestamp.now(tz=IST).normalize(), periods=30, freq="D")
        signups = pd.Series(0, index=days.date, dtype="int64")
        for user in users:
            created = user.get("created_at")
            if created:
                day = created.astimezone(IST).date()
                if day in signups.index:
                    signups[day] += 1
        st.area_chart(signups.rename("New accounts"), height=245, color="#a855f7")
    with right:
        st.markdown('<div class="oc-panel"><div class="oc-panel-title">Account Distribution</div><div class="oc-panel-sub">Premium vs free accounts</div></div>', unsafe_allow_html=True)
        mix = pd.DataFrame({"Plan": ["Free", "Premium"], "Accounts": [free_users, pro_count]})
        st.vega_lite_chart(
            mix,
            {
                "mark": {"type": "arc", "innerRadius": 62, "outerRadius": 105, "stroke": "#111827", "strokeWidth": 2},
                "encoding": {
                    "theta": {"field": "Accounts", "type": "quantitative"},
                    "color": {"field": "Plan", "type": "nominal",
                              "scale": {"domain": ["Free", "Premium"], "range": ["#22d3ee", "#a855f7"]},
                              "legend": {"orient": "bottom", "labelColor": "#cbd5e1", "title": None}},
                    "tooltip": [{"field": "Plan"}, {"field": "Accounts"}]
                },
                "view": {"stroke": None},
                "background": "transparent",
                "height": 220
            },
            use_container_width=True
        )

    st.markdown('<div class="oc-panel-title">Engagement & latest accounts</div>', unsafe_allow_html=True)
    lower_left, lower_right = st.columns([1.15, 1])
    with lower_left:
        st.markdown('<div class="oc-panel"><div class="oc-panel-title">User Engagement</div><div class="oc-panel-sub">Users whose latest sign-in was on each of the last 7 days</div></div>', unsafe_allow_html=True)
        week = pd.date_range(end=pd.Timestamp.now(tz=IST).normalize(), periods=7, freq="D")
        signins = pd.Series(0, index=[d.strftime("%a") for d in week], dtype="int64")
        for user in users:
            last_login = user.get("last_sign_in_at")
            if last_login:
                day = last_login.astimezone(IST).date()
                if day in [d.date() for d in week]:
                    signins[day.strftime("%a")] += 1
        st.bar_chart(signins.rename("Accounts"), height=220, color="#22d3ee")
    with lower_right:
        st.markdown('<div class="oc-panel"><div class="oc-panel-title">Recent Sign-ups</div><div class="oc-panel-sub">Newest registered accounts</div></div>', unsafe_allow_html=True)
        recent = sorted(users, key=lambda user: user.get("created_at") or now, reverse=True)[:6]
        recent_rows = [{
            "User": (u.get("name") or u.get("email") or "User")[:27],
            "Joined": _d(u.get("created_at"))[:11],
            "Plan": "Premium" if billing.has_paid_plan(subs.get(u["id"])) else "Free"
        } for u in recent]
        if recent_rows:
            st.dataframe(pd.DataFrame(recent_rows), width="stretch", hide_index=True, height=245)
        else:
            st.info("No registered users yet.")

    st.caption(
        f"New users: {new7} in 7 days · {new30} in 30 days · "
        f"Open support requests: {sum(1 for item in support_tickets if item.get('status') not in ('Resolved', 'Closed'))} · "
        f"Last refreshed: {dt.datetime.now(IST).strftime('%d %b %Y, %I:%M:%S %p')} IST"
    )

# ---------------- Users & Premium ----------------
def _plan_text(row):
    if _is_pro(row):
        end = at._time(row.get("current_period_end"))
        until = "lifetime" if end and end.year > now.year + 50 else "until " + _d(row["current_period_end"])[:11]
        kind = {"college": "College", "researcher": "Researcher / College Student"}.get(row["plan"], "Student")
        return f"{kind} {until}" + (" 🎁" if row.get("source") == "admin_gift" else "")
    if row and row.get("launch_excluded"):
        return "Free · must pay ⚠️"
    return "Free"


if admin_section == admin_sections[1]:
    st.markdown('<div class="admin-section">Users & Premium management</div>', unsafe_allow_html=True)
    st.markdown('<div class="admin-section">Premium access control</div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("#### ⭐ Premium switch")
        secret_override = billing._truthy(billing._secret("FREE_LAUNCH"))
        launch_on = billing.free_launch()
        sw1, sw2 = st.columns([3, 2], vertical_alignment="center")
        with sw1:
            if launch_on:
                st.success(f"🎉 **Free launch is ON**: every user gets every Pro feature (except users you asked to upgrade). "
                           f"Pro / college accounts on record: {pro_count}.")
            else:
                st.info(f"💳 **Paid plans are ON**: only Pro / college users get Pro features. Active: {pro_count}. "
                        f"Razorpay keys: {'✅ set' if billing.payments_ready() else '❌ missing'}"
                        f"{' (TEST mode)' if billing.is_test_mode() else ''}.")
        with sw2:
            if secret_override is not None:
                st.caption("The FREE_LAUNCH line in Streamlit secrets decides this. Remove it to use this switch.")
            else:
                want = st.toggle("Free launch (everything free)", value=launch_on, key="admin_free_launch")
                if want != launch_on:
                    try:
                        at.set_app_setting("free_launch", "true" if want else "false")
                        st.success("Saved. Every user sees the change within a minute.")
                        st.rerun()
                    except Exception:
                        st.error("Could not save. Run supabase/migrations/20261218120000_admin_controls.sql in Supabase first.")

    premium_count = sum(1 for row in subs.values() if _is_pro(row))
    free_count = max(0, len(users) - premium_count)
    uc = st.columns(3)
    uc[0].metric("👥 All users", len(users))
    uc[1].metric("✨ Premium", premium_count)
    uc[2].metric("🆓 Free accounts", free_count)
    st.caption("Search accounts, review their plan and manage Premium access from the controls below.")
    f1, f2 = st.columns([3, 2])
    search = f1.text_input("Search by email, name or college", placeholder="e.g. gmail.com or AIIMS")
    plan_filter = f2.selectbox("Show", ["Everyone", "Premium only", "Free only", "Asked to upgrade"])
    rows = []
    for u in sorted(users, key=lambda x: x["created_at"] or now, reverse=True):
        if search and search.lower() not in " ".join([u["email"] or "", u.get("name") or "", u.get("institution") or ""]).lower():
            continue
        s_row = subs.get(u["id"])
        if plan_filter == "Premium only" and not _is_pro(s_row):
            continue
        if plan_filter == "Free only" and _is_pro(s_row):
            continue
        if plan_filter == "Asked to upgrade" and not (s_row and s_row.get("launch_excluded")):
            continue
        rows.append({"Email": u["email"], "Name": u.get("name") or "-", "College / institute": u.get("institution") or "-",
                     "Plan": _plan_text(s_row), "Signed up": _d(u["created_at"]),
                     "Last login": _d(u["last_sign_in_at"]), "Email confirmed": "✅" if u["confirmed"] else "❌",
                     "Note": (s_row or {}).get("note") or ""})
    st.caption(f"{len(rows)} users")
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    st.markdown('<div class="admin-section">Individual account controls</div>', unsafe_allow_html=True)
    by_email = {u["email"]: u for u in users if u["email"]}
    pick = st.selectbox("User", sorted(by_email), index=None, placeholder="Type or choose a user email")
    if pick:
        uid = by_email[pick]["id"]
        current = subs.get(uid)
        with st.container(border=True):
            st.markdown("##### 👤 Selected account")
            st.markdown(f"**{pick}**")
            st.markdown(f"**Current plan:** {_plan_text(current)}")
            if current and current.get("note"):
                st.caption(f"Private admin note: {current.get('note')}")

        give, ask, msg = st.tabs(["🎁 Give Premium free", "⭐ Ask to buy Premium", "📣 Send a message"])
        with give:
            with st.form("admin_give"):
                g1, g2, g3 = st.columns(3)
                length = g1.selectbox("For how long", ["30 days", "6 months", "1 year", "Lifetime", "Custom days"])
                custom = g2.number_input("Custom days", min_value=1, max_value=3650, value=90)
                # College Premium comes only from a college's purchase, so it cannot be gifted here.
                kind = g3.selectbox("Plan", ["pro", "researcher"],
                                    format_func={"pro": "Student", "researcher": "Researcher / College Student"}.get)
                note = st.text_input("Private note (only you see it)", placeholder="e.g. topper of BSc batch, beta tester")
                tell = st.checkbox("Tell the user with a message in the app", value=True)
                if st.form_submit_button("🎁 Give Premium", type="primary"):
                    days = {"30 days": 30, "6 months": 182, "1 year": 365, "Lifetime": None}.get(length, custom)
                    try:
                        end = at.grant_pro(uid, days, kind, note or None)
                        if tell:
                            at.send_notice(uid, "🎁 You have been given the ORINNCO "
                                           + {"college": "College plan", "researcher": "Researcher / College Student plan"}.get(kind, "Student plan")
                                           + (" for lifetime" if days is None else f" until {_d(end)[:11]}")
                                           + ". Enjoy every Premium feature!", "gift")
                        st.success(f"{pick} now has the {({'college': 'College', 'researcher': 'Researcher / College Student'}).get(kind, 'Student')} plan " + ("for lifetime." if days is None else f"until {_d(end)[:11]}."))
                        st.cache_data.clear()
                    except Exception:
                        st.error("Could not save. Check the service key and run the latest Supabase migration.")
        with ask:
            st.caption("Ends the user's Premium now. They keep every free tool. During the free launch they also "
                       "lose the free Pro access until they buy a plan.")
            with st.form("admin_ask"):
                text = st.text_area("Message to the user", value="Your free Premium access has ended. Upgrade to "
                                    "ORINNCO Pro to keep using the 3D labs, certificates and every Pro feature.")
                note = st.text_input("Private note", key="ask_note")
                if st.form_submit_button("⭐ Ask to buy Premium", type="primary"):
                    try:
                        at.remove_pro(uid, ask_to_upgrade=True, note=note or None)
                        if text.strip():
                            at.send_notice(uid, text, "upgrade")
                        st.success(f"{pick} now has to buy Premium. They will see your message.")
                        st.cache_data.clear()
                    except Exception:
                        st.error("Could not save. Check the service key and run the latest Supabase migration.")
            c1, c2 = st.columns(2)
            if current and current.get("launch_excluded") and c1.button("↩️ Give back free-launch access", width="stretch"):
                at.allow_free_launch(uid)
                st.success("Done. This user gets the free launch again.")
                st.cache_data.clear()
            if _is_pro(current) and c2.button("❌ Remove Premium quietly (no message)", width="stretch"):
                at.remove_pro(uid)
                st.success(f"Premium removed from {pick}.")
                st.cache_data.clear()
        with msg:
            with st.form("admin_msg", clear_on_submit=True):
                text = st.text_area("Message", placeholder="It appears at the top of the app until the user dismisses it.")
                kind = st.selectbox("Type", ["info", "upgrade", "gift"],
                                    format_func=lambda k: {"info": "📣 Information", "upgrade": "⭐ Upgrade request",
                                                           "gift": "🎁 Good news"}[k])
                if st.form_submit_button("Send", type="primary"):
                    if not text.strip():
                        st.warning("Please write a message.")
                    else:
                        try:
                            at.send_notice(uid, text, kind)
                            st.success("Sent.")
                        except Exception:
                            st.error("Could not send. Run the latest Supabase migration first.")

    with st.expander("🎁 Give Premium to many users at once"):
        many = st.multiselect("Users", sorted(by_email))
        m1, m2 = st.columns(2)
        days_n = m1.number_input("Days", min_value=1, max_value=3650, value=30, key="bulk_days")
        if m2.button("Give Premium to all selected", disabled=not many, type="primary"):
            for email_ in many:
                at.grant_pro(by_email[email_]["id"], days_n, "pro", "bulk gift")
            st.success(f"Gave {days_n} days of Pro to {len(many)} users.")
            st.cache_data.clear()
    st.caption("To block or delete a user, use Supabase → Authentication → Users.")

# ---------------- Ideas ----------------
if admin_section == admin_sections[2]:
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

# ---------------- Support tickets ----------------
if admin_section == admin_sections[4]:
    st.subheader("🛟 User support tickets")
    st.caption(f"{len(support_tickets)} tickets · newest first")
    if not support_tickets:
        st.info("No support tickets yet.")
    else:
        open_tickets = sum(1 for item in support_tickets if item.get("status") not in ("Resolved", "Closed"))
        st.metric("Awaiting resolution", open_tickets)
        for item in support_tickets:
            title = f"{item.get('status', 'Open')} · {item.get('subject', 'Support request')} · {item.get('email') or 'Unknown user'}"
            with st.expander(title):
                st.markdown(f"**Category:** {item.get('category') or 'General'} · **Submitted:** {_d(item.get('created_at'))}")
                st.markdown(f"**User:** {item.get('email') or '-'}")
                st.write(item.get("message") or "")
                with st.form(f"support_reply_{item['id']}"):
                    current_status = item.get("status") if item.get("status") in [
                        "Open", "In progress", "Waiting for user", "Resolved", "Closed"
                    ] else "Open"
                    status = st.selectbox("Ticket status",
                        ["Open", "In progress", "Waiting for user", "Resolved", "Closed"],
                        index=["Open", "In progress", "Waiting for user", "Resolved", "Closed"].index(current_status))
                    response = st.text_area("Reply to user", value=item.get("admin_response") or "",
                                            max_chars=4000, height=120)
                    notify_user = st.checkbox("Send this update to the user's notification inbox", value=True)
                    save_reply = st.form_submit_button("Save status and reply", type="primary")
                if save_reply:
                    try:
                        at.service_client().table("support_tickets").update({
                            "status": status,
                            "admin_response": response.strip() or None,
                            "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                        }).eq("id", item["id"]).execute()
                        if notify_user:
                            at.send_notice(
                                item["user_id"],
                                f"Your support ticket '{item.get('subject')}' is now {status}."
                                + (f" ORINNCO team reply: {response.strip()}" if response.strip() else ""),
                                "info",
                            )
                        st.success("Ticket updated. The user can see your reply in Support Center and notifications.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not update ticket: {str(exc)[:250]}")


# ---------------- College enquiries ----------------
if admin_section == admin_sections[5]:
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

# ---------------- Equipment enquiries (Laboratory Tools) ----------------
if admin_section == admin_sections[6]:
    equip = at.fetch("equipment_enquiries")
    st.caption(f"{len(equip)} enquiries" if equip else "No equipment enquiries yet.")
    for e in equip:
        with st.expander(f"{e.get('status') or 'new'} · {e.get('machine_name')} · {e.get('contact_name')} · "
                         f"{_d(e.get('created_at'))[:11]}"):
            st.markdown(f"**Type:** {e.get('kind') or '-'} · **Quantity:** {e.get('quantity') or '-'}")
            st.markdown(f"**Contact:** {e.get('contact_name')} · {e.get('email')} · {e.get('phone') or '-'}")
            st.markdown(f"**Organisation:** {e.get('organisation') or '-'} · **City:** {e.get('city') or '-'}")
            if e.get("message"):
                st.markdown(f"**Message:** {e['message']}")

# ---------------- Payments & certificates ----------------
if admin_section == admin_sections[7]:
    pays = at.fetch("payments")
    paid = [p for p in pays if p.get("status") == "paid"]
    try:
        college_orders = (billing.service_client().table("college_plan_orders").select("*")
                          .order("created_at", desc=True).limit(100).execute().data or [])
    except Exception:
        college_orders = []
    college_paid = [o for o in college_orders if o.get("status") in ("paid", "activated")]
    try:
        revenue_totals = (billing.service_client().rpc("orinnco_revenue_totals", {}).execute().data or [])
        total_revenue = format_revenue_totals(revenue_totals)
        total_paid_count = revenue_transaction_count(revenue_totals)
    except Exception:
        total_revenue = format_revenue(paid + college_paid)
        total_paid_count = len(paid) + len(college_paid)
    m = st.columns(3)
    m[0].metric("Paid payments", total_paid_count)
    m[1].metric("Revenue by currency", total_revenue)
    m[2].metric("Certificates", at.count_rows("certificates") or 0)
    with st.expander("📧 Invoice & notice emails" + (f" · connected ({billing.mail_route()})" if billing.mail_ready()
                                                     else " · not set up"), expanded=not billing.mail_ready()):
        st.caption("Payment invoices to students and your college-payment alerts are sent from hello@orinnco.com once that mailbox is "
                   "connected below; until then they go from orinnco@zohomail.in. "
                   "The free Zoho plan blocks SMTP, so the app uses the Zoho Mail API.")
        if not billing.mail_ready() or st.toggle("Connect a different Zoho mailbox", key="admin_zoho_reconnect"):
            st.markdown(
                "1. Open **[api-console.zoho.in](https://api-console.zoho.in)** and sign in as hello@orinnco.com.\n"
                "2. **Get Started → Self Client → Create Now → Create → OK.**\n"
                "3. **Client Secret** tab: copy the **Client ID** and **Client Secret** into the boxes below.\n"
                "4. **Generate Code** tab: Scope `ZohoMail.messages.CREATE`, Time Duration **10 minutes**, any "
                "description → **Create**. Copy the code into the box below and press **Connect** within 10 minutes.\n"
                "5. Copy the three lines this page shows into **Streamlit → Manage app → Settings → Secrets**, "
                "replacing any old ZOHO_ lines (also remove ZOHO_MAIL_FROM and ZOHO_MAIL_ACCOUNT_ID if they are there), "
                "press **Save**, then come back and press **Send test email**.")
            with st.form("zoho_mail_connect"):
                z_id = st.text_input("Client ID")
                z_secret = st.text_input("Client Secret", type="password")
                z_code = st.text_input("Generated code", type="password")
                if st.form_submit_button("Connect", type="primary"):
                    if not (z_id.strip() and z_secret.strip() and z_code.strip()):
                        st.warning("Fill in all three boxes.")
                    else:
                        try:
                            from core import zoho_mail
                            token = zoho_mail.exchange_code(z_code, z_id, z_secret)
                            st.success("Zoho connected. Paste these three lines into Streamlit Secrets, press Save, "
                                       "then press Send test email. Keep them private.")
                            st.code(f'ZOHO_CLIENT_ID = "{z_id.strip()}"\nZOHO_CLIENT_SECRET = "{z_secret.strip()}"\n'
                                    f'ZOHO_REFRESH_TOKEN = "{token["refresh_token"]}"', language="toml")
                        except Exception as exc:
                            st.error(f"Could not connect: {str(exc)[:200]}. The code works once and only for "
                                     "10 minutes, so generate a new one and try again.")
        if st.button("✉️ Send test email", key="admin_test_email"):
            ok, message = billing.send_test_email()
            (st.success if ok else st.error)(message)
    if billing.payment_option_added():
        st.caption("Paid but not switched on? This asks Razorpay about every unpaid link and college order from the "
                   "last 30 days and switches on the paid ones. (Students' own links are also re-checked when they sign in.)")
        if st.button("🔄 Re-check all pending payments with Razorpay", key="admin_recheck_pending"):
            with st.spinner("Asking Razorpay..."):
                try:
                    r = billing.recheck_all_pending(days=30)
                    st.success(f"Checked {r['checked']} · plans switched on: {r['plans_activated']} · colleges "
                               f"activated: {r['colleges_activated']} · colleges that need you: {r['colleges_need_admin']}"
                               + (f" · errors: {r['errors']}" if r["errors"] else ""))
                except Exception as exc:
                    st.error("Could not re-check payments right now.")
                    st.caption(f"{type(exc).__name__}: {str(exc)[:180]}")
    if pays:
        st.dataframe(pd.DataFrame([{"Date": _d(p.get("created_at")), "Email": p.get("email"),
                                    "Plan": billing.PLANS.get(p.get("plan_id"), {}).get("name", p.get("plan_id")),
                                    "Amount": format_payment(p), "Status": p.get("status")} for p in pays]),
                     width="stretch", hide_index=True)
    else:
        st.caption("No payments yet.")
    st.divider()
    st.subheader("🏫 College plan orders")
    if college_orders is None:
        college_orders = []
    visible_college_orders = college_orders
    paid_college_orders = [o for o in college_orders if o.get("status") in ("paid", "activated")]
    pending_college_orders = [o for o in college_orders if o.get("status") == "pending"]
    st.caption(f"{len(paid_college_orders)} paid college orders · {len(pending_college_orders)} awaiting payment verification")
    if not visible_college_orders:
        st.info("No college plan orders yet.")
    for order in visible_college_orders:
        title = (f"{order.get('status', '').upper()} · {order.get('institution_name')} · "
                 f"{order.get('tier')} · {format_payment(order)}")
        with st.expander(title):
            st.write(f"**Billing contact:** {order.get('buyer_name')} · {order.get('buyer_email')} · {order.get('phone') or '-'}")
            st.write(f"**College admin:** {order.get('dean_name') or '-'} · {order.get('dean_email')}")
            st.write(f"**Second admin:** {order.get('second_admin_name') or '-'} · {order.get('second_admin_email') or '-'}")
            st.write(f"**Seats:** {order.get('seat_limit')} · **City:** {order.get('city') or '-'} · **Order:** {order.get('reference_id')}")
            if order.get("status") == "pending":
                if st.button("Verify Razorpay payment", key=f"verify_college_order_{order['id']}"):
                    try:
                        status = billing.confirm_college_payment_link(order["payment_link_id"])
                        if status == "activated":
                            st.success("Razorpay payment verified and the college is active.")
                            st.rerun()
                        elif status == "paid":
                            st.warning("Razorpay payment verified, but automatic activation failed. Press Activate below "
                                       "to see the reason.")
                            st.rerun()
                        else:
                            st.info(f"Razorpay payment status: {status}")
                    except Exception as exc:
                        st.error("Could not verify this order with Razorpay right now.")
                        st.caption(f"{type(exc).__name__}: {str(exc)[:180]}")
            elif order.get("status") == "paid":
                if st.button("Activate college & create admin access", key=f"activate_college_order_{order['id']}", type="primary"):
                    try:
                        college_id = billing.activate_college_order(order["id"], by="ORINNCO Admin")
                        from core.institution import payment_received
                        payment_received(order)   # the bell in the app, and the agreement and certificate by email
                        st.success(f"College activated successfully. College ID: {college_id}")
                        st.rerun()
                    except Exception as exc:
                        st.error("Payment is verified, but college activation needs attention.")
                        st.caption(f"{type(exc).__name__}: {str(exc)[:220]}")
            else:
                st.success(f"Activated · College ID: {order.get('college_id') or '-'}")

    certs = at.fetch("certificates", order="issued_at")
    if certs:
        st.dataframe(pd.DataFrame([{"ID": c["id"], "Name": c["full_name"], "Course": c["course_title"],
                                    "Score %": c["score"], "Issued": _d(c["issued_at"])} for c in certs]),
                     width="stretch", hide_index=True)


# ---------------- Institutional agreements ----------------
if admin_section == admin_sections[9]:
    from core.institution_ui import render_admin
    render_admin((st.session_state.get("sb_user") or {}).get("email", "ORINNCO"))

# ---------------- User feedback ----------------
if admin_section == admin_sections[3]:
    st.subheader("💬 User feedback")
    st.caption(f"{len(feedback_items)} submissions · newest first")
    if not feedback_items:
        st.info("No feedback submissions yet.")
    else:
        for item in feedback_items:
            with st.container(border=True):
                st.markdown(f"**{item.get('category') or 'Feedback'}**")
                st.write(item.get("message") or "")
                st.caption(f"{item.get('email') or 'No email'} · {_d(item.get('created_at'))}")


# ---------------- Live monitoring dashboard & controls ----------------
if admin_section == admin_sections[8]:
    @st.fragment(run_every="30s")
    def render_live_monitoring():
        # Refresh source data inside the fragment so every heartbeat reads current records.
        users = at.list_users()
        subs = at.subscriptions_by_user()
        support_tickets = at.fetch("support_tickets")
        now = dt.datetime.now(dt.timezone.utc)
        active7 = sum(1 for u in users if u.get("last_sign_in_at") and u["last_sign_in_at"] > now - dt.timedelta(days=7))
        pro_count = sum(1 for row in subs.values() if billing.has_paid_plan(row))
        new7 = sum(1 for u in users if u.get("created_at") and u["created_at"] > now - dt.timedelta(days=7))
        new30 = sum(1 for u in users if u.get("created_at") and u["created_at"] > now - dt.timedelta(days=30))
        st.markdown("""
        <style>
        .monitor-hero {
            background: linear-gradient(115deg, rgba(8,47,73,.96), rgba(30,27,75,.96));
            border: 1px solid rgba(56,189,248,.28); border-radius: 20px;
            padding: 22px 24px; margin: 4px 0 18px;
        }
        .monitor-kicker { color:#7dd3fc; font-size:11px; font-weight:800; letter-spacing:2px; }
        .monitor-title { color:#f8fafc; font-size:26px; font-weight:800; margin-top:5px; }
        .monitor-sub { color:#cbd5e1; font-size:13px; margin-top:5px; }
        .monitor-card {
            background: linear-gradient(145deg, rgba(15,23,42,.94), rgba(17,24,39,.92));
            border:1px solid rgba(148,163,184,.20); border-radius:16px;
            padding:17px 18px; min-height:132px; margin-bottom:10px;
        }
        .monitor-label { color:#94a3b8; font-size:12px; font-weight:700; letter-spacing:.5px; }
        .monitor-value { color:#f8fafc; font-size:25px; font-weight:800; margin:8px 0 4px; }
        .monitor-note { color:#94a3b8; font-size:11px; }
        .monitor-ok { color:#4ade80; font-size:12px; font-weight:800; }
        .monitor-warn { color:#fbbf24; font-size:12px; font-weight:800; }
        .monitor-bad { color:#f87171; font-size:12px; font-weight:800; }
        .monitor-section { color:#e2e8f0; font-size:17px; font-weight:800; margin:18px 0 9px; }
        </style>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="monitor-hero">
          <div class="monitor-kicker">ORINNCO • COMMAND CENTRE</div>
          <div class="monitor-title">Platform Monitoring</div>
          <div class="monitor-sub">● LIVE MONITORING · Auto-refresh every 30 seconds · Green = working, yellow = check, red = action needed.</div>
        </div>
        """, unsafe_allow_html=True)

        # Collect real checks; never show guessed uptime or performance figures.
        db_ok = False
        db_message = "Database connection could not be verified."
        try:
            at.service_client().table("profiles").select("id").limit(1).execute()
            db_ok, db_message = True, "Database connection is responding."
        except Exception as exc:
            db_message = str(exc)[:160]

        service_key_ok = bool(billing._secret("SUPABASE_SERVICE_ROLE_KEY"))
        razorpay_ready = billing.payment_option_added()
        required_tables = ("profiles", "app_settings", "subscriptions", "payments", "research_projects", "support_tickets")
        missing_tables = [name for name in required_tables if at.count_rows(name) is None]
        tables_ok = not missing_tables

        active_users = active7
        total_users = len(users)
        paid_users = pro_count
        support_open = sum(1 for t in support_tickets if t.get("status") not in ("Resolved", "Closed"))
        payment_rows = at.fetch("payments")
        paid_payments = [p for p in payment_rows if str(p.get("status", "")).lower() in ("paid", "captured", "success", "successful")]
        payment_count = len(paid_payments)

        def _monitor_card(label, value, note, status=""):
            status_html = f'<div class="{"monitor-ok" if status == "ok" else "monitor-warn" if status == "warn" else "monitor-bad"}">{ "● ALL GOOD" if status == "ok" else "● CHECK THIS" if status == "warn" else "● ACTION NEEDED"}</div>' if status else ""
            st.markdown(
                f'<div class="monitor-card"><div class="monitor-label">{label}</div>'
                f'<div class="monitor-value">{value}</div><div class="monitor-note">{note}</div>{status_html}</div>',
                unsafe_allow_html=True
            )

        st.markdown('<div class="monitor-section">Live platform overview</div>', unsafe_allow_html=True)
        cards = st.columns(4)
        with cards[0]: _monitor_card("REGISTERED USERS", f"{total_users:,}", "Total accounts created")
        with cards[1]: _monitor_card("ACTIVE USERS", f"{active_users:,}", "Signed in during last 7 days")
        with cards[2]: _monitor_card("PREMIUM ACCOUNTS", f"{paid_users:,}", "Paid or active premium accounts")
        with cards[3]: _monitor_card("OPEN SUPPORT REQUESTS", f"{support_open:,}", "Requests waiting for resolution")

        st.markdown('<div class="monitor-section">System status</div>', unsafe_allow_html=True)
        status_items = [
            ("Supabase database", db_ok, db_message),
            ("Core database tables", tables_ok, "All key tables are responding." if tables_ok else "Check: " + ", ".join(missing_tables)),
            ("Admin access key", service_key_ok, "Secure admin key is configured." if service_key_ok else "Add the service key in Streamlit Cloud → Settings → Secrets."),
            ("Razorpay payments", razorpay_ready, ("Payment gateway configured (" + ("Test" if billing.is_test_mode() else "Live") + " mode)." if razorpay_ready else "Payment gateway keys need checking.")),
        ]
        status_cols = st.columns(2)
        for i, (label, ok, detail) in enumerate(status_items):
            with status_cols[i % 2]:
                with st.container(border=True):
                    left, right = st.columns([3, 1], vertical_alignment="center")
                    left.markdown(f"**{label}**")
                    right.markdown("🟢 Working" if ok else "🟡 Check")
                    st.caption(detail)

        st.markdown('<div class="monitor-section">Platform activity</div>', unsafe_allow_html=True)
        activity_left, activity_right = st.columns([1.5, 1])
        with activity_left:
            st.markdown("**New user sign-ups · last 30 days**")
            days = pd.date_range(end=pd.Timestamp.now(tz=IST).normalize(), periods=30, freq="D")
            per_day = pd.Series(0, index=days.date)
            for u in users:
                if u["created_at"]:
                    day = u["created_at"].astimezone(IST).date()
                    if day in per_day.index:
                        per_day[day] += 1
            st.area_chart(per_day.rename("New users"), height=220)
        with activity_right:
            _monitor_card("SUCCESSFUL PAYMENTS", f"{payment_count:,}", "Payments marked successful in records")
            _monitor_card("SUPPORT TO RESOLVE", f"{support_open:,}", "Open user requests")

        st.caption("Last checked: " + dt.datetime.now(IST).strftime("%d %b %Y, %I:%M:%S %p") + " IST")
        if st.button("↻ Refresh monitoring", key="refresh_monitoring"):
            st.cache_data.clear()
            st.rerun()

        st.divider()
        st.markdown('<div class="monitor-section">Feature controls</div>', unsafe_allow_html=True)
        st.caption("Turn platform sections on or off. Keep them ON unless you are doing maintenance.")
        feature_rows = [
            ("feature_lab_tools", "🧪 Laboratory Tools", "Show or hide Laboratory Tools for everyone."),
            ("feature_college_portal", "🏫 College dashboards", "Show or hide the college dashboards on the Institutional page."),
            ("feature_ai_assistant", "🤖 AI Research Assistant", "Show or hide the AI Assistant for everyone."),
        ]
        for key, label, help_text in feature_rows:
            current = billing._truthy(billing.app_setting(key, "true"))
            if current is None:
                current = True
            enabled = st.toggle(label, value=current, key="system_flag_" + key, help=help_text)
            if enabled != current:
                try:
                    at.set_app_setting(key, "true" if enabled else "false")
                    st.success(f"{label} {'enabled' if enabled else 'disabled'}.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not save this setting: {str(exc)[:180]}")

        st.divider()
        st.markdown('<div class="monitor-section">Backup & safety</div>', unsafe_allow_html=True)
        st.warning("Automatic daily backup is not included in the current Supabase Free plan.")
        st.info("For now, database backup and uploaded-file backup must be handled separately. We will add a scheduled secure export workflow as the next setup step.")
        st.link_button("View backup & recovery guide", "https://supabase.com/docs/guides/platform/backups")

    render_live_monitoring()
