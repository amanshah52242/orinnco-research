"""Pricing, payments, certificates and college enquiries (/pricing). Open to everyone,
so Razorpay can send students back here even if they are logged out in that tab."""
import logging
import re

import html

import streamlit as st

from core import billing, country_pricing
from core.invoices import payment_invoice_pdf
from core.legal_text import refund_text
from core.certificates import (COURSES, PASS_MARK, certificate_buttons, issue_certificate,
                               lookup_certificate, my_certificates, score, cert_kind, practical_scorecard,
                               scorecard_rows)

user = st.session_state.get("sb_user")


# ---------------- Back from Razorpay ----------------
def handle_razorpay_return():
    params = {k: st.query_params.get(k) for k in st.query_params}
    link_id = params.get("razorpay_payment_link_id")
    if not link_id:
        return
    if not re.fullmatch(r"plink_[A-Za-z0-9]{6,30}", link_id):
        st.query_params.clear()
        return
    if params.get("razorpay_signature") and not billing.signature_ok(params):
        st.error("This payment link could not be verified. If money was taken, please contact us.")
        st.query_params.clear()
        return
    try:
        result = billing.confirm_payment_link(link_id)
        college_order = False
        if result == "unknown":
            result = billing.confirm_college_payment_link(link_id)
            college_order = result != "unknown"
    except Exception:
        logging.exception("Could not confirm Razorpay return for %s", link_id)
        st.warning("We could not confirm the payment right now. Please refresh this page in a minute. "
                   "If money was taken, your plan switches on by itself the next time you sign in.")
        return
    mail = billing.support_email()
    if college_order and result == "activated":
        st.balloons()
        st.success("🎉 Payment verified and your **college workspace is active**.")
        st.info("The Dean / admin signs in to ORINNCO with the admin email given in the form (or signs up with it) "
                "and opens **🏛️ Institutions** to add students and share the college join code. "
                "The agreement and receipt are in your private agreement link.")
    elif college_order and result == "paid":
        st.success("🎉 Payment verified. ORINNCO is finishing your college workspace set-up and will contact the "
                   f"billing email shortly. Questions: **{mail}**.")
    elif result in ("paid", "already"):
        st.balloons()
        st.success("🎉 Payment successful. Your **ORINNCO** plan is active.")
        if not user:
            st.info("You can close this tab and go back to the ORINNCO tab, or sign in here with the Login button.")
    elif result == "partially_paid":
        st.warning(f"Only part of the amount was received. Please email **{mail}** with your Razorpay receipt.")
    elif result == "currency_mismatch":
        st.warning(f"This payment was made in a different currency than the order. Please email **{mail}** with your receipt.")
    elif result == "unknown":
        st.warning(f"We could not find this payment in ORINNCO. If money was taken, email **{mail}** with your receipt.")
    else:
        st.warning(f"Razorpay says this payment is **{result}**. If money was taken, wait a minute and refresh this page.")
    st.query_params.clear()


def lookup_partner(partner_id):
    from core.institution import lookup_partner as find
    return find(partner_id)


def show_partner(p, partner_id):
    until = billing._parse_time(p["until"]).astimezone(billing.IST)
    who = html.escape(p["name"]) + (f", {html.escape(p['city'])}" if p["city"] else "")
    if p["valid"]:
        st.success(f"✅ **Valid ORINNCO partner {html.escape(partner_id.upper())}:** {who} · valid until {until:%d %b %Y}")
    else:
        st.warning(f"**{who}** was an ORINNCO partner. This certificate ended on {until:%d %b %Y}.")


def show_certificate(cert):
    """A valid certificate on the verify page. A Verified Practical Certificate also shows its scorecard."""
    kind = cert_kind(cert)
    when = str(cert["issued_at"])[:10]
    if (cert.get("college") or {}).get("name"):
        when += f" · earned through **{html.escape(cert['college']['name'])}**"
    if cert.get("course_id") == "practical_verified":
        card = practical_scorecard(cert["id"])
        st.success(f"✅ **Valid {kind} {html.escape(cert['id'].upper())}** · **{html.escape(cert['full_name'])}** · issued {when}")
        st.markdown("**Practical Proof Scorecard** (no-hint exam, one row per machine)")
        if card:
            st.dataframe(scorecard_rows(card), hide_index=True, width="stretch")
            st.caption(f"Machines: {len(card)} · average accuracy {cert['score']}% · safety mistakes: "
                       f"{sum(c['safety'] for c in card)}")
        else:
            st.caption(html.escape(cert["course_title"]) + f" · average accuracy {cert['score']}%")
        return
    st.success(f"✅ **Valid {kind} {html.escape(cert['id'].upper())}:** {html.escape(cert['full_name'])} · "
               f"{html.escape(cert['course_title'])} · score {cert['score']}% · issued {when}")


st.title("💎 ORINNCO Plans")
pricing_region = country_pricing.pricing_context()
st.caption(f"Learn lab skills with 3D virtual machines and a tutor. Prices shown for {'international visitors' if pricing_region['country'] == country_pricing.UNKNOWN else pricing_region['country']} in {pricing_region['currency']}. Your checkout uses the same currency.")
handle_razorpay_return()
_verify_id = st.query_params.get("verify")
if _verify_id:  # opened from the QR code on a certificate
    try:
        _partner = lookup_partner(_verify_id)
        _cert = None if _partner else lookup_certificate(_verify_id)
    except Exception:
        _partner = _cert = None
    if _partner:
        show_partner(_partner, _verify_id)
    elif _cert:
        show_certificate(_cert)
    else:
        st.error(f"No ORINNCO certificate with the ID {html.escape(_verify_id[:16])} was found.")
if billing.free_for_me():
    st.success("🎉 **Free during launch!** Every lab machine, every research tool, the tutor and the certificates are "
               "unlocked for everyone. No payment needed.")

if billing.payments_ready() and billing.is_test_mode():
    st.warning("TEST MODE: Razorpay test keys are in use. No real money is taken. "
               "Switch to live keys after your Razorpay account is activated.")

# orinnco.com/verify/ with no ID opens straight on the Verify tab
_open_tab = {"verify": "Verify certificate", "mine": "My plan & certificates"}.get(st.query_params.get("tab"))
tab_plans, tab_mine, tab_college, tab_verify, tab_policy = st.tabs(
    ["Plans", "My plan & certificates", "College", "Verify certificate", "Refund & policies"],
    default=_open_tab)

# ---------------- Plans ----------------
with tab_plans:
    free_now = billing.free_for_me()
    student_local = billing.local_plan_price("student_year", pricing_region)
    researcher_local = billing.local_plan_price("researcher_year", pricing_region)
    currency = pricing_region["currency"]
    student_display = country_pricing.format_price(student_local, currency)
    researcher_display = country_pricing.format_price(researcher_local, currency)

    cards = st.columns(3)
    with cards[0].container(border=True):
        st.subheader("Free")
        st.markdown(f"### {country_pricing.format_price(0, currency)}")
        st.markdown(f"- Literature Search and Research Library\n- DNA & RNA, Protein Sequence and Amino Acid tools\n"
                    f"- **{billing.free_lab_credits()} lab credits every month** (1 credit = 1 machine test or 1 hands-on practical)\n"
                    "- 🧊 3D Microscope, all calculators and quizzes")
        st.caption("Free forever. No card needed.")
    with cards[1].container(border=True):
        st.subheader("Student ⭐")
        st.markdown(f"### {student_display} / year")
        st.markdown("- **All 182 lab machines without limits**: tests and hands-on practicals\n"
                    "- Every 3D lab with the guided tutor\n- Education Hub, Student Learning Hub, Body Lens and Exam Prep\n"
                    "- **Completion certificates (PDF)** with a verify ID\n"
                    "- 📲 **ORINNCO phone app**: daily challenge, flashcards and 3D practicals, also without internet\n"
                    "- Advanced research and bioinformatics tools and AI Research Assistant are exclusive to Researcher / College Student")
    with cards[2].container(border=True):
        st.subheader("Researcher / College Student 🔬")
        st.markdown(f"### {researcher_display} / year")
        st.markdown("- **Everything in ORINNCO — all Student features plus the full research suite**\n"
                    "- Literature Search, Research Library, Scientific Fields and Scientific Explorer\n"
                    "- DNA & RNA Analyzer, Protein Sequence, Amino Acid and all protein structure tools\n"
                    "- BLAST Explorer, Biological Database Explorer and Research Project Workspace\n"
                    "- **AI Research Assistant included**\n- 📲 **ORINNCO phone app** included")

    with st.container(border=True):
        a, b = st.columns([3, 1], vertical_alignment="center")
        a.markdown("**🏛️ College, university or research institute?** Get your own dashboard, for as many months or years as you choose.")
        if b.button("Institutional Partnership", key="plans_institutional", width="stretch"):
            st.switch_page("institutional.py")

    if free_now:
        st.info("🎉 Right now **everything is free for everyone**. Individual plans are currently free during launch.")

    st.markdown("#### Plan prices" if free_now else "#### Choose your plan")
    cols = st.columns(len(billing.PLANS))
    for col, (plan_id, plan) in zip(cols, billing.PLANS.items()):
        with col:
            with st.container(border=True):
                st.markdown(f"**{plan['name']}**")
                local_plan_price = billing.local_plan_price(plan_id, pricing_region)
                st.markdown(f"## {country_pricing.format_price(local_plan_price, currency)}")
                st.caption(plan["note"])
                if free_now:
                    st.caption("✅ Free for now")
                elif not user:
                    st.button("Sign in to buy", key=f"buy_{plan_id}", disabled=True, width="stretch")
                elif not billing.payments_ready():
                    st.button("Coming soon", key=f"buy_{plan_id}", disabled=True, width="stretch")
                elif st.button("Get " + plan["name"], key=f"buy_{plan_id}", type="primary", width="stretch"):
                    try:
                        st.session_state["checkout_url"] = billing.create_checkout(plan_id)
                        st.session_state["checkout_plan"] = plan["name"]
                    except Exception as exc:
                        logging.exception("ORINNCO checkout creation failed for plan %s", plan_id)
                        # Show a useful, non-secret diagnostic to the signed-in user.
                        detail = str(exc).replace("\n", " ").strip()
                        if len(detail) > 350:
                            detail = detail[:350] + "..."
                        st.error("The payment page could not be opened.")
                        st.caption(f"Technical reason: {type(exc).__name__}: {detail or 'No additional error message.'}")
    if st.session_state.get("checkout_url"):
        st.success(f"Your payment page for **{st.session_state['checkout_plan']}** is ready. Pay with UPI, card, "
                   "net banking or a wallet on Razorpay's secure page.")
        if st.session_state.get("checkout_currency_note"):
            st.info(st.session_state["checkout_currency_note"])
        st.link_button("💳 Pay now on Razorpay", st.session_state["checkout_url"], type="primary")
        st.caption("After paying, your plan switches on by itself. If it does not, open "
                   "**My plan & certificates → Check my payment**.")
    if not user:
        st.info("Please use the **Login** button at the top to sign in or create a free account"
                + (" to use everything for free." if billing.free_for_me() else " first."))
    elif not billing.payments_ready() and not billing.free_for_me():
        st.caption("Online payment is being set up. Until then, email "
                   f"**{billing.support_email()}** to get a plan.")

# ---------------- My plan & certificates ----------------
with tab_mine:
    if not user:
        st.info("Sign in to see your plan and certificates.")
    else:
        st.metric("Your plan", billing.plan_label())
        if billing.payment_option_added() and st.button("🔄 Check my payment"):
            try:
                n = billing.check_my_pending_payments(limit=10)
                billing.get_subscription(force=True)
                if n:
                    st.success("Payment found. Your plan is now active. 🎉")
                    st.rerun()
                else:
                    st.info("No new paid payment found yet. UPI can take a minute, so try again shortly.")
            except Exception:
                st.warning("Could not reach Razorpay right now. Please try again in a minute.")
        rows = billing.my_payments()
        if rows:
            with st.expander("Payment history"):
                metadata = user.get("user_metadata") or {}
                customer_name = (metadata.get("full_name") or metadata.get("name")
                                 or metadata.get("display_name") or "")
                for r in rows:
                    plan_title = (billing.plan_info(r["plan_id"]) or {}).get("name", r["plan_id"])
                    currency_code = r.get("currency") or "INR"
                    display_amount = country_pricing.format_price(
                        (r.get("amount_minor") or r["amount_paise"]) /
                        (10 ** country_pricing.currency_exponent(currency_code)), currency_code
                    )
                    st.write(f"{str(r.get('paid_at') or r['created_at'])[:10]} · {plan_title} · {display_amount} · {r['status']}")
                    if r.get("status") == "paid":
                        if st.button("✉️ Email my receipt", key=f"email_invoice_{r.get('id')}", width="stretch"):
                            if billing.email_my_paid_invoice(r.get("id")):
                                st.success("Receipt email sent. Please check your inbox and spam folder.")
                            else:
                                st.warning("The receipt email could not be sent right now. Please download the receipt "
                                           f"below, or email {billing.support_email()}.")
                        try:
                            invoice_bytes = payment_invoice_pdf(r, customer_name, billing.app_url())
                            invoice_id = str(r.get("id") or r.get("reference_id") or "payment")[-10:].replace("-", "").upper()
                            st.download_button(
                                "⬇️ Download payment receipt (PDF)",
                                data=invoice_bytes,
                                file_name=f"ORINNCO_Receipt_{invoice_id}.pdf",
                                mime="application/pdf",
                                key=f"invoice_{r.get('id') or invoice_id}",
                                width="stretch",
                            )
                        except Exception:
                            logging.exception("Could not generate ORINNCO payment invoice")
                            st.caption("Your payment is verified. The invoice PDF is temporarily unavailable; please contact support.")

        st.divider()
        st.subheader("🎓 Certificate courses")
        st.caption(f"Practise the machines in the Education Hub, then take the final test. "
                   f"Score {int(PASS_MARK * 100)}% or more to get your certificate.")
        try:
            from core.courses import COURSES as ALL_COURSES
            st.info(f"📜 **{len(ALL_COURSES)} more certificate courses** - one for every lab machine, plus professional programs "
                    "and career tracks - are in **🎓 Exam Prep & Courses** (button at the top of the page).")
        except Exception:
            pass
        if not billing.certificates_ready():
            st.info("📜 Certificates are coming soon.")
        elif not billing.is_pro():
            billing.render_locked("Certificates")
        else:
            course_id = st.selectbox("Course", list(COURSES), format_func=lambda c: COURSES[c]["title"])
            course = COURSES[course_id]
            with st.form(f"quiz_{course_id}"):
                full_name = st.text_input("Your full name in English letters (as it should appear on the certificate)", max_chars=80)
                answers = []
                for i, (q, opts, _right) in enumerate(course["questions"]):
                    pick = st.radio(f"{i + 1}. {q}", range(len(opts)), format_func=lambda j, o=opts: o[j],
                                    index=None, key=f"q_{course_id}_{i}")
                    answers.append(pick)
                sent = st.form_submit_button("Submit test", type="primary")
            if sent:
                if len(full_name.strip()) < 3:
                    st.warning("Please type your full name.")
                elif None in answers:
                    st.warning("Please answer every question.")
                else:
                    result = score(course_id, answers)
                    if result < PASS_MARK:
                        st.error(f"You scored {round(result * 100)}%. You need {int(PASS_MARK * 100)}%. "
                                 "Practise in the 3D labs and try again.")
                    else:
                        try:
                            cid = issue_certificate(user, full_name, course_id, result)
                            try:
                                from core.college import log_activity
                                log_activity("certificate", None, COURSES[course_id]["title"])
                            except Exception:
                                pass
                            st.success(f"🎉 Passed with {round(result * 100)}%! Certificate **{cid}** is ready below.")
                        except Exception:
                            st.error("You passed, but the certificate could not be saved. Please try again.")
            try:
                certs = my_certificates(user["id"])
            except Exception:
                certs = []
            for c in certs:
                with st.container(border=True):
                    st.markdown(f"**{c['course_title']}** · {c['score']}% · ID `{c['id']}`")
                    certificate_buttons(c, f"dl_{c['id']}")

# ---------------- For colleges ----------------
with tab_college:
    st.subheader("🏛️ Institutional Partnership")
    st.markdown("Colleges, universities, laboratories and research institutes join ORINNCO with an agreement for as many months or years as they choose.")
    if st.button("See prices and apply", type="primary", key="college_tab_institutional"):
        st.switch_page("institutional.py")

# ---------------- Verify ----------------
with tab_verify:
    st.subheader("✅ Verify an ORINNCO certificate")
    cert_id = st.text_input("Certificate or partner ID (for example ORN-1A2B3C4D)", max_chars=16)
    if st.button("Verify") and cert_id:
        try:
            partner = lookup_partner(cert_id)
            cert = None if partner else lookup_certificate(cert_id)
        except Exception:
            partner = cert = None
            st.warning("Verification is not available right now.")
        if partner:
            show_partner(partner, cert_id)
        elif cert:
            show_certificate(cert)
        else:
            st.error("No certificate with this ID was found.")

# ---------------- Policies (Razorpay needs these on the website) ----------------
with tab_policy:
    mail = billing.support_email()
    st.subheader("Pricing, refund and cancellation policy")
    st.markdown(refund_text(mail, launch_free=billing.free_launch()))
    st.page_link("legal.py", label="⚖️ Privacy Policy, Terms and other policies")
