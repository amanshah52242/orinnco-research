"""Pricing, payments, certificates and college enquiries (/pricing). Open to everyone,
so Razorpay can send students back here even if they are logged out in that tab."""
import logging
import re

import streamlit as st

from core import billing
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
        st.warning("We could not confirm the payment right now. Please refresh this page in a minute. "
                   "Your payment will not be activated until Razorpay verifies it.")
        return
    if result in ("paid", "already"):
        st.balloons()
        if college_order:
            st.success("🎉 College plan payment verified! ORINNCO has verified the payment. The college workspace is now queued for admin activation.")
            st.info("Your order is recorded and waiting for ORINNCO admin activation. Please keep your Razorpay receipt for reference.")
        else:
            st.success("🎉 Payment successful. Your **ORINNCO** plan is active.")
            if not user:
                st.info("You can close this tab and go back to the ORINNCO tab, or sign in here with the Login button.")
    elif result == "partially_paid":
        st.warning("Only part of the amount was received. Please contact ORINNCO support.")
    else:
        st.warning(f"Razorpay says this payment is **{result}**. If money was taken, wait a minute and refresh this page.")
    if college_order:
        for key in ("college_checkout_url", "college_checkout_reference", "college_checkout_amount", "college_checkout_plan"):
            st.session_state.pop(key, None)
    st.query_params.clear()


st.title("💎 ORINNCO Plans")
st.caption("Learn lab skills with 3D virtual machines and a tutor. Prices are in Indian rupees and include all taxes.")
handle_razorpay_return()
if billing.free_for_me():
    st.success("🎉 **Free during launch!** Every lab machine, every research tool, the tutor and the certificates are "
               "unlocked for everyone. No payment needed.")

if billing.payments_ready() and billing.is_test_mode():
    st.warning("TEST MODE: Razorpay test keys are in use. No real money is taken. "
               "Switch to live keys after your Razorpay account is activated.")

tab_plans, tab_mine, tab_college, tab_verify, tab_policy = st.tabs(
    ["Plans", "My plan & certificates", "College", "Verify certificate", "Refund & policies"])

# ---------------- Plans ----------------
with tab_plans:
    free_now = billing.free_for_me()
    student, researcher = billing.PLANS["student_year"], billing.PLANS["researcher_year"]

    if st.session_state.get("selected_college_plan"):
        selected = st.session_state["selected_college_plan"]
        st.success(f"Selected college package: **{selected}**")
        st.markdown("#### Institution and billing details")
        st.caption("After payment, ORINNCO verifies the order. The college workspace and admin access are provisioned after admin activation; keep your order reference.")
        with st.form("college_plan_checkout_form", clear_on_submit=False):
            c1, c2 = st.columns(2)
            institution = c1.text_input("College / university name *", max_chars=150)
            buyer = c2.text_input("Billing contact name *", max_chars=100)
            buyer_email = c1.text_input("Billing email *", max_chars=150)
            phone = c2.text_input("Phone number", max_chars=30)
            city = c1.text_input("City and state", max_chars=100)
            if selected == "University":
                students = c2.number_input("Number of student seats * (minimum 300)", min_value=300, max_value=100000, value=300, step=50)
            elif selected == "Campus":
                students = 300
                c2.text_input("Included student seats", value="Up to 300", disabled=True)
            elif selected == "Department":
                students = 100
                c2.text_input("Included student seats", value="Up to 100", disabled=True)
            else:
                students = 50
                c2.text_input("Included student seats", value="Up to 50 · 30 days", disabled=True)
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
                "Send Pilot request" if selected == "Pilot" else "Continue to secure payment",
                type="primary", width="stretch",
                disabled=(selected != "Pilot" and (not billing.payment_option_added() or bool(st.session_state.get("college_checkout_url"))))
            )
        if selected != "Pilot" and not billing.payment_option_added():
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
            elif selected == "Pilot":
                try:
                    billing.save_college_enquiry({
                        "institution": institution.strip(), "contact_name": buyer.strip(), "role": "Pilot plan request",
                        "email": buyer_email.strip(), "phone": phone.strip(), "city": city.strip(),
                        "courses": "", "students": int(students),
                        "message": f"Requested: 30-day free Pilot. Dean/admin: {dean_name.strip()} ({dean_email.strip()}). "
                                   f"Second admin: {second_name.strip()} ({second_email.strip()})",
                    })
                    st.success("Pilot request received. ORINNCO will contact you to arrange the 30-day setup.")
                    st.session_state.pop("selected_college_plan", None)
                except Exception:
                    st.error(f"Your request could not be sent. Please email {billing.support_email()}.")
            else:
                try:
                    url, reference, amount = billing.create_college_checkout({
                        "plan": selected, "students": int(students), "institution_name": institution,
                        "buyer_name": buyer, "buyer_email": buyer_email, "phone": phone, "city": city,
                        "dean_name": dean_name, "dean_email": dean_email, "second_admin_name": second_name,
                        "second_admin_email": second_email,
                        "second_admin_role": "hod" if second_role_label == "HOD" else "lab_instructor",
                    })
                    st.session_state["college_checkout_url"] = url
                    st.session_state["college_checkout_reference"] = reference
                    st.session_state["college_checkout_amount"] = amount
                    st.session_state["college_checkout_plan"] = selected
                except Exception as exc:
                    logging.exception("College checkout creation failed")
                    st.error("We could not create the college payment link. Please check the details and try again.")
                    st.caption(f"Reason: {type(exc).__name__}: {str(exc)[:220]}")
        if st.session_state.get("college_checkout_url"):
            st.success(
                f"Your {st.session_state['college_checkout_plan']} plan checkout is ready · "
                f"₹{st.session_state['college_checkout_amount']:,} · Order {st.session_state['college_checkout_reference']}"
            )
            st.link_button("💳 Pay college plan securely with Razorpay", st.session_state["college_checkout_url"],
                           type="primary", width="stretch")
            st.caption("After payment, Razorpay returns here and ORINNCO verifies the payment before marking the order paid.")

    cards = st.columns(3)
    with cards[0].container(border=True):
        st.subheader("Free")
        st.markdown("### ₹0")
        st.markdown(f"- Literature Search and Research Library\\n- DNA & RNA, Protein Sequence and Amino Acid tools\\n"
                    f"- **{billing.free_lab_credits()} lab credits every month** (1 credit = 1 machine test or 1 hands-on practical)\\n"
                    "- 🧊 3D Microscope, all calculators and quizzes")
        st.caption("Free forever. No card needed.")
    with cards[1].container(border=True):
        st.subheader("Student ⭐")
        st.markdown(f"### ₹{student['price']} / year")
        st.markdown("- Everything in Free\\n- **All 182 lab machines without limits**: tests and hands-on practicals\\n"
                    "- Every 3D lab with the tutor\\n- **Completion certificates (PDF)** with a verify ID")
    with cards[2].container(border=True):
        st.subheader("Researcher / PhD 🔬")
        st.markdown(f"### ₹{researcher['price']} / year")
        st.markdown("- **Everything in ORINNCO**\\n- Everything in Student\\n- Research Project Workspace and BLAST Explorer\\n"
                    "- Protein 3D Structure, Structure Analysis and Active Site tools\\n- Biological Database Explorer")

    st.markdown("---")
    st.subheader("🏫 Choose your college plan")
    st.caption("Select the package that matches your institution. Each plan includes institution-level access and support.")
    college_cols = st.columns(4)
    for col, (college_name, college_price, college_detail) in zip(college_cols, billing.COLLEGE_PLANS):
        with col:
            with st.container(border=True):
                st.markdown(f"### {college_name}")
                st.markdown(f"## {college_price}")
                st.markdown(f"- {college_detail}")
                if st.button("Choose " + college_name, key=f"choose_college_{college_name}", type="primary", width="stretch"):
                    st.session_state["selected_college_plan"] = college_name
                    for key in ("college_checkout_url", "college_checkout_reference", "college_checkout_amount", "college_checkout_plan"):
                        st.session_state.pop(key, None)
                    st.rerun()

    if free_now:
        st.info("🎉 Right now **everything is free for everyone**. Individual plans are currently free during launch. College packages can still be purchased separately when Razorpay checkout is configured.")

    st.markdown("#### Plan prices" if free_now else "#### Choose your plan")
    cols = st.columns(len(billing.PLANS))
    for col, (plan_id, plan) in zip(cols, billing.PLANS.items()):
        with col:
            with st.container(border=True):
                st.markdown(f"**{plan['name']}**")
                st.markdown(f"## ₹{plan['price']}")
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
                        detail = str(exc).replace("\\n", " ").strip()
                        if len(detail) > 350:
                            detail = detail[:350] + "..."
                        st.error("The payment page could not be opened.")
                        st.caption(f"Technical reason: {type(exc).__name__}: {detail or 'No additional error message.'}")
    if st.session_state.get("checkout_url"):
        st.success(f"Your payment page for **{st.session_state['checkout_plan']}** is ready. Pay with UPI, card, "
                   "net banking or a wallet on Razorpay's secure page.")
        st.link_button("💳 Pay now on Razorpay", st.session_state["checkout_url"], type="primary")
        st.caption("After paying, come back here and open **My plan & certificates → Check my payment** "
                   "if your plan does not switch on by itself.")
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
        if billing.payments_ready() and st.button("🔄 Check my payment"):
            try:
                n = billing.check_my_pending_payments()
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
                for r in rows:
                    name = (billing.plan_info(r["plan_id"]) or {}).get("name", r["plan_id"])
                    st.write(f"{str(r['created_at'])[:10]} · {name} · ₹{r['amount_paise'] // 100} · {r['status']}")

        st.divider()
        st.subheader("🎓 Certificate courses")
        st.caption(f"Practise the machines in the Education Hub, then take the final test. "
                   f"Score {int(PASS_MARK * 100)}% or more to get your certificate.")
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
    st.subheader("🏫 ORINNCO for colleges")
    selected_college_plan = st.session_state.get("selected_college_plan")
    if selected_college_plan:
        st.info(f"You selected the **{selected_college_plan}** plan. Share your institution details below and our team will help with activation.")
    st.markdown("Give every student a 3D virtual lab, even where machines are few. Made for **BMLT, nursing, "
                "pharmacy, biotechnology, microbiology and life-science** departments.")
    cols = st.columns(len(billing.COLLEGE_PLANS))
    for col, (name, price, detail) in zip(cols, billing.COLLEGE_PLANS):
        with col:
            with st.container(border=True):
                st.markdown(f"**{name}**")
                st.markdown(f"#### {price}")
                st.caption(detail)
    st.caption("Prices include all taxes. Pilot is a free 30-day request; Department, Campus and University plans are paid securely online through Razorpay.")
    st.info("Open the Plans tab, choose a college package, complete the institution details and continue to secure Razorpay checkout.")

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

**Prices.** All prices are in Indian rupees (INR) and include all applicable taxes. We may change prices
in future; a change never affects a plan you have already paid for.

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
