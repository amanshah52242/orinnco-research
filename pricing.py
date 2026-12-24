"""Pricing, payments, certificates and college enquiries (/pricing). Open to everyone,
so Razorpay can send students back here even if they are logged out in that tab."""
import logging
import re

import html

import streamlit as st

from core import billing, country_pricing
from core.invoices import payment_invoice_pdf
from core.certificates import (COURSES, PASS_MARK, certificate_pdf, issue_certificate,
                               lookup_certificate, my_certificates, score)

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
                "and opens **🏫 College portal** to add students and share the college join code.")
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
    if college_order:
        for key in ("college_checkout_url", "college_checkout_reference", "college_checkout_amount", "college_checkout_currency",
                    "college_checkout_plan", "college_checkout_seats"):
            st.session_state.pop(key, None)
    st.query_params.clear()


st.title("💎 ORINNCO Plans")
pricing_region = country_pricing.pricing_context()
st.caption(f"Learn lab skills with 3D virtual machines and a tutor. Prices shown for {pricing_region['country']} in {pricing_region['currency']}. Your checkout uses the same currency.")
handle_razorpay_return()
_verify_id = st.query_params.get("verify")
if _verify_id:  # opened from the QR code on a certificate
    try:
        _cert = lookup_certificate(_verify_id)
    except Exception:
        _cert = None
    if _cert:
        st.success(f"✅ **Valid ORINNCO certificate {html.escape(_verify_id.upper())}:** {html.escape(_cert['full_name'])} · "
                   f"{html.escape(_cert['course_title'])} · score {_cert['score']}% · issued {str(_cert['issued_at'])[:10]}")
    else:
        st.error(f"No ORINNCO certificate with the ID {html.escape(_verify_id[:16])} was found.")
if billing.free_for_me():
    st.success("🎉 **Free during launch!** Every lab machine, every research tool, the tutor and the certificates are "
               "unlocked for everyone. No payment needed.")

if billing.payments_ready() and billing.is_test_mode():
    st.warning("TEST MODE: Razorpay test keys are in use. No real money is taken. "
               "Switch to live keys after your Razorpay account is activated.")

# orinnco.com/verify/ with no ID opens straight on the Verify tab
_open_verify = st.query_params.get("tab") == "verify"
tab_plans, tab_mine, tab_college, tab_verify, tab_policy = st.tabs(
    ["Plans", "My plan & certificates", "College", "Verify certificate", "Refund & policies"],
    default="Verify certificate" if _open_verify else None)

# ---------------- Plans ----------------
with tab_plans:
    free_now = billing.free_for_me()
    student_local = billing.local_plan_price("student_year", pricing_region)
    researcher_local = billing.local_plan_price("researcher_year", pricing_region)
    seat_local = billing.college_seat_price(pricing_region)
    currency = pricing_region["currency"]
    student_display = country_pricing.format_price(student_local, currency)
    researcher_display = country_pricing.format_price(researcher_local, currency)
    college_seat_display = country_pricing.format_price(seat_local, currency)

    st.session_state["selected_college_plan"] = "Custom"
    st.markdown("#### 🏫 Custom College Premium")
    st.caption(f"Choose exactly how many student seats your institution needs. Pricing is {college_seat_display} per student per year.")
    # The seat count sits outside the form so the price updates the moment it changes.
    checkout_open = bool(st.session_state.get("college_checkout_url"))
    students = int(st.number_input(
        "Number of students (seats) *", min_value=1, max_value=100000, value=50, step=1, key="college_seats",
        disabled=checkout_open, help="Enter the exact number of students who need ORINNCO access for one year."))
    college_total = students * seat_local
    with st.container(border=True):
        p1, p2, p3 = st.columns(3)
        p1.metric("Price per student", f"{college_seat_display} / year")
        p2.metric("Students", f"{students:,}")
        p3.metric("Total to pay (1 year)", country_pricing.format_price(college_total, currency))
        st.caption(f"{college_seat_display} × {students:,} students = **{country_pricing.format_price(college_total, currency)}** "
                   "for one year · all taxes included · no automatic renewal. Razorpay shows this exact amount before you pay.")
    with st.form("college_plan_checkout_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        institution = c1.text_input("College / university name *", max_chars=150)
        buyer = c2.text_input("Billing contact name *", max_chars=100)
        buyer_email = c1.text_input("Billing email *", max_chars=150)
        phone = c2.text_input("Phone number", max_chars=30)
        city = st.text_input("City and state", max_chars=100)
        st.markdown("**College account administrator**")
        d1, d2 = st.columns(2)
        dean_name = d1.text_input("Dean / primary admin name *", max_chars=120)
        dean_email = d2.text_input("Dean / primary admin email *", max_chars=150)
        st.markdown("**Second administrator (optional)**")
        a1, a2, a3 = st.columns(3)
        second_name = a1.text_input("HOD / lab instructor name", max_chars=120)
        second_email = a2.text_input("Second admin email", max_chars=150)
        second_role_label = a3.selectbox("Role", ["HOD", "Lab instructor"])
        submitted = st.form_submit_button(
            f"Continue to pay {country_pricing.format_price(college_total, currency)}", type="primary", width="stretch",
            disabled=(not billing.payment_option_added() or checkout_open)
        )
    if not billing.payment_option_added():
        st.warning("College checkout is temporarily unavailable because the payment gateway is not fully configured.")
    if submitted:
        valid = (
            len(institution.strip()) >= 2 and len(buyer.strip()) >= 2
            and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", buyer_email.strip()) is not None
            and len(dean_name.strip()) >= 2
            and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", dean_email.strip()) is not None
        )
        if not valid:
            st.warning("Please complete the institution, billing contact, valid billing email, Dean name and Dean email.")
        elif second_email.strip() and second_email.strip().lower() == dean_email.strip().lower():
            st.warning("Use a different email for the second administrator.")
        else:
            try:
                url, reference, amount, checkout_currency = billing.create_college_checkout({
                    "plan": "Custom", "students": int(students), "institution_name": institution,
                    "buyer_name": buyer, "buyer_email": buyer_email, "phone": phone, "city": city,
                    "dean_name": dean_name, "dean_email": dean_email, "second_admin_name": second_name,
                    "second_admin_email": second_email,
                    "second_admin_role": "hod" if second_role_label == "HOD" else "lab_instructor",
                })
                st.session_state["college_checkout_url"] = url
                st.session_state["college_checkout_reference"] = reference
                st.session_state["college_checkout_amount"] = amount
                st.session_state["college_checkout_currency"] = checkout_currency
                st.session_state["college_checkout_plan"] = f"Custom · {int(students)} seats"
                st.session_state["college_checkout_seats"] = int(students)
                st.rerun()  # lock the seat count and show the payment button
            except Exception as exc:
                logging.exception("College checkout creation failed")
                st.error("We could not create the college payment link. Please check the details and try again.")
                st.caption(f"Reason: {type(exc).__name__}: {str(exc)[:220]}")
    if st.session_state.get("college_checkout_url"):
        paid_currency = st.session_state.get("college_checkout_currency", currency)
        paid_seats = st.session_state.get("college_checkout_seats") or students
        paid_total = st.session_state["college_checkout_amount"]
        per_seat = country_pricing.format_price(paid_total / paid_seats, paid_currency)
        st.success(
            f"**Amount to pay: {country_pricing.format_price(paid_total, paid_currency)}** · {paid_seats:,} students × "
            f"{per_seat} for 1 year · Order {st.session_state['college_checkout_reference']}"
        )
        if st.session_state.get("checkout_currency_note"):
            st.info(st.session_state["checkout_currency_note"])
        st.link_button("💳 Pay college plan securely with Razorpay", st.session_state["college_checkout_url"],
                       type="primary", width="stretch")
        st.caption("After payment, Razorpay returns here. ORINNCO checks the payment with Razorpay and switches the "
                   "college workspace on straight away.")
        if st.button("Start a new college order", key="college_checkout_reset"):
            for key in ("college_checkout_url", "college_checkout_reference", "college_checkout_amount",
                        "college_checkout_currency", "college_checkout_plan", "college_checkout_seats"):
                st.session_state.pop(key, None)
            st.rerun()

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
        st.markdown("- Everything in Free\n- **All 182 lab machines without limits**: tests and hands-on practicals\n"
                    "- Every 3D lab with the tutor\n- **Completion certificates (PDF)** with a verify ID")
    with cards[2].container(border=True):
        st.subheader("Researcher / PhD 🔬")
        st.markdown(f"### {researcher_display} / year")
        st.markdown("- **Everything in ORINNCO**\n- Everything in Student\n- Research Project Workspace and BLAST Explorer\n"
                    "- Protein 3D Structure, Structure Analysis and Active Site tools\n- Biological Database Explorer")

    st.markdown("---")
    st.subheader("🏫 College Premium · Custom seats")
    st.info(f"No fixed packages. Your institution chooses the exact number of student seats and pays {college_seat_display} per seat per year. The custom checkout form is above.")

    if free_now:
        st.info("🎉 Right now **everything is free for everyone**. Individual plans are currently free during launch. College packages can still be purchased separately when Razorpay checkout is configured.")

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
                                st.success("Receipt email sent from orinnco@zohomail.in.")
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
                    st.download_button("⬇️ Download PDF", certificate_pdf(c), file_name=f"ORINNCO_{c['id']}.pdf",
                                       mime="application/pdf", key=f"dl_{c['id']}")

# ---------------- For colleges ----------------
with tab_college:
    st.subheader("🏫 ORINNCO College Premium")
    st.markdown("Give every student access to ORINNCO virtual labs, assignments, submissions and activity tracking.")
    st.markdown(f"**Custom pricing:** {college_seat_display} per student seat per year in your detected region. Choose the exact number of seats your institution needs — no fixed packages.")
    st.info("Complete the custom college details in the Plans tab to calculate your total and continue to secure Razorpay checkout.")

# ---------------- Verify ----------------
with tab_verify:
    st.subheader("✅ Verify an ORINNCO certificate")
    cert_id = st.text_input("Certificate ID (for example ORN-1A2B3C4D)", max_chars=16)
    if st.button("Verify") and cert_id:
        try:
            cert = lookup_certificate(cert_id)
        except Exception:
            cert = None
            st.warning("Verification is not available right now.")
        if cert:
            st.success(f"Valid certificate: **{cert['full_name']}** completed **{cert['course_title']}** "
                       f"with {cert['score']}% on {str(cert['issued_at'])[:10]}.")
        else:
            st.error("No certificate with this ID was found.")

# ---------------- Policies (Razorpay needs these on the website) ----------------
with tab_policy:
    mail = billing.support_email()
    st.subheader("Pricing, refund and cancellation policy")
    st.markdown(f"""
**Last updated:** 20 December 2026

**What you buy.** The ORINNCO Student plan and Researcher / PhD plan are digital subscriptions. A plan switches
on in your account right after the payment succeeds. Nothing is shipped. Access lasts for 1 year (365 days)
and does **not** renew automatically. Free accounts get a set number of lab credits each month.

**Prices.** Prices are displayed in the local currency available for your detected country. India prices are in INR. International prices use country-specific price points or a converted reference price with a buffer for currency movement and payment costs. The final currency and amount are shown by Razorpay before payment. We may change prices in future; a change never affects a plan you have already paid for.

**Payments.** Payments are processed securely by Razorpay. We never see or store your card, UPI or bank details.

**Refunds.**
- If you are not happy, email **{mail}** within **7 days** of your first purchase for a full refund.
- If you were charged twice, or paid but your plan did not switch on, we refund or fix it in full.
- Approved refunds go back to the original payment method within **5-7 working days**.
- After 7 days, or for renewals, we do not refund the unused part of a plan.

**Cancellation.** Plans do not auto-renew, so there is nothing to cancel. Your access simply ends on the
expiry date. You keep certificates you have already earned.

**College plans** follow the terms in the invoice or agreement signed with the institution.

**Contact.** {mail}. We reply within 2 working days.
""")
    st.page_link("legal.py", label="⚖️ Privacy Policy, Terms and other policies")
