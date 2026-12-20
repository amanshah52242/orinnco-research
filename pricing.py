"""Pricing, payments, certificates and college enquiries (/pricing). Open to everyone,
so Razorpay can send students back here even if they are logged out in that tab."""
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
    except Exception:
        st.warning("We could not confirm the payment right now. Please sign in and press "
                   "**Check my payment** on the My plan tab in a minute.")
        return
    if result in ("paid", "already"):
        st.balloons()
        st.success("🎉 Payment successful. Your **ORINNCO Pro** plan is active.")
        if not user:
            st.info("You can close this tab and go back to the ORINNCO tab, or sign in here with the Login button.")
    elif result == "partially_paid":
        st.warning("Only part of the amount was received. Please contact us.")
    else:
        st.warning(f"Razorpay says this payment is **{result}**. If money was taken, wait a minute and press "
                   "**Check my payment**.")
    st.query_params.clear()


st.title("💎 ORINNCO Plans")
st.caption("Learn lab skills with 3D virtual machines and a tutor. Prices are in Indian rupees and include all taxes.")
handle_razorpay_return()
if billing.free_for_me():
    st.success("🎉 **Free during launch!** Every 3D lab machine, the tutor and the certificates are unlocked "
               "for everyone. No payment needed.")

if billing.payments_ready() and billing.is_test_mode():
    st.warning("TEST MODE: Razorpay test keys are in use. No real money is taken. "
               "Switch to live keys after your Razorpay account is activated.")

tab_plans, tab_mine, tab_college, tab_verify, tab_policy = st.tabs(
    ["Plans", "My plan & certificates", "For colleges", "Verify certificate", "Refund & policies"])

# ---------------- Plans ----------------
with tab_plans:
    free, pro = st.columns(2)
    with free:
        with st.container(border=True):
            st.subheader("Free")
            st.markdown("### ₹0")
            st.markdown("- Research tools, literature search, BLAST\n- Education Hub notes for every field\n"
                        "- All calculators and 2D trainers\n- 🧊 3D Microscope with the tutor\n- Student Learning Hub quizzes")
            st.caption("Free forever. No card needed.")
    with pro:
        with st.container(border=True):
            st.subheader("Pro ⭐")
            if billing.free_for_me():
                st.markdown("### ₹0 during launch")
                st.caption(f"Later from ₹{billing.PLANS['pro_month']['price']}/month. Everyone who joins now gets it free.")
            else:
                st.markdown(f"### from ₹{billing.PLANS['pro_month']['price']}/month")
            st.markdown("- Everything in Free\n- **All 3D lab machines**: centrifuge, spectrophotometer, micropipette, "
                        "autoclave, gel electrophoresis, PCR, ECG, X-ray, and new ones as we add them\n"
                        "- Tutor with voice, hints and sounds\n- **Completion certificates (PDF)** with a verify ID\n"
                        "- Priority email support")

    st.markdown("#### Pro prices after the launch period" if billing.free_for_me() else "#### Choose your Pro plan")
    cols = st.columns(len(billing.PLANS))
    for col, (plan_id, plan) in zip(cols, billing.PLANS.items()):
        with col:
            with st.container(border=True):
                st.markdown(f"**{plan['name']}**")
                st.markdown(f"## ₹{plan['price']}")
                st.caption(plan["note"])
                if billing.free_for_me():
                    st.caption("✅ Free during launch")
                elif not user:
                    st.button("Sign in to buy", key=f"buy_{plan_id}", disabled=True, width="stretch")
                elif not billing.payments_ready():
                    st.button("Coming soon", key=f"buy_{plan_id}", disabled=True, width="stretch")
                elif st.button("Get " + plan["name"], key=f"buy_{plan_id}", type="primary", width="stretch"):
                    try:
                        st.session_state["checkout_url"] = billing.create_checkout(plan_id)
                        st.session_state["checkout_plan"] = plan["name"]
                    except Exception:
                        st.error("The payment page could not be opened. Please try again in a minute.")
    if st.session_state.get("checkout_url"):
        st.success(f"Your payment page for **{st.session_state['checkout_plan']}** is ready. Pay with UPI, card, "
                   "net banking or a wallet on Razorpay's secure page.")
        st.link_button("💳 Pay now on Razorpay", st.session_state["checkout_url"], type="primary")
        st.caption("After paying, come back here and open **My plan & certificates → Check my payment** "
                   "if Pro does not switch on by itself.")
    if not user:
        st.info("Please use the **Login** button at the top to sign in or create a free account"
                + (" to use everything for free." if billing.free_for_me() else " first."))
    elif not billing.payments_ready() and not billing.free_for_me():
        st.caption("Online payment is being set up. Until then, email "
                   f"**{billing.support_email()}** to get Pro.")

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
                    st.success("Payment found. Pro is now active. 🎉")
                    st.rerun()
                else:
                    st.info("No new paid payment found yet. UPI can take a minute, so try again shortly.")
            except Exception:
                st.warning("Could not reach Razorpay right now. Please try again in a minute.")
        rows = billing.my_payments()
        if rows:
            with st.expander("Payment history"):
                for r in rows:
                    name = billing.PLANS.get(r["plan_id"], {}).get("name", r["plan_id"])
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
    st.markdown("Give every student a 3D virtual lab, even where machines are few. Made for **BMLT, nursing, "
                "pharmacy, biotechnology, microbiology and life-science** departments.")
    cols = st.columns(len(billing.COLLEGE_PLANS))
    for col, (name, price, detail) in zip(cols, billing.COLLEGE_PLANS):
        with col:
            with st.container(border=True):
                st.markdown(f"**{name}**")
                st.markdown(f"#### {price}")
                st.caption(detail)
    st.caption("Prices include all taxes. Paid by bank transfer against an invoice.")
    with st.form("college_enquiry", clear_on_submit=True):
        st.markdown("**Book a free demo**")
        c1, c2 = st.columns(2)
        institution = c1.text_input("College / institution name *", max_chars=150)
        contact = c2.text_input("Your name *", max_chars=100)
        role = c1.text_input("Your role (HOD, Principal, Teacher...)", max_chars=80)
        email = c2.text_input("Email *", max_chars=150)
        phone = c1.text_input("Phone", max_chars=20)
        city = c2.text_input("City and state", max_chars=100)
        courses = st.text_input("Courses (e.g. BMLT, B.Sc Nursing)", max_chars=200)
        students = st.number_input("Approximate number of students", min_value=0, max_value=100000, step=10)
        message = st.text_area("Anything else?", max_chars=1500)
        ok = st.form_submit_button("Send enquiry", type="primary")
    if ok:
        if not institution.strip() or not contact.strip() or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
            st.warning("Please fill the college name, your name and a valid email.")
        else:
            try:
                billing.save_college_enquiry({
                    "institution": institution.strip(), "contact_name": contact.strip(), "role": role.strip(),
                    "email": email.strip(), "phone": phone.strip(), "city": city.strip(), "courses": courses.strip(),
                    "students": int(students), "message": message.strip(),
                })
                st.success("Thank you! We will contact you within 2 working days to set up your demo.")
            except Exception:
                st.error(f"Your enquiry could not be sent. Please email us at {billing.support_email()}.")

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
**Last updated:** 17 December 2026

**What you buy.** ORINNCO Pro is a digital subscription. It switches on in your account right after the
payment succeeds. Nothing is shipped. Access lasts for the period of the plan (1 month = 30 days,
6 months = 182 days, 1 year = 365 days) and does **not** renew automatically.

**Prices.** All prices are in Indian rupees (INR) and include all applicable taxes. We may change prices
in future; a change never affects a plan you have already paid for.

**Payments.** Payments are processed securely by Razorpay. We never see or store your card, UPI or bank details.

**Refunds.**
- If you are not happy, email **{mail}** within **7 days** of your first purchase for a full refund.
- If you were charged twice, or paid but Pro did not switch on, we refund or fix it in full.
- Approved refunds go back to the original payment method within **5-7 working days**.
- After 7 days, or for renewals, we do not refund the unused part of a plan.

**Cancellation.** Plans do not auto-renew, so there is nothing to cancel. Your access simply ends on the
expiry date. You keep certificates you have already earned.

**College plans** follow the terms in the invoice or agreement signed with the institution.

**Contact.** {mail}. We reply within 2 working days.
""")
    st.page_link("legal.py", label="⚖️ Privacy Policy, Terms and other policies")
