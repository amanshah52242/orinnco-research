"""Login, account creation, password reset and email-link handling for ORINNCO.

The same forms are used on the home page and in the Login popup in the header.
"""
import streamlit as st

from core.auth import (clean_email, exchange_auth_code, friendly_error, resend_confirmation, restore_session,
                       send_password_reset, sign_in, sign_up, update_password, valid_email, verify_email_link)

LINK_TYPES = {"signup", "email", "recovery", "magiclink", "invite", "email_change"}

AUTH_CSS = """
<style>
.orinnco-auth-note { font-size: 0.85rem; color: #a9b9dd; margin: 4px 0 0 0; }
.st-key-auth_card { max-width: 520px; margin: 0 auto; }
.orinnco-hero { text-align: center; max-width: 860px; margin: 18px auto 22px auto; }
.orinnco-hero .eyebrow { font-size: 12px; letter-spacing: 4px; color: #7dd3fc; font-weight: 700; }
.orinnco-hero h1 { font-size: clamp(30px, 5vw, 48px) !important; line-height: 1.1; margin: 10px 0 8px 0;
    background: linear-gradient(90deg, #e0f2fe, #7dd3fc 45%, #c4b5fd); -webkit-background-clip: text;
    background-clip: text; color: transparent !important; }
.orinnco-hero p { color: #b9c6e4; font-size: 1.05rem; margin: 0 auto; max-width: 640px; }
.orinnco-trust { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; margin: 18px 0 6px 0; }
.orinnco-trust span { padding: 6px 14px; border-radius: 999px; font-size: 0.85rem; color: #e2e8ff;
    border: 1px solid rgba(125,211,252,0.35); background: rgba(15,23,42,0.6); }
.orinnco-features { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px;
    max-width: 980px; margin: 26px auto 8px auto; }
.orinnco-features div { padding: 16px; border-radius: 14px; border: 1px solid #2b3a63;
    background: linear-gradient(135deg, rgba(23,39,71,0.85), rgba(36,28,67,0.85)); }
.orinnco-features b { color: #e0f2fe; display: block; margin-bottom: 4px; }
.orinnco-features small { color: #a9b9dd; }
.orinnco-login-cat { display:flex; justify-content:center; margin: 2px auto 12px; }
.orinnco-login-cat svg { width:112px; height:92px; overflow:visible; filter: drop-shadow(0 8px 18px rgba(56,189,248,.18)); }
.orinnco-cat-pupil { animation: cat-look 4.8s ease-in-out infinite; transform-box:fill-box; transform-origin:center; }
.orinnco-cat-eyelid { animation: cat-blink 5.4s infinite; transform-origin:center; }
@keyframes cat-look { 0%,35%,100% { transform:translate(0,0); } 45%,65% { transform:translate(2px,-1px); } 75%,90% { transform:translate(-1px,0); } }
@keyframes cat-blink { 0%,44%,48%,88%,92%,100% { transform:scaleY(0); } 46%,90% { transform:scaleY(1); } }
.orinnco-cat-caption { text-align:center; color:#9fb4d8; font-size:11px; letter-spacing:1.2px; margin-top:-5px; }
</style>
"""


def handle_auth_links():
    """Finish email links (confirm account, reset password). Call once, early, on every run."""
    params = st.query_params
    token_hash, link_type = params.get("token_hash"), params.get("type")
    code = params.get("code")

    if token_hash and link_type in LINK_TYPES:
        try:
            verify_email_link(token_hash, link_type)
            if link_type == "recovery":
                st.session_state["password_recovery"] = True
            else:
                st.session_state["auth_flash"] = ("success", "✅ Your email is confirmed and you are signed in. Welcome to ORINNCO!")
        except Exception:
            st.session_state["auth_flash"] = ("warning", "This link has expired or was already used. "
                                              "Please sign in, or ask for a new link.")
        st.query_params.clear()
        st.rerun()

    if code:
        is_reset = params.get("reset") == "1"
        try:
            exchange_auth_code(code)
            if is_reset:
                st.session_state["password_recovery"] = True
            else:
                st.session_state["auth_flash"] = ("success", "✅ Your email is confirmed and you are signed in.")
        except Exception:
            # The link was opened in a new tab or browser, so it cannot sign in by itself.
            # Supabase has still confirmed the email when the link was opened.
            if is_reset:
                st.session_state["auth_flash"] = ("warning", "Please open the reset link in the same browser where you asked "
                                                  "for it, or ask for a new link with Forgot password.")
            else:
                st.session_state["auth_flash"] = ("success", "✅ Your email is confirmed. Please sign in with your email "
                                                  "and password.")
        st.query_params.clear()
        st.rerun()


def show_auth_flash():
    flash = st.session_state.pop("auth_flash", None)
    if flash:
        kind, text = flash
        (st.success if kind == "success" else st.warning)(text)


def render_password_recovery():
    """Shown after a password-reset link: lets the user choose a new password."""
    if not st.session_state.get("password_recovery") or not st.session_state.get("sb_user"):
        return
    with st.container(border=True):
        st.subheader("🔑 Choose a new password")
        with st.form("recovery_form"):
            new = st.text_input("New password", type="password")
            confirm = st.text_input("Confirm new password", type="password")
            save = st.form_submit_button("Save new password", type="primary")
        if save:
            problem = password_problem(new, confirm)
            if problem:
                st.warning(problem)
            else:
                try:
                    update_password(new)
                    st.session_state.pop("password_recovery", None)
                    st.session_state["auth_flash"] = ("success", "✅ Your password has been changed.")
                    st.rerun()
                except Exception as exc:
                    st.error(friendly_error(exc, "change the password"))


def password_problem(password, confirm=None):
    if not password:
        return "Please enter a password."
    if len(password) < 8:
        return "Use a password with at least 8 characters."
    if password.isalpha() or password.isdigit():
        return "Mix letters and numbers so your password is harder to guess."
    if confirm is not None and password != confirm:
        return "The two passwords do not match."
    return None


def _resend_box(prefix, email):
    if st.button("📧 Resend confirmation email", key=f"{prefix}_resend"):
        try:
            resend_confirmation(email)
            st.success(f"We sent a new confirmation link to **{clean_email(email)}**. Check your inbox and spam folder.")
        except Exception as exc:
            st.error(friendly_error(exc, "send the email"))



def render_login_cat():
    """Small animated ORINNCO cat mascot above the sign-in form."""
    st.markdown(
        """
        <div class="orinnco-login-cat" aria-label="ORINNCO cat mascot">
          <svg viewBox="0 0 140 112" role="img" aria-hidden="true">
            <defs>
              <linearGradient id="orinncoCatFur" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0" stop-color="#c4b5fd"/><stop offset="1" stop-color="#38bdf8"/>
              </linearGradient>
            </defs>
            <path d="M27 43 L24 12 Q23 5 31 11 L52 28 Q70 20 88 28 L109 11 Q117 5 116 14 L112 47 Q122 61 116 81 Q108 103 70 103 Q32 103 24 81 Q18 61 27 43Z"
                  fill="url(#orinncoCatFur)" stroke="#dbeafe" stroke-width="2"/>
            <path d="M34 31 L31 19 L47 32 M106 31 L110 19 L93 32" fill="#7c3aed" opacity=".55"/>
            <ellipse cx="51" cy="58" rx="10" ry="12" fill="#f8fafc"/>
            <ellipse cx="89" cy="58" rx="10" ry="12" fill="#f8fafc"/>
            <g class="orinnco-cat-pupil"><ellipse cx="53" cy="59" rx="4.5" ry="7" fill="#172554"/><ellipse cx="91" cy="59" rx="4.5" ry="7" fill="#172554"/></g>
            <g class="orinnco-cat-eyelid"><path d="M39 57 Q51 43 63 57 M77 57 Q89 43 101 57" fill="none" stroke="#6d5ca8" stroke-width="5" stroke-linecap="round"/></g>
            <path d="M65 73 Q70 68 75 73 Q70 80 65 73Z" fill="#fb7185"/>
            <path d="M70 79 Q63 87 57 81 M70 79 Q77 87 83 81" fill="none" stroke="#334155" stroke-width="2" stroke-linecap="round"/>
            <path d="M24 73 L8 69 M25 81 L9 84 M116 73 L132 69 M115 81 L131 84" stroke="#e0e7ff" stroke-width="2" stroke-linecap="round"/>
            <circle cx="38" cy="76" r="4" fill="#fda4af" opacity=".7"/><circle cx="102" cy="76" r="4" fill="#fda4af" opacity=".7"/>
          </svg>
        </div>
        <div class="orinnco-cat-caption">YOUR RESEARCH COMPANION IS WATCHING 👀</div>
        """,
        unsafe_allow_html=True,
    )


def render_auth_forms(prefix="auth"):
    """Sign in / Create account / Forgot password tabs. Returns nothing; reruns the app after a login."""
    st.markdown(AUTH_CSS, unsafe_allow_html=True)
    # Links from orinnco.com open the right form at once: ?auth=signup or ?auth=login
    tab_names = ["Sign in", "Create free account", "Forgot password"]
    wanted = {"signup": "Create free account", "login": "Sign in"}.get(str(st.query_params.get("auth", "")).lower())
    try:
        login_tab, signup_tab, reset_tab = st.tabs(tab_names, default=wanted)
    except TypeError:  # older Streamlit without default
        login_tab, signup_tab, reset_tab = st.tabs(tab_names)

    with login_tab:
        render_login_cat()
        with st.form(f"{prefix}_login_form"):
            email = st.text_input("Email address", key=f"{prefix}_login_email", placeholder="you@example.com",
                                  autocomplete="email")
            password = st.text_input("Password", type="password", key=f"{prefix}_login_password",
                                     autocomplete="current-password")
            submitted = st.form_submit_button("Sign in", type="primary", width="stretch")
        if submitted:
            if not email.strip() or not password:
                st.warning("Please enter your email address and password.")
            elif not valid_email(email):
                st.warning("This email address does not look right. Please check it.")
            else:
                try:
                    with st.spinner("Signing you in..."):
                        sign_in(email, password)
                    st.session_state["auth_flash"] = ("success", "👋 Welcome back!")
                    st.rerun()
                except Exception as exc:
                    message = friendly_error(exc)
                    st.session_state[f"{prefix}_unconfirmed"] = "confirm your email" in message.lower()
                    st.error(message)
            if st.session_state.get(f"{prefix}_unconfirmed"):
                _resend_box(prefix, email)

    with signup_tab:
        with st.form(f"{prefix}_signup_form"):
            full_name = st.text_input("Your name *", key=f"{prefix}_signup_name", placeholder="e.g. Priya Sharma",
                                      autocomplete="name", max_chars=60)
            institution = st.text_input("College / institute / university *", key=f"{prefix}_signup_institution",
                                        placeholder="e.g. BRD Medical College, Gorakhpur", max_chars=150,
                                        autocomplete="organization",
                                        help="The place where you study or work. Not studying? Write Self-study.")
            email = st.text_input("Email address", key=f"{prefix}_signup_email", placeholder="you@example.com",
                                  autocomplete="email")
            password = st.text_input("Create password", type="password", key=f"{prefix}_signup_password",
                                     help="At least 8 characters, with letters and numbers.", autocomplete="new-password")
            confirm = st.text_input("Confirm password", type="password", key=f"{prefix}_signup_confirm",
                                    autocomplete="new-password")
            agree = st.checkbox("I agree to the Terms & Conditions and Privacy Policy", key=f"{prefix}_signup_agree")
            submitted = st.form_submit_button("Create free account", type="primary", width="stretch")
        if submitted:
            problem = None
            if len(full_name.strip()) < 2:
                problem = "Please enter your name."
            elif len(institution.strip()) < 2:
                problem = "Please enter your college, institute or university (or Self-study)."
            elif not email.strip():
                problem = "Please enter your email address."
            elif not valid_email(email):
                problem = "This email address does not look right. Please check it."
            else:
                problem = password_problem(password, confirm)
            if not problem and not agree:
                problem = "Please tick the box to agree to the Terms and Privacy Policy."
            if problem:
                st.warning(problem)
            else:
                try:
                    with st.spinner("Creating your account..."):
                        user, session = sign_up(email, password, full_name, institution)
                    if session is not None:
                        st.session_state["auth_flash"] = ("success", "🎉 Your account is ready. Welcome to ORINNCO!")
                        st.rerun()
                    elif user is not None and getattr(user, "identities", None) == []:
                        st.warning("An account with this email already exists. Please sign in, or use Forgot password.")
                    else:
                        st.success(f"📧 Almost done! We sent a confirmation link to **{clean_email(email)}**. "
                                   "Open it, then sign in. Check the spam folder if you don't see it.")
                        st.session_state[f"{prefix}_signup_sent"] = clean_email(email)
                except Exception as exc:
                    st.error(friendly_error(exc, "create the account"))
        if st.session_state.get(f"{prefix}_signup_sent"):
            _resend_box(prefix + "_su", st.session_state[f"{prefix}_signup_sent"])
        st.markdown('<p class="orinnco-auth-note">Free forever plan. No card needed.</p>', unsafe_allow_html=True)

    with reset_tab:
        with st.form(f"{prefix}_reset_form"):
            email = st.text_input("Email address of your account", key=f"{prefix}_reset_email",
                                  placeholder="you@example.com", autocomplete="email")
            submitted = st.form_submit_button("Send reset link", width="stretch")
        if submitted:
            if not valid_email(email):
                st.warning("Please enter the email address you signed up with.")
            else:
                try:
                    send_password_reset(email)
                    st.success("If an account exists for this email, a reset link is on its way. "
                               "Open it in this same browser to choose a new password.")
                except Exception as exc:
                    st.error(friendly_error(exc, "send the reset email"))


def render_landing_hero(tool_count):
    st.markdown(AUTH_CSS, unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="orinnco-hero">
          <div class="eyebrow">ORINNCO RESEARCH · SCIENCE PLATFORM</div>
          <h1>Research Beyond Boundaries.</h1>
          <p>Bioinformatics tools, scientific literature, 3D virtual lab machines and a research
             workspace for students and researchers, in one place.</p>
          <div class="orinnco-trust">
            <span>🧬 {tool_count}+ research tools</span><span>🔬 3D virtual lab</span>
            <span>📚 Europe PMC · PubMed · UniProt · NCBI</span><span>🔒 Your data stays private</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_landing_features():
    st.markdown(
        """
        <div class="orinnco-features">
          <div><b>🧬 DNA, RNA & protein tools</b><small>Analyse sequences, find ORFs, explore 3D protein
            structures and active sites.</small></div>
          <div><b>🔎 BLAST & databases</b><small>Search NCBI BLAST, UniProt, NCBI Gene and Taxonomy
            without leaving the app.</small></div>
          <div><b>📚 Literature search</b><small>Find papers from Europe PMC and PubMed and save them to
            your private library.</small></div>
          <div><b>🔬 3D virtual lab ⭐</b><small>Learn lab machines with a guided tutor and earn
            completion certificates.</small></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_auth_page(tool_count=15):
    """Home page for visitors: a short hero, the login forms and the features. Returns the user when signed in."""
    user = restore_session()
    if user:
        return user

    render_landing_hero(tool_count)
    _, center, _ = st.columns([1, 2, 1])
    with center:
        with st.container(key="auth_card", border=True):
            render_auth_forms("home")
    render_landing_features()

    _, center, _ = st.columns([1, 2, 1])
    with center:
        # ABOUT_FOUNDER_BLOCK
        st.markdown(
            """
            <div style="margin-top:24px;padding:20px 22px;border:1px solid rgba(255,255,255,0.12);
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
