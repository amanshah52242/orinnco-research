import re

import streamlit as st

from core import billing


COLLEGE_ENQUIRY_CSS = """
<style>
.st-key-orinnco_college_enquiry_fab {
    position: fixed;
    right: 28px;
    bottom: 86px;
    width: auto;
    z-index: 999987;
}
.st-key-orinnco_college_enquiry_fab button {
    border-radius: 999px;
    padding: 12px 20px;
    font-weight: 750;
    color: #fff;
    background: linear-gradient(100deg, #0e7490, #6d28d9);
    border: 1px solid rgba(125, 211, 252, .55);
    box-shadow: 0 6px 20px rgba(0, 0, 0, .35);
}
@media (max-width: 600px) {
    .st-key-orinnco_college_enquiry_fab { right: 12px; bottom: 82px; }
    .st-key-orinnco_college_enquiry_fab button { padding: 10px 14px; font-size: 12px; }
}
</style>
"""


@st.dialog("🏫 College Premium Enquiry", width="large")
def college_enquiry_dialog():
    user = st.session_state.get("sb_user") or {}
    st.markdown("### Let's discuss ORINNCO for your institution")
    st.caption(
        "Ask about College Premium plans, student seats, onboarding, dashboard access, "
        "assignments, submissions, administrator roles and payment."
    )

    with st.form("college_enquiry_popup_form", clear_on_submit=True):
        institution = st.text_input("College / Institution name *", placeholder="Enter institution name")
        contact_name = st.text_input(
            "Your name *", value=user.get("full_name") or user.get("name") or ""
        )
        c1, c2 = st.columns(2)
        email = c1.text_input("Email address *", value=user.get("email") or "")
        phone = c2.text_input("Phone / WhatsApp", placeholder="Optional")
        c3, c4 = st.columns(2)
        role = c3.selectbox(
            "Your role",
            ["College management", "Dean / Principal", "HOD / Faculty", "IT administrator", "Student", "Other"],
        )
        city = c4.text_input("City", placeholder="City")
        c5, c6 = st.columns(2)
        students = c5.number_input("Approx. number of students", min_value=1, max_value=100000, value=100, step=10)
        courses = c6.text_input("Courses / departments", placeholder="e.g. Biochemistry, Biotechnology")
        topic = st.selectbox(
            "What would you like to discuss?",
            [
                "College Premium plans & pricing",
                "Student seats and pricing",
                "Dashboard demo and features",
                "Student onboarding and account setup",
                "Assignments, submissions and activity tracking",
                "Payment, invoice and activation",
                "Custom institutional requirements",
                "General enquiry",
            ],
        )
        message = st.text_area(
            "Your question or message *",
            placeholder="Tell us what you would like to know about College Premium...",
            height=105,
        )
        submitted = st.form_submit_button("Send College Enquiry", type="primary", use_container_width=True)

    if submitted:
        clean_email = email.strip()
        if len(institution.strip()) < 2 or len(contact_name.strip()) < 2:
            st.warning("Please enter your institution name and your name.")
        elif not re.fullmatch(r"[^@\\s]+@[^@\\s]+\\.[^@\\s]+", clean_email):
            st.warning("Please enter a valid email address.")
        elif len(message.strip()) < 5:
            st.warning("Please add a short message so our team can assist you.")
        else:
            try:
                billing.save_college_enquiry({
                    "institution": institution.strip(),
                    "contact_name": contact_name.strip(),
                    "role": role,
                    "email": clean_email,
                    "phone": phone.strip(),
                    "city": city.strip(),
                    "courses": courses.strip(),
                    "students": int(students),
                    "message": f"Topic: {topic}. {message.strip()}",
                })
                st.success("Your enquiry has been sent to ORINNCO. Our team will contact you using the details provided.")
            except Exception:
                st.error(f"Your enquiry could not be sent right now. Please try again or email {billing.support_email()}.")


def render_college_enquiry_button():
    """Floating College Enquiry action, available to visitors and signed-in users."""
    st.markdown(COLLEGE_ENQUIRY_CSS, unsafe_allow_html=True)
    with st.container(key="orinnco_college_enquiry_fab"):
        if st.button("🏫 College Enquiry", key="open_college_enquiry_popup", type="primary"):
            college_enquiry_dialog()
