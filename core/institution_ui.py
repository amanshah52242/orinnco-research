"""Screens of the Institutional Partnership: the public page, the agreement view and the owner's list."""
import datetime as dt
import html
import logging
import time

import streamlit as st

from core import billing, country_pricing
from core import college_brand as B
from core import institution as I
from core import keep_place

CSS = """
<style>
.inst-hero { padding: 26px 30px; border-radius: 20px; border: 1px solid rgba(125,211,252,.28); margin-bottom: 8px;
    background: linear-gradient(120deg, rgba(23,105,170,.38), rgba(112,69,181,.34)); }
.inst-hero h1 { margin: 0 0 8px; padding: 0; font-size: clamp(1.6rem, 4vw, 2.5rem); line-height: 1.2; color: #f8fbff; }
.inst-hero p { margin: 0; color: #cbd5f5; font-size: 1.05rem; }
.inst-hero strong { color: #fde68a; }

/* Compact, unmistakable popup-menu trigger for the owner workspace */
div[data-testid="stPopover"] > button {
    width: auto !important;
    min-width: 150px !important;
    min-height: 44px !important;
    padding: 0.55rem 1rem !important;
    border: 1px solid rgba(96, 165, 250, .62) !important;
    border-radius: 14px !important;
    color: #eff6ff !important;
    background: linear-gradient(135deg, rgba(30, 64, 175, .92), rgba(109, 40, 217, .90)) !important;
    box-shadow: 0 6px 20px rgba(37, 99, 235, .22) !important;
    font-weight: 700 !important;
    transition: transform .18s ease, box-shadow .18s ease !important;
}
div[data-testid="stPopover"] > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 9px 24px rgba(59, 130, 246, .32) !important;
    border-color: rgba(147, 197, 253, .95) !important;
}
div[data-testid="stPopover"] > button:focus {
    outline: 2px solid rgba(147, 197, 253, .7) !important;
    outline-offset: 2px !important;
}
</style>
"""
MODELS = {"annual": "Yearly payments", "advance": "Full advance payment"}


def _date(value):
    d = billing._parse_time(value)
    return f"{d.astimezone(billing.IST):%d %b %Y}" if d else "-"


def _status(c):
    if c.get("kind") == "pilot" and c["status"] in ("submitted", "active"):
        return "🧪 Pilot requested" if c["status"] == "submitted" else "🧪 Free pilot"
    return I.STATUS[c["status"]]


def _problem(exc, what):
    """Show a clear message; details of unexpected errors go to the server log only."""
    if isinstance(exc, (I.ContractError, B.BrandError)):
        st.warning(str(exc))
    else:
        logging.exception("Institutional: %s", what)
        st.error(f"This could not be done right now. Please try again, or write to {billing.support_email()}.")


# ------------------------------------------------------------------ the public page
def _after_payment():
    """The institution lands here from Razorpay; the dashboard opens on this same page."""
    params = st.query_params.to_dict()
    if not params.get("razorpay_payment_link_id"):
        return
    st.query_params.clear()
    try:
        result, contract = I.paid_return(params)
    except Exception:
        logging.exception("Razorpay return could not be checked")
        st.warning("We could not confirm the payment right now. Please open your agreement again in a minute. "
                   "If money was taken, it is not lost.")
        return
    if contract:
        st.query_params.from_dict({"agreement": contract["contract_no"], "key": contract["access_token"]})
    if result == "activated":
        from core import college as C
        C.clear_caches()
        st.session_state["inst_paid"] = True
    elif result == "paid":
        st.success(f"Payment received. ORINNCO is finishing the set-up and will write to you. Questions: {billing.support_email()}")
    else:
        st.warning(f"This payment is not complete yet. If money was taken, write to {billing.support_email()}.")


def _payment_alert(college, member):
    """On the college dashboard: the yearly payment is open, or the access is paused because it is late."""
    try:
        alert = I.payment_alert(college)
        tried = f"inst_checked_{college['id']}"
        if alert and alert[2] and st.session_state.get(tried, 0) < time.time() - 60:   # paid, but the browser was closed?
            st.session_state[tried] = time.time()
            if I.check_open_payments(alert[0]["id"]):
                from core import college as C
                C.clear_caches()
                st.rerun()
    except Exception:
        logging.exception("Payment alert could not be read")
        return
    if not alert:
        return
    c, pay, paused = alert
    day, amount = _date(c["paid_until"]), I.money(pay["amount"], c["currency"])
    with st.container(border=True):
        (st.error if paused else st.warning)(
            (f"⏸️ **Access is paused.** Payment {pay['number']} of {pay['of']} ({amount}) was due on {day}. Access starts again as soon "
             "as it is paid. Your students, homework and results are safe.") if paused else
            f"🔔 **Yearly payment {pay['number']} of {pay['of']}: {amount}, due by {day}.** After this date, access pauses until it is paid.")
        email = ((st.session_state.get("sb_user") or {}).get("email") or "").lower()
        if member.get("role") == "dean" or email in (c["contact_email"], c["admin_email"]):
            if st.button("💳 Open the payment", type="primary", key="inst_alert_pay"):
                st.query_params.from_dict({"agreement": c["contract_no"], "key": c["access_token"]})
                st.rerun()
        else:
            st.caption("Please ask your Dean, or the person who accepted the agreement, to pay.")


def render_page():
    from core import college_ui as CU
    st.markdown(CSS, unsafe_allow_html=True)
    _after_payment()
    number, key = st.query_params.get("agreement"), st.query_params.get("key")
    who = CU.role()
    # Everybody without a college sees the public page with prices and the application form. Dashboards stay closed:
    # they open only for a role that CU.role() has read from the database.
    if number:
        try:
            contract = I.by_link(number, key)
        except Exception:
            logging.exception("Agreement link could not be read")
            contract = None
        if contract:
            if st.session_state.pop("inst_paid", None):
                st.balloons()
                st.success("🎉 Payment received. Your college dashboard is ready.")
            if st.button("🏫 Open the college dashboard" if who == "admin" else "← Institutional Partnership", key="inst_back",
                         type="primary" if who == "admin" else "secondary"):
                st.query_params.clear()
                st.rerun()
            _agreement(contract, who)
            return
        st.error("This agreement link is not valid. Please use the full link from the ORINNCO email.")
    code = st.query_params.get("join")
    if code and who is None:
        CU.render_join(code)
        return
    if who:
        if who == "owner":
            owner_views = ["🏫 All colleges", "💳 Subscription & Billing Matrix", "📋 Records",
                           "📈 Activity across ORINNCO", "⚙️ Owner controls", "📄 Agreements", "🌐 Public page"]
            menu_key = "inst_owner_main_menu"
            keep_place.bind("view", menu_key, owner_views, owner_views[0])
            with st.sidebar:
                st.markdown("## 🌐 ORINNCO")
                st.caption("INSTITUTIONAL CONTROL")
                with st.popover("☰  ORINNCO Institutional Control Center", use_container_width=True):
                    st.caption("OWNER WORKSPACE")
                    st.radio("Open section", owner_views, key=menu_key, label_visibility="collapsed",
                             on_change=lambda: st.session_state.pop("cp_owner_open_college", None))
                st.divider()
                st.caption("Research Beyond Boundaries")
            view = st.session_state[menu_key]
            keep_place.save("view", menu_key, owner_views[0])
            if view == "📄 Agreements":
                render_admin((st.session_state.get("sb_user") or {}).get("email", "ORINNCO"))
                return
            if view == "🌐 Public page":
                pass
            else:
                CU.render_dashboard(who, owner_section=view)
                return
        else:
            views = ["📊 Dashboard", "📄 Agreement & payments"] if who == "admin" else []
            view = ""
            if views:
                keep_place.bind("view", "inst_view", views, views[0])
                view = st.segmented_control("View", views, key="inst_view", label_visibility="collapsed") or views[0]
                keep_place.save("view", "inst_view", views[0])
            if view == "📄 Agreement & payments":
                if not _my_agreements((st.session_state.get("sb_user") or {}).get("email")):
                    st.info(f"No agreement is saved for your email. To renew, press the button below or write to {billing.support_email()}.")
                context = country_pricing.pricing_context()
                _calculator_and_form(context, billing.college_seat_price(context), st.session_state.get("sb_user") or {})
                return
            if who == "admin":
                from core import college as C
                mem = C.my_membership()
                _payment_alert(mem["college"], mem["member"])
            if who in ("admin", "student"):
                CU.render_dashboard(who)
                return

    context = country_pricing.pricing_context()
    rate = billing.college_seat_price(context)
    st.markdown('<div class="inst-hero"><h1>Empowering Institutions. Advancing Research.</h1>'
                '<p>Virtual labs, bioinformatics and research tools for your whole institution. '
                f'From <strong>{html.escape(I.money(rate, context["currency"]))}</strong> per student per year, '
                'for the time you choose.</p></div>', unsafe_allow_html=True)
    user = st.session_state.get("sb_user") or {}
    if user.get("email") and who is None:
        _my_agreements(user["email"])
    _calculator_and_form(context, rate, user)

    st.markdown("#### What your institution receives")
    left, right = st.columns(2)
    left.markdown("- Student accounts for every licensed seat\n- Virtual laboratory with tests and practicals\n"
                  "- Research and bioinformatics tools\n- Certificates for students, with WhatsApp and LinkedIn sharing\n"
                  "- ORINNCO phone app: daily challenge, flashcards and 3D practicals, also without internet")
    right.markdown("- College dashboard with a Dean and an HOD or lab instructor\n- Homework, classwork, grades and feedback\n"
                   "- Monthly report (PDF) and practical attendance (Excel)\n- Separate dashboards for every campus\n- Partner certificate, receipts and renewal reminders")
    with st.expander("👀 See a sample college dashboard"):
        CU.render_preview()
    if who is None:
        with st.expander("🎓 Student? Join your college"):
            CU.render_join()
    st.markdown("#### How it works")
    st.markdown("1. Apply with your student count.\n2. ORINNCO checks it and approves the quotation.\n"
                "3. Your authorised person reads and accepts the agreement.\n4. After payment, your college dashboard "
                "opens on this same page, and you can add students.")
    st.link_button("📘 Read the brochure", billing.site_link("brochure"), width="stretch")
    st.caption("Applying is free and does not sign anything. Nothing is ever deducted automatically.")


def _my_agreements(email):
    try:
        rows = I.mine(email) if I.ready() else []
    except Exception:
        logging.exception("Agreements could not be listed")
        rows = []
    if not rows:
        return False
    st.markdown("#### Your agreements")
    for c in rows:
        with st.container(border=True):
            a, b = st.columns([4, 1], vertical_alignment="center")
            a.markdown(f"**{c['contract_no']}** · {html.escape(c['institution_name'])} · {_status(c)}")
            if b.button("Open", key=f"inst_open_{c['id']}", width="stretch"):
                st.query_params.from_dict({"agreement": c["contract_no"], "key": c["access_token"]})
                st.rerun()
    return True


@st.fragment  # changing the numbers redraws only this part, not the whole app
def _calculator_and_form(context, rate, user):
    done = st.session_state.get("inst_done")
    if done:
        st.success(f"Application **{done['no']}** received. ORINNCO will check it and write to **{done['email']}**.")
        if st.button("Send another application", key="inst_again"):
            st.session_state.pop("inst_done")
            st.rerun(scope="fragment")
        return
    currency = context["currency"]
    with st.container(border=True):
        st.markdown("#### Price calculator")
        a, b, u, c = st.columns([1.2, 1, 1, 1.4])
        seats = int(a.number_input("Number of students", 1, I.MAX_SEATS, 500, step=50, key="inst_seats"))
        unit = u.selectbox("Years or months", ["Years", "Months"], key="inst_term_unit")
        if unit == "Years":
            months = 12 * int(b.number_input("Agreement duration", 1, I.MAX_MONTHS // 12, 3, key="inst_years"))
        else:
            months = int(b.number_input("Agreement duration", I.MIN_MONTHS, I.MAX_MONTHS, 6, key="inst_months"))
        term = billing.term_text(months)
        model = "annual"
        if months > 12:
            model = c.radio("Payment", list(MODELS), format_func=MODELS.get, key="inst_model")
        else:
            c.markdown("**Payment**  \nOne payment for the whole period")
        q = I.quote(seats, months, model, rate, currency)
        st.html("<style>@media (max-width: 640px) { [data-testid='stMetricValue'] { font-size: 1.25rem !important; } }</style>")
        m1, m2, m3 = st.columns(3)
        m1.metric("Per year", I.money(q["annual"], currency))
        m2.metric("First payment", I.money(q["due"], currency))
        m3.metric(f"Total for {term}", I.money(q["total"], currency))
        if q["discount"]:
            st.caption(f"✅ {I.advance_discount(months, model)}% advance discount: you save {I.money(q['saved'], currency)}.")
        elif I.advance_discount(months, "advance"):
            st.caption(f"Pay for all {term} in advance and save {I.advance_discount(months, 'advance')}%.")
        if q["last"] != q["due"]:
            st.caption(f"{q['payments']} payments: one before each year. The last one is {I.money(q['last'], currency)}, "
                       f"for {billing.term_text(I.payment_months(months, model)[-1])}.")
        st.caption("Estimate before any applicable tax. ORINNCO confirms the final price in your agreement.")

    if not st.session_state.get("inst_form"):
        a, b = st.columns(2)
        for col, label, kind in ((a, "Apply for Partnership", "agreement"), (b, "Try a free pilot first", "pilot")):
            if col.button(label, type="primary" if kind == "agreement" else "secondary", width="stretch", key=f"inst_apply_{kind}"):
                st.session_state["inst_form"] = kind
                st.rerun(scope="fragment")
        st.caption(f"Free pilot: up to {I.PILOT_SEATS} students for 2 to 4 weeks, after ORINNCO approves it.")
        return
    pilot = st.session_state["inst_form"] == "pilot"
    if st.button("Apply for a full agreement instead" if pilot else "Ask for a free pilot instead", key="inst_switch"):
        st.session_state["inst_form"] = "agreement" if pilot else "pilot"
        st.rerun(scope="fragment")
    if not I.ready():
        st.info(f"Online applications open soon. Until then, please write to **{billing.support_email()}**.")
        return
    with st.form("inst_application"):
        st.markdown("#### Free pilot request" if pilot else "#### Partnership application")
        if pilot:
            seats = int(st.number_input("Students in the pilot *", 1, I.PILOT_SEATS, 25))
        else:
            st.caption(f"{seats:,} students · {term} · "
                       + (MODELS[model] if months > 12 else "One payment") + ". Change these in the calculator above.")
        a, b = st.columns(2)
        data = {
            "institution_name": a.text_input("Institution name *", max_chars=150),
            "institution_type": b.selectbox("Institution type *", I.TYPES),
            "contact_name": a.text_input("Contact person *", max_chars=100, value=user.get("full_name") or ""),
            "designation": b.text_input("Designation *", max_chars=100, placeholder="Principal, Director, HOD..."),
            "contact_email": a.text_input("Official email *", max_chars=150, value=user.get("email") or ""),
            "phone": b.text_input("Phone", max_chars=30),
            "city": a.text_input("City and state", max_chars=100),
            "start_date": b.date_input("Preferred start date", value=None, min_value=dt.date.today(),
                                       max_value=dt.date.today() + dt.timedelta(days=365), format="DD/MM/YYYY"),
        }
        data["scope"] = st.radio("This licence is for", ["all", "departments"], horizontal=True,
                                 format_func={"all": "Whole institution", "departments": "Selected departments"}.get)
        data["departments"] = st.text_input("Departments (needed for selected departments)", max_chars=500,
                                            placeholder="Biochemistry, Biotechnology, BMLS...")
        if not pilot:
            with st.expander("More than one campus?"):
                st.caption("Write the other campuses, one per line. Their students are part of the total above, and each campus "
                           "gets its own dashboard.")
                data["campuses"] = st.text_area("Campus name, students, admin name, admin email", max_chars=2000, height=90,
                                                placeholder="City Campus, 120, Dr Meera Singh, meera@college.edu")
        st.markdown("**Who will manage the college dashboard?** Leave empty if it is the contact person.")
        a, b = st.columns(2)
        data["admin_name"] = a.text_input("Dean / admin name", max_chars=120)
        data["admin_email"] = b.text_input("Dean / admin email", max_chars=150)
        data["message"] = st.text_area("Anything else we should know?", max_chars=1000, height=80)
        with st.expander("🎨 Your logo on student certificates (optional)"):
            st.caption("Your students' certificates can carry your logo next to ORINNCO's. You can also add or change it later "
                       "on your college dashboard.")
            logo = st.file_uploader("Institution logo (PNG, JPG or WebP, under 2 MB)", type=["png", "jpg", "jpeg", "webp"], key="inst_logo")
            a, b = st.columns(2)
            design = {"department": a.text_input("Department on the certificate", max_chars=100),
                      "style": b.selectbox("Certificate style", list(B.STYLES), format_func=B.STYLES.get),
                      "signatory_name": a.text_input("Name under the signature line", max_chars=80),
                      "signatory_title": b.text_input("Signatory's designation", max_chars=80),
                      "permission": st.checkbox(B.PERMISSION, key="inst_logo_ok")}
        sent = st.form_submit_button("Send application", type="primary", width="stretch")
    if sent:
        try:
            if logo:  # a problem with the logo is shown before anything is saved
                B.clean_logo(logo.getvalue())
                if not design["permission"]:
                    raise B.BrandError("Please tick the box that you may give this logo, or remove the logo.")
            saved = I.submit_application(dict(data, seats=seats, months=months, model=model, kind=st.session_state["inst_form"]))
            if logo:
                try:
                    B.save_application_brand(saved["id"], logo.getvalue(), design, saved["contact_email"])
                except Exception:  # the application itself is saved; the logo can be added on the dashboard
                    logging.exception("Application logo was not saved")
            st.session_state["inst_done"] = {"no": saved["contract_no"], "email": saved["contact_email"]}
            st.session_state.pop("inst_form", None)
            st.rerun(scope="fragment")
        except Exception as exc:
            _problem(exc, "application")


# ------------------------------------------------------------------ one agreement
def _pdf_button(c, key):
    """The PDF is made only after a click, so opening a page stays light."""
    state = f"inst_pdf_{c['id']}_{c['status']}_{c.get('approved_at')}"
    if state in st.session_state:
        st.download_button("⬇️ Download agreement (PDF)", st.session_state[state], f"{c['contract_no']}.pdf",
                           "application/pdf", key=key + "_dl", width="stretch")
    elif st.button("📄 Prepare agreement PDF", key=key, width="stretch"):
        from core.institution_pdf import agreement_pdf
        st.session_state[state] = agreement_pdf(c, I.contract_quote(c, signed=True))
        st.rerun()


def _open_dashboard(c, who):
    """Shown when a plan runs: signed-in admins go on, others sign in right here."""
    if who == "admin":
        return
    user = st.session_state.get("sb_user")
    if not user:
        st.info(f"One step left: sign in, or create an account, with **{c['admin_email']}**. Your dashboard then opens on this page.")
        if st.button("Sign in to open the dashboard", type="primary", width="stretch", key="inst_signin"):
            from core.auth_ui import INSTITUTION
            from core.topbar import login_dialog
            st.session_state["dialog_who"] = INSTITUTION
            login_dialog()
    elif user.get("email", "").lower() == c["admin_email"]:
        from core import college as C
        if C.my_membership(force=True):
            st.query_params.clear()
            st.rerun()
    else:
        st.info(f"The dashboard belongs to **{c['admin_email']}**. Please sign in with that email to open it.")


def _agreement(c, who=None):
    q, cur, status = I.contract_quote(c), c["currency"], c["status"]
    st.title(f"🏫 {c['institution_name']}")
    ended = status == "active" and billing._parse_time(c.get("paid_until")) and billing._parse_time(c["paid_until"]) <= I._now()
    st.markdown(f"**{c['contract_no']}** · {'⏸️ Access ended, payment or renewal needed' if ended else _status(c)}")
    if c.get("kind") == "pilot":
        if status == "submitted":
            st.info("ORINNCO is checking your pilot request and will write to your official email.")
        elif status == "active":
            st.metric("Pilot ends on", _date(c["paid_until"]))
            st.success(f"Your free pilot is for {c['seats']} students. To continue later, "
                       "apply with the same admin email, and your students and work stay.")
            _open_dashboard(c, who)
        else:
            st.warning(f"This pilot request is closed. Questions: {billing.support_email()}")
        return
    a, b, d, e = st.columns(4)
    a.metric("Students", f"{I.seats_now(c):,}")
    b.metric("Duration", I.term(c))
    d.metric("First payment" if q["last"] != q["due"] else "Each payment" if q["payments"] > 1 else "Payment", I.money(q["due"], cur))
    e.metric("Access until" if c.get("paid_until") else "Total value",
             _date(c["paid_until"]) if c.get("paid_until") else I.money(q["total"], cur))

    if status == "submitted":
        st.info("ORINNCO is checking your application. The agreement will be sent to your official email.")
        return
    if status in ("rejected", "cancelled"):
        st.warning(f"This agreement is closed. Questions: {billing.support_email()}")
        return
    if status == "approved":
        from core.institution_pdf import terms
        with st.expander("📜 Read the agreement", expanded=True):
            st.markdown(f"**Price:** {I.money(c['rate'], cur)} per student per year × {c['seats']:,} students"
                        + (f", less {c['discount_percent']:g}% discount" if q["discount"] else "")
                        + (f", plus {c['tax_percent']:g}% tax" if q["tax"] else "")
                        + f". **Total: {I.money(q['total'], cur)}.**")
            for i, (title, text) in enumerate(terms(c, q, lambda x: f"{cur} {x:,}"), 1):
                st.markdown(f"**{i}. {title}.** {text}")
        _pdf_button(c, "inst_pdf_read")
        with st.form("inst_accept"):
            a, b = st.columns(2)
            name = a.text_input("Your full name (in English) *", max_chars=120)
            role = b.text_input("Your designation *", max_chars=120)
            agree = st.checkbox("I have read the agreement, and I am authorised to accept it for this institution.")
            if st.form_submit_button("Accept agreement", type="primary", width="stretch"):
                if not agree:
                    st.warning("Please tick the box to accept.")
                else:
                    try:
                        I.accept(c, name, role, c)
                        st.rerun()
                    except Exception as exc:
                        _problem(exc, "acceptance")
        return

    pay = I.next_payment(c)
    if pay:
        with st.container(border=True):
            st.markdown(f"#### Payment {pay['number']} of {pay['of']}: {I.money(pay['amount'], cur)}")
            if pay["due_at"]:
                st.caption(f"Due by {_date(c['paid_until'])}.")
            url = st.session_state.get(f"inst_pay_{c['id']}_{pay['number']}")
            if not pay["open"]:
                st.caption(f"This payment opens {I.PAY_EARLY_DAYS} days before the due date. We will email you.")
            elif url:
                if st.session_state.get("checkout_currency_note"):
                    st.info(st.session_state["checkout_currency_note"])
                st.link_button("💳 Pay securely on Razorpay", url, type="primary", width="stretch")
            elif st.button("Continue to payment", type="primary", width="stretch", key="inst_pay"):
                try:
                    st.session_state[f"inst_pay_{c['id']}_{pay['number']}"] = I.start_payment(c["id"])
                    st.rerun()
                except Exception as exc:
                    _problem(exc, "payment link")
            st.caption(f"To pay by bank transfer or cheque, write to {billing.support_email()} with your agreement number.")
    if status == "active":
        _open_dashboard(c, who)
    if I.is_partner(c):
        _more_seats(c)
        state = f"inst_partner_{c['id']}_{c['paid_until']}"
        if state in st.session_state:
            st.download_button("⬇️ Download partner certificate", st.session_state[state], f"ORINNCO_Partner_{c['partner_id']}.pdf",
                               "application/pdf", key="inst_partner_dl", width="stretch")
        elif st.button("🏅 Prepare partner certificate", key="inst_partner", width="stretch"):
            from core.institution_pdf import partner_certificate_pdf
            st.session_state[state] = partner_certificate_pdf(c)
            st.rerun()
    _pdf_button(c, "inst_pdf_final")
    paid = [o for o in I.payments(c["id"]) if o["status"] in ("paid", "activated")]
    if paid:
        from core.payment_reporting import format_payment
        st.markdown("#### Payment history")
        for o in paid:
            a, b = st.columns([3, 1], vertical_alignment="center")
            a.markdown(f"{_date(o.get('paid_at'))} · **{format_payment(o)}** · {o['reference_id']}")
            key = f"inst_rcpt_{o['id']}"
            if key in st.session_state:
                b.download_button("⬇️ Receipt", st.session_state[key], f"ORINNCO_Receipt_{o['reference_id']}.pdf",
                                  "application/pdf", key=key + "_dl", width="stretch")
            elif b.button("Receipt", key=key + "_make", width="stretch"):
                from core.invoices import college_receipt_pdf
                st.session_state[key] = college_receipt_pdf(o, o.get("offline_ref") or "")
                st.rerun()


@st.fragment
def _more_seats(c):
    with st.expander("➕ Add more students"):
        extra = int(st.number_input("How many more students?", 1, I.MAX_EXTRA_SEATS, 50, key="inst_extra"))
        try:
            q = I.seat_quote(c, extra)
        except I.ContractError as exc:
            st.warning(str(exc))
            return
        st.markdown(f"**{I.money(q['amount'], c['currency'])}** for the {q['days']} days left in your paid period.")
        if c["payment_model"] == "annual" and c["years_paid"] < c["duration_years"]:
            st.caption("Your next yearly payments will include these students.")
        url = st.session_state.get(f"inst_seats_{c['id']}_{extra}")
        if url:
            st.link_button("💳 Pay securely on Razorpay", url, type="primary", width="stretch")
        elif st.button(f"Add {extra} students", key="inst_extra_go", width="stretch"):
            try:
                st.session_state[f"inst_seats_{c['id']}_{extra}"] = I.start_payment(c["id"], extra)
                st.rerun(scope="fragment")
            except Exception as exc:
                _problem(exc, "more seats")


# ------------------------------------------------------------------ owner (Admin > Agreements)
def render_admin(by):
    st.subheader("📄 Institutional agreements")
    if not I.ready():
        st.warning("Run `supabase/migrations/20261227000000_institution_contracts.sql` once in Supabase > SQL Editor, "
                   "then reload this page after 5 minutes.")
        return
    note = st.session_state.pop("inst_admin_note", None)
    if note:
        st.success(note)
    try:
        start, rupees, other = I.year_receipts()
        text = (f"Received since {start:%d %b %Y}: **{I.money(round(rupees, 2), 'INR')}**"
                + (f" and {other} payments in other currencies" if other else "") + ". GST registration limit for services: ₹20 lakh a year.")
        (st.error if rupees >= 1500000 else st.caption)(text + (" You are close to it: please register for GST now." if rupees >= 1500000 else ""))
    except Exception:
        logging.exception("Yearly receipts could not be read")
    rows = I.all_contracts()
    if not rows:
        st.info("No applications yet. They appear here when an institution applies on the Institutional page.")
        return
    waiting = sum(c["status"] == "submitted" for c in rows)
    st.caption(f"{len(rows)} agreements · {waiting} waiting for your approval · "
               f"{sum(c['status'] == 'active' for c in rows)} active")
    found = {c["id"]: c for c in rows}  # picked by id, so it stays open when its status changes
    pick = st.selectbox("Open an agreement", list(found), key="inst_admin_pick",
                        format_func=lambda i: f"{_status(found[i])} · {found[i]['contract_no']} · {found[i]['institution_name']}")
    with st.container(border=True):
        _admin_one(found[pick], by)


def _admin_one(c, by):
    q, cur, status, cid = I.contract_quote(c), c["currency"], c["status"], c["id"]
    pilot = c.get("kind") == "pilot"
    st.markdown(f"{_status(c)} · **{html.escape(I.summary(c))}**")
    st.text(f"Contact: {c['contact_name']}, {c['designation']} · {c['contact_email']} · {c.get('phone') or '-'}\n"
            f"Portal admin: {c['admin_name']} · {c['admin_email']}\n"
            f"Type: {c['institution_type']} · City: {c.get('city') or '-'} · "
            f"{'Only departments' if c.get('scope') == 'departments' else 'Whole institution, departments'}: {c.get('departments') or '-'}\n"
            + "".join(f"Campus: {x['name']} · {x['seats']} students · {x['admin_name']} · {x['admin_email']}\n" for x in c.get("campuses") or [])
            + f"Start: {c.get('start_date') or 'on payment'} · Message: {c.get('message') or '-'}")
    design = B.application_brand(cid)
    if B.logo_bytes(design):
        x, y = st.columns([1, 5])
        x.image(B.logo_bytes(design), width=80)
        y.caption(f"Logo for student certificates, permission given by {design['permission_by']}. "
                  "Please check that it is really this institution's logo before you approve.")
    if not pilot:
        st.markdown(f"{I.term(c)} · Payments **{' + '.join(I.money(x, cur) for x in q['dues'])}** · Total **{I.money(q['total'], cur)}**")

    def act(work, message):
        try:
            result = work()
            st.session_state["inst_admin_note"] = message(result) if callable(message) else message
            st.rerun()
        except Exception as exc:
            _problem(exc, "owner action")
            if not isinstance(exc, I.ContractError):
                st.caption(f"{type(exc).__name__}: {str(exc)[:220]}")

    if pilot and status == "submitted":
        with st.form(f"inst_pilot_{cid}"):
            days = st.selectbox("Pilot length", I.PILOT_DAYS, index=2, format_func=lambda d: f"{d // 7} weeks")
            if st.form_submit_button("Start the free pilot", type="primary"):
                act(lambda: I.start_pilot(c, by, days), lambda r: "The pilot is running" + (" and the institution was emailed." if r[1] else
                                                                                           ". The email was not sent, so please tell them yourself."))
    if status in ("submitted", "approved") and not pilot:
        with st.form(f"inst_approve_{cid}"):
            a, m, b, d, e = st.columns(5)
            months = m.number_input("Months", I.MIN_MONTHS, I.MAX_MONTHS, I.term_months(c), help="12 = 1 year, 18 = 1 year 6 months")
            seats = a.number_input("Students", 1, 100000, int(c["seats"]))
            rate = b.number_input(f"Price per student / year ({cur})", min_value=0.01, value=float(c["rate"]))
            discount = d.number_input("Discount %", 0.0, 90.0, float(c["discount_percent"]))
            tax = e.number_input("Tax (GST) %", 0.0, 50.0, float(c["tax_percent"]),
                                 help="Keep 0 unless ORINNCO is registered for GST.")
            if st.form_submit_button("Approve and email the agreement" if status == "submitted" else "Save and email again",
                                     type="primary"):
                act(lambda: I.approve(c, by, int(seats), rate, discount, tax, int(months)),
                    lambda r: "Approved. The agreement was emailed." if r[1] else
                    "Approved, but the email was not sent. Copy the private link below and send it yourself.")
    if status in ("approved", "signed", "active"):
        st.caption("Private link for the institution (anyone with it can open this agreement):")
        st.code(I.private_link(c), language=None)
        if not pilot:
            _pdf_button(c, f"inst_admin_pdf_{cid}")
    pay = I.next_payment(c)
    if pay and pay["open"]:
        with st.form(f"inst_offline_{cid}_{pay['number']}"):
            st.markdown(f"**Payment {pay['number']} of {pay['of']}** received by bank transfer, cheque or DD?")
            ref = st.text_input("Bank reference (UTR) / cheque number", max_chars=80)
            sure = st.checkbox(f"I have {I.money(pay['amount'], cur)} in the bank account.")
            if st.form_submit_button("Record payment and switch on"):
                if sure:
                    act(lambda: I.record_offline(cid, ref), "Payment recorded. The college workspace is active.")
                else:
                    st.warning("Tick the box after you have checked the bank account.")
    if I.is_partner(c):
        with st.expander("More seats paid by bank transfer or cheque"):
            extra = int(st.number_input("More students", 1, I.MAX_EXTRA_SEATS, 50, key=f"inst_adm_extra_{cid}"))
            amount = I.money(I.seat_quote(c, extra)["amount"], cur)
            with st.form(f"inst_extra_offline_{cid}_{c.get('added_seats')}", clear_on_submit=True):
                ref = st.text_input("Bank reference (UTR) / cheque number", max_chars=80, key=f"inst_adm_ref_{cid}")
                sure = st.checkbox(f"I have {amount} in the bank account.")
                if st.form_submit_button("Add the seats"):
                    if sure:
                        act(lambda: I.record_offline(cid, ref, extra), f"{extra} seats added.")
                    else:
                        st.warning("Tick the box after you have checked the bank account.")
    if status in ("submitted", "approved", "signed"):
        word = "Reject application" if status == "submitted" else "Cancel agreement"
        sure = st.checkbox(f"Yes, {word.lower()}", key=f"inst_close_sure_{cid}")
        if st.button(word, key=f"inst_close_{cid}", disabled=not sure):
            act(lambda: I.close(c, "rejected" if status == "submitted" else "cancelled"), "The agreement is closed.")
