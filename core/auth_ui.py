import streamlit as st

from core.auth import restore_session, sign_in, sign_out, sign_up, exchange_auth_code


def render_auth_page():
    """Render ORINNCO Research login and account creation UI."""
    confirmation_code = st.query_params.get("code")

    if confirmation_code:
        try:
            exchange_auth_code(confirmation_code)
            st.query_params.clear()
            st.success("Email confirmed. Your account is now signed in.")
            st.rerun()
        except Exception:
            st.query_params.clear()
            st.error("Email confirmation could not be completed. Please try signing in or request a new confirmation email.")

    user = restore_session()

    if user:
        return user

    st.markdown(
        """
        <div style="max-width:760px;margin:35px auto 18px auto;text-align:center;">
            <div style="font-size:13px;letter-spacing:4px;color:#9fc8ff;">
                ORINNCO RESEARCH
            </div>
            <h1 style="font-size:36px;margin-bottom:4px;">Research Beyond Boundaries.</h1>
            <p style="color:#a9b9dd;">Create an account or sign in to access the research workspace.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, center, right = st.columns([1, 2, 1])
    with center:
        login_tab, signup_tab = st.tabs(["Sign in", "Create account"])

        with login_tab:
            with st.form("orinnco_login_form"):
                email = st.text_input("Email address", key="orinnco_login_email")
                password = st.text_input(
                    "Password", type="password", key="orinnco_login_password"
                )
                submitted = st.form_submit_button("Sign in", use_container_width=True)

            if submitted:
                if not email.strip() or not password:
                    st.warning("Enter your email address and password.")
                else:
                    try:
                        sign_in(email, password)
                        st.success("Signed in successfully.")
                        st.rerun()
                    except Exception as exc:
                        st.error("Sign-in failed. Please check your email and password.")

        with signup_tab:
            with st.form("orinnco_signup_form"):
                email = st.text_input("Email address", key="orinnco_signup_email")
                password = st.text_input(
                    "Create password", type="password", key="orinnco_signup_password"
                )
                confirm = st.text_input(
                    "Confirm password", type="password", key="orinnco_signup_confirm"
                )
                submitted = st.form_submit_button("Create account", use_container_width=True)

            if submitted:
                if not email.strip() or not password:
                    st.warning("Enter your email address and choose a password.")
                elif len(password) < 8:
                    st.warning("Use a password with at least 8 characters.")
                elif password != confirm:
                    st.warning("The passwords do not match.")
                else:
                    try:
                        user, session = sign_up(email, password)
                        if session is None:
                            st.success("Account request received. Check your email and confirm your address before signing in.")
                        else:
                            st.success("Account created and signed in.")
                            st.rerun()
                    except Exception as exc:
                        st.error("The account could not be created. Please try again later.")

        # ABOUT_FOUNDER_BLOCK
        st.markdown(
            """
            <div style="margin-top:28px;padding:22px 24px;border:1px solid rgba(255,255,255,0.12);
                        border-radius:12px;background:rgba(125,211,252,0.04);">
                <div style="font-size:12px;letter-spacing:4px;color:#9fc8ff;margin-bottom:10px;">
                    ABOUT THE FOUNDER
                </div>
                <div style="font-size:20px;font-weight:700;margin-bottom:2px;">Aman Shah</div>
                <div style="color:#a9b9dd;font-size:14px;margin-bottom:12px;">
                    Founder &amp; Project Lead, ORINNCO Research
                </div>
                <p style="margin:0;line-height:1.6;">
                    ORINNCO Research was founded by Aman Shah with a vision to build a globally
                    accessible scientific research and bioinformatics ecosystem.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    return None
