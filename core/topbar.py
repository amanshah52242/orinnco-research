"""ORINNCO header: menu (premium + account), brand, search for every feature, plan badge and profile."""
import html

import streamlit as st

from core.auth import sign_out
from core.catalog import PREMIUM_FEATURES, TOOL_GROUPS, lab_tools_available
from core.fx3d import apply_fx_css, sound_toggle_button
from core.profile_store import get_avatar_url

HOME = "home.py"

TOPBAR_CSS = """
<style>
/* Hide Streamlit's default toolbar (Share, star, edit, GitHub, menu) */
[data-testid="stToolbarActions"], [data-testid="stMainMenu"],
[data-testid="stAppDeployButton"], [data-testid="stStatusWidget"] { display: none !important; }
header[data-testid="stHeader"] { background: transparent !important; pointer-events: none; height: 0 !important; }
header[data-testid="stHeader"] * { pointer-events: none; }
/* No sidebar: everything is in the header, the Menu drawer and the Dashboard */
[data-testid="stSidebar"], [data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"] { display: none !important; }

/* One background for every page */
.stApp {
    background:
        radial-gradient(circle at 10% 10%, #182b55 0%, transparent 35%),
        radial-gradient(circle at 90% 20%, #302052 0%, transparent 35%),
        linear-gradient(135deg, #080d20, #101a35, #17102e) !important;
    background-attachment: fixed !important;
}

/* ---------- Header bar ---------- */
.st-key-orinnco_topbar {
    position: fixed; top: 0; left: 0; right: 0; z-index: 999989;
    height: 64px; padding: 0 20px; gap: 10px !important;
    background: rgba(9, 13, 28, 0.92);
    backdrop-filter: saturate(160%) blur(14px); -webkit-backdrop-filter: saturate(160%) blur(14px);
    border-bottom: 1px solid rgba(125, 211, 252, 0.16);
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.35);
    flex-wrap: nowrap !important; align-items: center !important;
}
.st-key-orinnco_topbar::after {
    content: ""; position: absolute; left: 0; right: 0; bottom: -1px; height: 1px;
    background: linear-gradient(90deg, transparent, #38bdf8 30%, #a78bfa 70%, transparent);
    opacity: 0.55; pointer-events: none;
}
.st-key-orinnco_topbar > div { width: auto !important; flex: 0 0 auto; }
.st-key-orinnco_topbar button {
    min-height: 38px !important; border-radius: 10px !important; white-space: nowrap !important;
}
.st-key-topbar_menu button, .st-key-topbar_login button, .st-key-topbar_sound button {
    color: #e2e8ff !important; background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(255,255,255,0.18) !important;
}
.st-key-topbar_menu button:hover { border-color: #7dd3fc !important; }

/* Brand */
.st-key-topbar_brand button {
    display: inline-flex !important; align-items: center !important; gap: 9px !important;
    background: transparent !important; border: none !important; box-shadow: none !important;
    padding: 0 6px !important;
}
.st-key-topbar_brand button::before {
    content: "🌐"; display: inline-block; flex: 0 0 auto;
    font-size: 22px; line-height: 1; transform-origin: center;
    animation: orinnco-globe-spin 5s linear infinite;
}
.st-key-topbar_brand button p {
    margin: 0 !important; font-weight: 900 !important; letter-spacing: 4px !important; font-size: 20px !important;
    background: linear-gradient(90deg, #e0f2fe, #7dd3fc 50%, #c4b5fd);
    -webkit-background-clip: text; background-clip: text; color: transparent !important;
}
@keyframes orinnco-globe-spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.orinnco-sub { margin: 0; font-size: 10px; letter-spacing: 3px; color: #7c8db5; line-height: 1; }

/* Search: takes the free space in the middle */
.st-key-orinnco_topbar > div:has(.st-key-topbar_search_box) { flex: 1 1 auto !important; min-width: 0; }
.st-key-topbar_search_box { max-width: 560px; margin: 0 auto; width: 100% !important; }
.st-key-topbar_search_box [data-baseweb="select"] > div {
    background: rgba(255,255,255,0.06) !important; border-radius: 12px !important;
    border: 1px solid rgba(125,211,252,0.28) !important; min-height: 40px;
}
.st-key-topbar_search_box [data-baseweb="select"] > div:focus-within {
    border-color: #7dd3fc !important; box-shadow: 0 0 0 3px rgba(56,189,248,0.18);
}
.st-key-topbar_search_box [data-baseweb="select"] * { color: #e2e8ff !important; }
.st-key-topbar_search_box label { display: none !important; }

/* Plan badge / upgrade */
.st-key-topbar_upgrade button {
    color: #111827 !important; font-weight: 800 !important; border: none !important;
    background: linear-gradient(135deg, #fde68a, #f59e0b) !important;
    box-shadow: 0 4px 16px rgba(245,158,11,0.35);
}
.st-key-topbar_plan button {
    color: #fde68a !important; background: rgba(245,158,11,0.10) !important;
    border: 1px solid rgba(245,158,11,0.45) !important; font-weight: 700 !important;
}
.st-key-topbar_signup button { font-weight: 800 !important; }

/* Round profile button */
.st-key-topbar_profile button {
    width: 40px !important; height: 40px !important; min-height: 40px !important;
    padding: 0 !important; border-radius: 50% !important;
    border: 2px solid #7dd3fc !important; color: #ffffff !important; font-weight: 800 !important;
    background: linear-gradient(135deg, #1769aa, #7045b5) !important;
}
.st-key-topbar_profile button [data-testid="stIconMaterial"],
.st-key-topbar_profile button svg { display: none !important; }

/* Institutional partnership */
.st-key-topbar_institutional button {
    color: #fff !important; font-weight: 700 !important; border: 1px solid rgba(125,211,252,0.45) !important;
    background: linear-gradient(100deg, #0e7490, #6d28d9) !important;
}

/* Popovers in the header */
[data-testid="stPopoverBody"] { background: #0f1424 !important; border: 1px solid #2b3550 !important; border-radius: 14px !important; }
[data-testid="stPopoverBody"] [data-testid="stCaptionContainer"] { color: #7dd3fc !important; }
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] strong { color: #e2e8ff; }
[data-testid="stPopoverBody"] [class*="st-key-pm_"] button { justify-content: flex-start !important; }

/* Slot under the header (Laboratory Tools and notices) */
.st-key-orinnco_subbar:empty { display: none; }

/* ---------- Menu drawer ---------- */
[role="dialog"]:has(.st-key-orinnco_menu_panel) {
    position: fixed !important; left: 0 !important; top: 0 !important;
    margin: 0 !important; height: 100vh !important; max-height: 100vh !important;
    width: 360px !important; max-width: 92vw !important;
    border-radius: 0 18px 18px 0 !important;
    background: linear-gradient(180deg, #0f1424, #120f26) !important; overflow-y: auto !important;
}
[role="dialog"]:has(.st-key-orinnco_menu_panel) h2 { color: #7dd3fc !important; letter-spacing: 2px; }
.st-key-orinnco_menu_panel [data-testid="stCaptionContainer"] { color: #7dd3fc !important; letter-spacing: 2px; font-weight: 700; }
.st-key-orinnco_menu_panel button, .st-key-orinnco_menu_panel [data-testid="stLinkButton"] a {
    justify-content: flex-start !important; padding: 8px 14px !important; border-radius: 12px !important;
    background: rgba(255,255,255,0.04) !important; border: 1px solid #2b3550 !important; color: #e2e8ff !important;
}
.st-key-orinnco_menu_panel button > div, .st-key-orinnco_menu_panel button p,
.st-key-orinnco_menu_panel [data-testid="stLinkButton"] a > div, .st-key-orinnco_menu_panel [data-testid="stLinkButton"] a p { justify-content: flex-start !important; text-align: left !important; width: 100%; }
.st-key-orinnco_menu_panel button:hover, .st-key-orinnco_menu_panel [data-testid="stLinkButton"] a:hover { border-color: #7dd3fc !important; background: rgba(56,189,248,0.08) !important; }
.st-key-menu_home button, .st-key-menu_upgrade button {
    background: linear-gradient(90deg, #1769aa, #7045b5) !important; border: none !important; color: #fff !important; }
.st-key-menu_upgrade button { background: linear-gradient(135deg, #fde68a, #f59e0b) !important; }
.st-key-menu_upgrade button * { color: #111827 !important; font-weight: 800 !important; }
.st-key-orinnco_menu_panel p, .st-key-orinnco_menu_panel small { color: #e2e8ff; }
.orinnco-plan-card { border-radius: 14px; padding: 14px 16px; margin: 4px 0 10px 0;
    background: linear-gradient(135deg, rgba(245,158,11,0.16), rgba(167,139,250,0.14));
    border: 1px solid rgba(245,158,11,0.35); }
.orinnco-plan-card b { color: #fde68a; font-size: 1.05rem; }
.orinnco-plan-card small { color: #cbd5f5; display: block; margin-top: 4px; }

/* Helpers with no height (styles, fixed bars, hidden scripts) must not add empty gaps */
.block-container .stElementContainer:has(style):not(:has(p, h1, h2, h3, h4, img, button, input, canvas, iframe, span, svg)),
.block-container .stElementContainer:has(iframe[height="0"]) { display: none !important; }
[data-testid="stLayoutWrapper"]:has(> .st-key-orinnco_topbar),
[data-testid="stLayoutWrapper"]:has(> .st-key-orinnco_ai_fab),
[data-testid="stLayoutWrapper"]:has(> .st-key-orinnco_sound),
[data-testid="stLayoutWrapper"]:has(> .st-key-orinnco_dock) { margin-bottom: -1rem; }
.st-key-topbar_upgrade button * { color: #111827 !important; }

/* Keep page content below the bar */
.block-container { padding-top: 88px !important; }

/* ---------- Phones: two rows (menu, brand, profile on top; search below) ---------- */
@media (max-width: 760px) {
    .st-key-orinnco_topbar {
        height: auto !important; min-height: 108px; padding: 8px 10px !important;
        flex-wrap: wrap !important; row-gap: 8px !important; column-gap: 6px !important;
    }
    .st-key-orinnco_topbar > div:has(.st-key-topbar_search_box) {
        order: 99; flex: 1 1 100% !important; width: 100% !important;
    }
    .st-key-orinnco_topbar > .st-key-topbar_brand { margin-right: auto; }
    [data-testid="stHorizontalBlock"]:has(> div [data-testid="stMetric"]) { flex-wrap: wrap !important; gap: 8px !important; }
    [data-testid="stHorizontalBlock"]:has(> div [data-testid="stMetric"]) > div {
        flex: 1 1 calc(50% - 8px) !important; min-width: calc(50% - 8px) !important; }
    div[data-testid="stMetric"] { padding: 10px 12px !important; }
    .st-key-topbar_brand button p { font-size: 17px !important; letter-spacing: 3px !important; }\n    .st-key-topbar_brand button::before { font-size: 19px; }
    .orinnco-sub, .st-key-topbar_sound, .st-key-topbar_plan { display: none !important; }
    .st-key-orinnco_topbar button { min-height: 34px !important; padding: 2px 10px !important; font-size: 13px !important; }
    .st-key-topbar_signup button p { font-size: 0 !important; }
    .st-key-topbar_signup button p::before { content: "Sign up"; font-size: 13px; }
    .st-key-topbar_institutional button p { font-size: 0 !important; }
    .st-key-topbar_institutional button p::before { content: "🏛️"; font-size: 17px; }
    .st-key-topbar_profile button { width: 36px !important; height: 36px !important; min-height: 36px !important; padding: 0 !important; }
    .block-container { padding-top: 128px !important; padding-left: 12px !important; padding-right: 12px !important; }
}
@media (max-width: 400px) {
    .st-key-topbar_brand button p { font-size: 15px !important; letter-spacing: 1.5px !important; }
    .st-key-topbar_upgrade button p { font-size: 0 !important; }
    .st-key-topbar_upgrade button p::before { content: "⭐ Pro"; font-size: 13px; }
}
</style>
"""


# ------------------------------------------------------------------
# Opening things
# ------------------------------------------------------------------
def _current_target():
    """Return the current ORINNCO destination for the in-app back stack."""
    page = st.session_state.get("_orinnco_current_page", "home.py")
    if page == "home.py":
        return ("section", st.session_state.get("home_section", "Dashboard"))
    if page == "profile_page.py":
        return ("profile", st.session_state.get("profile_section", "Overview"))
    if page == "machine_page.py":
        return ("machine", st.session_state.get("_lab_machine"))
    return ("page", page)


def _go_to_target(target, remember=True):
    kind, value = target
    current = _current_target()
    if remember and target != current:
        stack = st.session_state.setdefault("_orinnco_nav_stack", [])
        stack.append(current)
        st.session_state["_orinnco_nav_stack"] = stack[-40:]

    if kind == "action":
        st.session_state["pending_action"] = value
        st.rerun()
    if kind == "section":
        st.session_state["home_section"] = value
        st.session_state["_orinnco_current_page"] = HOME
        # Put the selected Dashboard section in the URL so browser Back/Forward
        # restores the exact section instead of always returning to Dashboard.
        st.switch_page(HOME, query_params={"orinnco": f"home|{value}"})
    if kind == "profile":
        st.session_state["profile_section"] = value
        st.session_state["_orinnco_current_page"] = "profile_page.py"
        st.switch_page("profile_page.py", query_params={"orinnco": f"profile|{value}"})
    if kind == "machine":  # one lab machine on its own page
        st.session_state["_lab_machine"] = value
        st.session_state["_orinnco_current_page"] = "machine_page.py"
        st.switch_page("machine_page.py", query_params={"machine": value})
    if kind == "address":  # a page with one of its sections already open: (page, {"section": "activity"})
        st.session_state["_orinnco_current_page"] = value[0]
        st.switch_page(value[0], query_params=value[1])
    if value == HOME:
        st.session_state["home_section"] = "Dashboard"
        st.session_state["_orinnco_current_page"] = HOME
        # The section in the address tells app.py that the person wants this page, also after a refresh (core/landing.py).
        st.switch_page(HOME, query_params={"orinnco": "home|Dashboard"})
    st.session_state["_orinnco_current_page"] = value
    st.switch_page(value, query_params={})


def open_target(target):
    """Navigate and remember the previous destination for the Back button."""
    _go_to_target(target, remember=True)


def go_back():
    """Return to the immediately previous ORINNCO page or section."""
    stack = st.session_state.get("_orinnco_nav_stack", [])
    if not stack:
        return False
    target = stack.pop()
    st.session_state["_orinnco_nav_stack"] = stack
    _go_to_target(target, remember=False)
    return True


def run_pending_action():
    """Open a popup that was asked for from the menu or search (only one popup can be open at a time)."""
    action = st.session_state.pop("pending_action", None)
    if action == "tutorials":
        from core.tutorials import tutorials_dialog
        tutorials_dialog(HOME)
    elif action == "bodylens":
        from core.body_lens import body_lens_dialog
        body_lens_dialog()
    elif action == "practice":
        from core.practice_link import practice_dialog
        practice_dialog()
    elif action == "ai":
        from core.ai_popup import ai_dialog
        ai_dialog()
    elif action == "login":
        login_dialog()
    elif action == "lab_tools" and st.session_state.get("sb_user"):
        open_target(("page", "lab_tools.py"))


# ------------------------------------------------------------------
# Search
# ------------------------------------------------------------------
def search_items(user, is_admin, college_role=None):
    """Every feature a person can search for, filtered by their account role."""
    from core.billing import PLANS
    from core import billing
    items = [("🏠 Dashboard · all tools", ("page", HOME))]
    for group, _, tools in TOOL_GROUPS:
        for _, icon, name, desc, target, premium in tools:
            if premium == "research" and not billing.has_research_access():
                continue
            if premium == "researcher" and not billing.is_researcher():
                continue
            star = " ⭐" if premium is True or premium == "researcher" else ""
            items.append((f"{icon} {name}{star} · {group} · {desc}", target))
    if lab_tools_available():
        items.append(("🔬 Virtual Laboratory · virtual lab machines, instruments and tests", ("page", "lab_tools.py")))
        try:
            from core.lab_tools import search_entries
            for mid, label in search_entries():
                items.append((f"🧪 {label} · Virtual Laboratory", ("machine", mid)))
        except Exception:
            pass
    for icon, name, desc, target in PREMIUM_FEATURES:
        if target == ("action", "ai") and not billing.is_researcher():
            continue
        # Institutional access has one dedicated header shortcut; do not duplicate it in search.
        if any(term in name.casefold() for term in ("college", "institution")):
            continue
        items.append((f"{icon} {name} ⭐ · Premium · {desc}", target))
    items += [
        (f"💎 Plans & pricing · Student ₹{PLANS['student_year']['price']}/year · Researcher ₹{PLANS['researcher_year']['price']}/year",
         ("page", "pricing.py")),
        ("✅ Verify a certificate · Plans", ("page", "pricing.py")),
        ("⚖️ Privacy, terms & refund policy · Legal", ("page", "legal.py")),
    ]
    if user:
        items += [
            ("👤 My profile · name, photo", ("profile", "Overview")),
            ("💳 My subscription · plan, renew, payment history", ("profile", "Subscription")),
            ("🔒 Password & security · Account", ("profile", "Security")),
            ("📦 Download my data / delete account · Account", ("profile", "Privacy & data")),
            ("🕘 My activity · Account", ("profile", "Activity")),
        ]
        if is_admin:
            items.append(("🛠️ Admin panel · users, Premium, ideas, payments", ("page", "admin.py")))
            items.append(("🧪 University Demonstration · microscopy, imaging & spectrophotometry",
                          ("page", "app_pages/University_Demonstration.py")))
    return items


def _search_changed():
    st.session_state["search_choice"] = st.session_state.get("topbar_search_box")
    st.session_state["topbar_search_box"] = None


def _handle_search_choice(items, user):
    choice = st.session_state.pop("search_choice", None)
    if not choice:
        return
    target = dict(items).get(choice)
    if not target:
        return
    if not user:
        st.session_state["login_reason"] = "Sign in or create a free account to open " + choice.split(" · ")[0] + "."
        st.session_state["pending_action"] = "login"
        return
    if target[0] == "machine":
        from core.labtools_ui import open_machine
        open_machine(target[1])
    open_target(target)


# ------------------------------------------------------------------
# Popups
# ------------------------------------------------------------------
@st.dialog("Welcome to ORINNCO")
def login_dialog():
    from core.auth_ui import render_auth_forms
    reason = st.session_state.pop("login_reason", None)
    if reason:
        st.info(reason)
    render_auth_forms("dialog")


@st.dialog("Share feedback")
def feedback_dialog():
    """Collect feedback and prepare an email to the ORINNCO team."""
    from urllib.parse import quote

    user = st.session_state.get("sb_user") or {}
    st.write("Help us improve ORINNCO. Your feedback is valuable.")
    category = st.selectbox(
        "Feedback type",
        ["General feedback", "Bug report", "Feature request", "Content suggestion"],
        key="feedback_category",
    )
    message = st.text_area(
        "Your feedback",
        placeholder="Tell us what worked well or what we should improve...",
        height=150,
        key="feedback_message",
    )
    email = user.get("email", "")
    if not message.strip():
        st.caption("Please write your feedback before sending.")
    else:
        subject = quote(f"ORINNCO feedback — {category}")
        body = quote(f"Feedback type: {category}\\nAccount: {email or 'Not signed in'}\\n\\n{message.strip()}")
        st.link_button(
            "✉️ Send feedback",
            f"mailto:hello@orinnco.com?subject={subject}&body={body}",
            width="stretch",
            type="primary",
        )
    st.caption("Your email app will open with the feedback ready to send.")


@st.dialog("ORINNCO")
def menu_panel(is_admin, college_role=None):
    """Left drawer: Premium features and the account. All tools are on the Dashboard."""
    from core import billing
    with st.container(key="orinnco_menu_panel"):
        if st.button("🧰 All tools (Dashboard)", key="menu_home", width="stretch", type="primary"):
            open_target(("page", HOME))

        from core.practice_link import is_member
        st.caption("📲 PHONE APP & CERTIFICATES")
        if st.button("📲 ORINNCO phone app" + ("" if is_member() else " 🔒"), key="menu_app", width="stretch",
                     help="For premium members: daily challenge, flashcards, 3D practicals, calculators"):
            open_target(("action", "practice"))
        if st.button("💬 My certificates & share", key="menu_certs", width="stretch", help="Download, or share on WhatsApp and LinkedIn"):
            open_target(("address", ("pricing.py", {"tab": "mine"})))
        if college_role in ("owner", "admin"):
            st.caption("🏫 COLLEGE")
            if st.button("📄 Monthly report & attendance", key="menu_report", width="stretch",
                         help="Choose a college first" if college_role == "owner" else "PDF report and attendance for Excel"):
                open_target(("address", ("institutional.py", {"section": "activity"})))

        st.caption("⭐ PLAN & PREMIUM FEATURES")
        name, label = billing.plan_name(), billing.plan_label()
        left = billing.days_left()
        extra = f"{left} days left" if left is not None and left < 3650 else ""
        st.markdown(f'<div class="orinnco-plan-card"><b>Your plan: {html.escape(name)}</b>'
                    f"<small>{html.escape(label if label.strip().casefold() != name.strip().casefold() else '')}{' · ' + extra if extra else ''}</small></div>",
                    unsafe_allow_html=True)
        pro = billing.is_pro()
        for i, (icon, fname, desc, target) in enumerate(PREMIUM_FEATURES):
            # AI Assistance and college access are available from their dedicated
            # locations; avoid duplicating them in the left-side menu.
            if any(term in fname.casefold() for term in ("ai", "college", "collage")):
                continue
            lock = "" if pro else "🔒 "
            if st.button(f"{icon} {lock}{fname}", key=f"menu_prem_{i}", width="stretch", help=desc):
                open_target(target)
        st.caption("❓ HELP & SUPPORT")
        if st.button("🛟 Support Center", key="menu_support", width="stretch"):
            open_target(("page", "app_pages/Support_Center.py"))
        if is_admin:  # the demonstration page is the owner's; everybody else gets the page with all machines
            if st.button("🧪 University Demonstration", key="menu_university_demo", width="stretch"):
                open_target(("page", "app_pages/University_Demonstration.py"))
        elif lab_tools_available() and st.button("🧪 Virtual Lab Tools", key="menu_lab_tools", width="stretch"):
            open_target(("page", "lab_tools.py"))
        if st.button("🎬 How to use ORINNCO", key="menu_howto", width="stretch"):
            open_target(("action", "tutorials"))
        if st.button("⚖️ Legal & policies", key="menu_legal", width="stretch"):
            open_target(("page", "legal.py"))
        if st.button("💬 Share feedback", key="menu_feedback", width="stretch"):
            open_target(("page", "feedback.py"))
        st.caption("ORINNCO · SCIENCE • TECHNOLOGY • DISCOVERY")


def _profile_menu(user, is_admin):
    from core import billing
    email = user.get("email", "")
    name = user.get("full_name") or email.split("@")[0]
    avatar_url = get_avatar_url()
    if avatar_url and '"' not in avatar_url and ")" not in avatar_url:
        st.markdown(
            "<style>.st-key-topbar_profile button {"
            f'background-image: url("{avatar_url}") !important;'
            "background-size: cover !important; background-position: center !important;"
            "color: transparent !important;}</style>",
            unsafe_allow_html=True,
        )
    with st.popover((email[:1] or "?").upper(), key="topbar_profile", help="Your account"):
        st.markdown(f"**{html.escape(name)}**")
        st.caption(email)
        st.caption(f"⭐ {billing.plan_label()}")
        for label, section in [("👤 My profile", "Overview"), ("💳 My subscription", "Subscription"),
                               ("🔒 Password & security", "Security")]:
            if st.button(label, key=f"pm_{section}", width="stretch"):
                open_target(("profile", section))
        if not billing.has_paid_plan() and st.button("⭐ Upgrade plan", key="pm_upgrade", width="stretch"):
            open_target(("page", "pricing.py"))
        if is_admin and st.button("🛠️ Admin panel", key="pm_admin", width="stretch"):
            open_target(("page", "admin.py"))
        if st.button("👥 Use another account in this tab", key="pm_another", width="stretch",
                     help="Your present account stays signed in in the other tabs"):
            from core.remember import another_account
            another_account()
            st.switch_page(HOME)
        if st.button("🚪 Log out", key="pm_logout", width="stretch"):
            sign_out()
            st.switch_page(HOME)


# ------------------------------------------------------------------
# Header
# ------------------------------------------------------------------
def render_topbar():
    from core import billing
    from core.admin_tools import looks_like_admin

    st.markdown(TOPBAR_CSS, unsafe_allow_html=True)
    apply_fx_css()
    user = st.session_state.get("sb_user")
    is_admin = bool(user) and looks_like_admin()
    college_role = None
    if user:
        try:
            from core.college_ui import role as college_access_role
            college_role = college_access_role()
        except Exception:
            college_role = None
    items = search_items(user, is_admin, college_role=college_role)
    unread_notifications = 0
    if user:
        try:
            from core import college as C
            unread_notifications += C.unread_notifications_count(user.get("id"))
        except Exception:
            pass
        try:
            unread_notifications += len(billing.my_notices())
        except Exception:
            pass
    badge_text = str(unread_notifications) if unread_notifications < 100 else "99+"
    badge_display = "none" if unread_notifications <= 0 else "flex"
    st.markdown(
        f"""<style>.st-key-topbar_notifications button {{position:relative !important;}}
        .st-key-topbar_notifications button::after {{content:"{badge_text}";
        position:absolute;top:-7px;right:-7px;min-width:18px;height:18px;padding:0 4px;
        display:{badge_display};align-items:center;justify-content:center;border-radius:999px;
        background:#ef4444;color:#fff;font-size:10px;font-weight:900;line-height:18px;
        border:2px solid #090d1c;box-shadow:0 0 10px rgba(239,68,68,.45);}}</style>"""
        , unsafe_allow_html=True,
    )

    with st.container(key="orinnco_topbar", horizontal=True, vertical_alignment="center", gap="small"):
        if st.session_state.get("_orinnco_nav_stack") and st.button("←", key="topbar_back", help="Go to the previous page"):
            go_back()
        if user and st.button("☰", key="topbar_menu", help="Menu: Premium features and your account"):
            menu_panel(is_admin, college_role)
        if st.button("ORINNCO", key="topbar_brand", help="Go to the Dashboard"):
            open_target(("page", HOME))

        with st.container(key="topbar_search_wrap"):
            st.selectbox(
                "Search", [label for label, _ in items], index=None, key="topbar_search_box",
                placeholder="🔍  Search tools and features...", label_visibility="collapsed",
                on_change=_search_changed,
            )

        if user:
            if st.button("🔔", key="topbar_notifications", help=f"Notifications · {unread_notifications} unread"):
                open_target(("page", "app_pages/Notifications.py"))

        if user and college_role in ("owner", "admin", "student"):
            # Students get only their own workspace; no public directory is exposed.
            from core.college_ui import header_label
            label, tip = header_label()
            if college_role in ("admin", "student"):   # the same colours as the dashboard it opens
                look = "#b45309, #f59e0b" if college_role == "admin" else "#047857, #10b981"
                st.html(f"<style>.st-key-topbar_institutional button {{ background: linear-gradient(100deg, {look}) !important; }}"
                        + ("@media (max-width: 760px) { .st-key-topbar_institutional button p::before { content: '🎓' !important; } }"
                           if college_role == "student" else "") + "</style>")
            if label and st.button(label, key="topbar_institutional", help=tip):
                open_target(("page", "institutional.py"))

        if user:
            sound_toggle_button()
            if billing.has_paid_plan():
                if st.button(f"⭐ {billing.plan_name().split(' / ')[0]}", key="topbar_plan", help=billing.plan_label()):
                    open_target(("profile", "Subscription"))
            elif st.button("⭐ Upgrade", key="topbar_upgrade",
                           help="Free during launch" if billing.free_for_me() else "See plans"):
                open_target(("page", "pricing.py"))
            _profile_menu(user, is_admin)
        else:
            if st.button("🏛️ For colleges", key="topbar_institutional", help="Prices, partnership application and free pilot"):
                open_target(("page", "institutional.py"))
            if st.button("Log in", key="topbar_login"):
                login_dialog()
            if st.button("Sign up free", key="topbar_signup", type="primary"):
                login_dialog()

    _handle_search_choice(items, user)
    run_pending_action()
