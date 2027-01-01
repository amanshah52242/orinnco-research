"""Login, account creation, password reset and email-link handling for ORINNCO.

The same forms are used on the home page and in the Login popup in the header.
"""
import streamlit as st

from core.auth import (clean_email, exchange_auth_code, friendly_error, resend_confirmation, restore_session,
                       send_password_reset, sign_in, sign_up, update_password, valid_email, verify_email_link)

LINK_TYPES = {"signup", "email", "recovery", "magiclink", "invite", "email_change"}

AUTH_CSS = """
<style>
.st-key-home_who button, .st-key-dialog_who button { font-weight: 800 !important; }
.orinnco-admin-head { border-radius: 16px; padding: 16px 18px; margin: 4px 0 10px; text-align: center; color: #fff7e0;
    border: 1px solid rgba(251,191,36,.6); background: linear-gradient(120deg, #3b2506, #1c1a3a 75%); }
.orinnco-admin-head b { display: block; font-size: 1.25rem; color: #fde68a; }
.orinnco-admin-head small { color: #fef3c7; }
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
.orinnco-login-cat { height:104px; display:flex; justify-content:center; align-items:flex-end; margin:0 auto 4px; overflow:hidden; }
.orinnco-login-cat svg { width:150px; height:116px; overflow:visible; transform:translateY(30px); animation:cat-pop-up .95s cubic-bezier(.2,.85,.25,1.2) .12s forwards; filter:drop-shadow(0 8px 18px rgba(56,189,248,.2)); }
@keyframes cat-pop-up { to { transform:translateY(0); } }
.orinnco-cat-pupil { animation:cat-look 3.8s ease-in-out 1.1s infinite; transform-box:fill-box; transform-origin:center; transition:opacity .15s; }
.orinnco-cat-eyes-closed { opacity:0; transition:opacity .15s; }
.orinnco-login-cat.password-mode .orinnco-cat-pupil, [role="tabpanel"]:has(input[autocomplete="current-password"]:focus) .orinnco-cat-pupil { opacity:0; }
.orinnco-login-cat.password-mode .orinnco-cat-eyes-closed, [role="tabpanel"]:has(input[autocomplete="current-password"]:focus) .orinnco-cat-eyes-closed { opacity:1; }
.orinnco-cat-smile { opacity:0; transition:opacity .18s; }
.orinnco-login-cat.password-mode .orinnco-cat-smile, [role="tabpanel"]:has(input[autocomplete="current-password"]:focus) .orinnco-cat-smile { opacity:1; }
.orinnco-cat-mouth-neutral { transition:opacity .18s; }
.orinnco-login-cat.password-mode .orinnco-cat-mouth-neutral, [role="tabpanel"]:has(input[autocomplete="current-password"]:focus) .orinnco-cat-mouth-neutral { opacity:0; }
@keyframes cat-look { 0%,25%,100% { transform:translate(0,0); } 38%,58% { transform:translate(3px,-1px); } 72%,88% { transform:translate(-2px,1px); } }
.orinnco-cat-caption { text-align:center; color:#9fb4d8; font-size:10px; letter-spacing:1.1px; margin:0 0 8px; }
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


def render_login_cat(password_mode=False):
    """Animated cat rises up, holds the login-card edge, and reacts to password entry."""
    mode = " password-mode" if password_mode else ""
    st.markdown(
        f"""
        <div class="orinnco-login-cat{mode}" aria-label="ORINNCO cat mascot">
          <svg viewBox="0 0 160 120" role="img" aria-hidden="true">
            <defs>
              <linearGradient id="orinncoCatFur" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0" stop-color="#c4b5fd"/><stop offset="1" stop-color="#38bdf8"/>
              </linearGradient>
            </defs>
            <!-- Head rises from below; paws curl over the card edge as if holding it. -->
            <path d="M30 57 L25 20 Q24 10 34 17 L57 35 Q80 25 103 35 L126 17 Q136 10 135 21 L130 58 Q142 73 134 96 Q124 117 80 117 Q36 117 26 96 Q18 74 30 57Z"
                  fill="url(#orinncoCatFur)" stroke="#dbeafe" stroke-width="2"/>
            <path d="M36 39 L33 25 L51 41 M124 39 L128 25 L109 41" fill="#8b5cf6" opacity=".62"/>
            <ellipse cx="58" cy="70" rx="11" ry="13" fill="#f8fafc"/>
            <ellipse cx="102" cy="70" rx="11" ry="13" fill="#f8fafc"/>
            <g class="orinnco-cat-pupil"><ellipse cx="61" cy="71" rx="4.7" ry="7.5" fill="#172554"/><ellipse cx="105" cy="71" rx="4.7" ry="7.5" fill="#172554"/></g>
            <g class="orinnco-cat-eyes-closed" fill="none" stroke="#334155" stroke-width="3.2" stroke-linecap="round">
              <path d="M47 70 Q58 78 69 70 M91 70 Q102 78 113 70"/>
            </g>
            <path d="M74 87 Q80 81 86 87 Q80 94 74 87Z" fill="#fb7185"/>
            <path class="orinnco-cat-mouth-neutral" d="M80 94 Q73 101 67 95 M80 94 Q87 101 93 95" fill="none" stroke="#334155" stroke-width="2.2" stroke-linecap="round"/>
            <path class="orinnco-cat-smile" d="M67 94 Q80 109 93 94" fill="none" stroke="#334155" stroke-width="3" stroke-linecap="round"/>
            <circle cx="43" cy="88" r="5" fill="#fda4af" opacity=".72"/><circle cx="117" cy="88" r="5" fill="#fda4af" opacity=".72"/>
            <!-- little paws gripping the lower edge -->
            <path d="M34 99 Q20 93 18 105 Q17 115 31 115 Q42 115 48 108 L55 104
                     M126 99 Q140 93 142 105 Q143 115 129 115 Q118 115 112 108 L105 104"
                  fill="url(#orinncoCatFur)" stroke="#dbeafe" stroke-width="2.5" stroke-linecap="round"/>
            <path d="M26 108 Q31 112 37 108 M134 108 Q129 112 123 108" fill="none" stroke="#64748b" stroke-width="1.5" stroke-linecap="round"/>
          </svg>
        </div>
        <div class="orinnco-cat-caption">{"SHH… YOUR SECRET IS SAFE WITH ME 🔒" if password_mode else "HELLO THERE! 👀"}</div>
        """,
        unsafe_allow_html=True,
    )


STUDENT, INSTITUTION = "🎓 Student / Researcher", "🏛️ Institution admin"
NOT_ADMIN = ("This sign-in is only for the admins of an institution (Dean, HOD or lab instructor). "
             f"Students: please choose **{STUDENT}** above. Admins: use the email that is written in your ORINNCO agreement.")


def _sign_in(prefix, email, password, keep, admin=False):
    """Check the fields, sign in and restart the app. admin=True lets only the admins of an institution in."""
    if not email.strip() or not password:
        st.warning("Please enter your email address and password.")
        return
    if not valid_email(email):
        st.warning("This email address does not look right. Please check it.")
        return
    try:
        with st.spinner("Signing you in..."):
            signed_in = sign_in(email, password)
            if admin:
                from core import college as C, landing
                from core.auth import sign_out
                from core.college_ui import role
                C.my_membership(force=True)
                if role() not in ("admin", "owner"):   # a student, or a person without an institution
                    try:
                        sign_out()
                    except Exception:   # the session of this page is cleared anyway
                        pass
                    st.warning(NOT_ADMIN)
                    return
                st.session_state[landing.FORCE] = True
            from core import remember
            if not (keep and remember.remember(signed_in["id"])):
                remember.forget()  # else a refresh would open the account remembered here before
        _complete_pending_college_join()
        if not st.session_state.get("auth_flash"):
            st.session_state["auth_flash"] = ("success", "👋 Welcome back!")
    except Exception as exc:
        message = friendly_error(exc)
        st.session_state[f"{prefix}_unconfirmed"] = "confirm your email" in message.lower()
        st.error(message)
        return
    st.rerun()


def _reset_form(prefix):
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


def _render_institution_login(prefix):
    st.markdown('<div class="orinnco-admin-head"><b>🏛️ Institution Admin Login</b>'
                '<small>For the Dean, HOD and lab instructors. Opens your College Dashboard.</small></div>', unsafe_allow_html=True)
    with st.form(f"{prefix}_admin_form", border=False):
        email = st.text_input("Official admin email", key=f"{prefix}_admin_email", placeholder="dean@college.edu", autocomplete="email")
        password = st.text_input("Password", type="password", key=f"{prefix}_admin_password", autocomplete="current-password")
        keep = st.checkbox("Keep me logged in on this device", value=True, key=f"{prefix}_admin_keep",
                           help="Untick this on a shared or office computer.")
        submitted = st.form_submit_button("🏛️ Open College Dashboard", key=f"{prefix}_admin_submit", type="primary", width="stretch")
    if submitted:
        _sign_in(prefix, email, password, keep, admin=True)
    if st.session_state.get(f"{prefix}_unconfirmed"):
        _resend_box(prefix, email)
    with st.expander("First time here, or forgot your password?"):
        st.markdown(f"**First time:** choose **{STUDENT}** above, press **Create free account** and use the admin email from your "
                    "ORINNCO agreement. Then sign in here.")
        st.markdown("**Forgot password:**")
        _reset_form(f"{prefix}_admin")
    if st.button("🏛️ New institution? See prices and apply", key=f"{prefix}_admin_apply", width="stretch"):
        st.switch_page("institutional.py")


def _complete_pending_college_join():
    """Link a newly registered student to their college after account confirmation/sign-in."""
    pending = st.session_state.get("pending_college_join")
    if not pending or not st.session_state.get("sb_user"):
        return
    try:
        from core import college as C
        college = C.join_with_code(pending.get("code", ""), pending.get("roll_no", ""))
        from core import landing
        landing.again()
        st.session_state["auth_flash"] = ("success", f"🎓 You joined {college['name']}. This is your Student Dashboard.")
        st.session_state.pop("pending_college_join", None)
    except Exception as exc:
        st.session_state["auth_flash"] = (
            "warning", f"Your ORINNCO account is ready, but college joining could not be completed: {exc} "
                       "Ask your teacher for the joining link and open it while you are signed in."
        )
        st.session_state.pop("pending_college_join", None)


def render_auth_forms(prefix="auth"):
    """Sign in / Create account / Forgot password tabs. Returns nothing; reruns the app after a login."""
    st.markdown(AUTH_CSS, unsafe_allow_html=True)
    who_key = f"{prefix}_who"
    if who_key not in st.session_state:   # orinnco.com/college-login opens ?auth=admin
        st.session_state[who_key] = INSTITUTION if str(st.query_params.get("auth", "")).lower() == "admin" else STUDENT
    who = st.segmented_control("Who is signing in?", [STUDENT, INSTITUTION], key=who_key, label_visibility="collapsed", width="stretch")
    if who == INSTITUTION:
        _render_institution_login(prefix)
        return
    # Links from orinnco.com open the right form at once: ?auth=signup or ?auth=login
    tab_names = ["Sign in", "Create free account", "Forgot password", "Join your college"]
    wanted = {"signup": "Create free account", "login": "Sign in", "join": "Join your college"}.get(str(st.query_params.get("auth", "")).lower())
    try:
        login_tab, signup_tab, reset_tab, join_tab = st.tabs(tab_names, default=wanted)
    except TypeError:  # older Streamlit without default
        login_tab, signup_tab, reset_tab, join_tab = st.tabs(tab_names)

    with login_tab:
        render_login_cat(password_mode=bool(st.session_state.get(f"{prefix}_login_password", "")))
        # A form sends both fields together. Without it a password followed by the Tab key never reached the server.
        with st.form(f"{prefix}_login_form", border=False):
            email = st.text_input("Email address", key=f"{prefix}_login_email", placeholder="you@example.com",
                                  autocomplete="email")
            password = st.text_input("Password", type="password", key=f"{prefix}_login_password",
                                     autocomplete="current-password")
            keep = st.checkbox("Keep me logged in on this device", value=True, key=f"{prefix}_login_keep",
                               help="Untick this on a shared, college or cyber cafe computer.")
            submitted = st.form_submit_button("Sign in", key=f"{prefix}_login_submit", type="primary", width="stretch")
        if submitted:
            _sign_in(prefix, email, password, keep)
            if st.session_state.get(f"{prefix}_unconfirmed"):
                _resend_box(prefix, email)

    with signup_tab:
        with st.form(f"{prefix}_signup_form"):
            full_name = st.text_input("Your name *", key=f"{prefix}_signup_name", placeholder="e.g. Priya Sharma",
                                      autocomplete="name", max_chars=60)
            email = st.text_input("Email address", key=f"{prefix}_signup_email", placeholder="you@example.com",
                                  autocomplete="email")
            password = st.text_input("Create password", type="password", key=f"{prefix}_signup_password",
                                     help="At least 8 characters, with letters and numbers.", autocomplete="new-password")
            confirm = st.text_input("Confirm password", type="password", key=f"{prefix}_signup_confirm",
                                    autocomplete="new-password")
            st.caption("Joining a college? Fill in the **Join your college** tab first.")
            agree = st.checkbox("I agree to the Terms & Conditions and Privacy Policy", key=f"{prefix}_signup_agree")
            submitted = st.form_submit_button("Create free account", type="primary", width="stretch")
        if submitted:
            problem = None
            if len(full_name.strip()) < 2:
                problem = "Please enter your name."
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
                        user, session = sign_up(email, password, full_name)
                    if session is not None:
                        _complete_pending_college_join()
                        if not st.session_state.get("auth_flash"):
                            st.session_state["auth_flash"] = ("success", "🎉 Your account is ready. Welcome to ORINNCO!")
                        st.rerun()
                    elif user is not None and getattr(user, "identities", None) == []:
                        st.session_state.pop("pending_college_join", None)
                        st.warning("An account with this email already exists. Please sign in, or use Forgot password.")
                    else:
                        # "Confirm email" is on in Supabase: it proves that the address really belongs to this person.
                        st.success(f"📧 Almost done! We sent a confirmation link to **{clean_email(email)}**. "
                                   "Open it, then sign in. Check the spam folder if you don't see it.")
                        st.session_state[f"{prefix}_signup_sent"] = clean_email(email)
                except Exception as exc:
                    st.error(friendly_error(exc, "create the account"))
        if st.session_state.get(f"{prefix}_signup_sent"):
            _resend_box(prefix + "_su", st.session_state[f"{prefix}_signup_sent"])
        st.markdown('<p class="orinnco-auth-note">Free forever plan. No card needed.</p>', unsafe_allow_html=True)

    with join_tab:
        st.subheader("🎓 Join your college")
        st.caption("Connect your ORINNCO account to your college using the joining details shared by your institution.")
        # Shown only before signing in: the code waits here and is used right after the login or the new account.
        with st.form(f"{prefix}_college_join_form"):
            college_code = st.text_input("College joining code", key=f"{prefix}_college_join_code",
                                         value=(st.query_params.get("join") or "")[:12],
                                         placeholder="Enter the code shared by your college", max_chars=12)
            roll_no = st.text_input("College roll number", key=f"{prefix}_college_join_roll",
                                    placeholder="e.g. 21BMLT045", max_chars=40)
            join_submitted = st.form_submit_button("Save and continue", type="primary", width="stretch")
        if join_submitted:
            if not college_code.strip() or not roll_no.strip():
                st.warning("Please enter both your college joining code and roll number.")
            else:
                st.session_state["pending_college_join"] = {"code": college_code.strip(), "roll_no": roll_no.strip()}
        if st.session_state.get("pending_college_join"):
            st.success("Saved. Now press **Sign in** or **Create free account** above, in this same tab. "
                       "You then join your college and your Student Dashboard opens.")
        st.divider()
        st.markdown("**🏫 College / Institution portal**")
        st.write("Colleges and institutions can explore ORINNCO's institutional workspace, manage student access and use academic features through a Premium institutional plan.")
        st.caption("The college dashboard becomes active after the institution's Premium plan is purchased.")
        if st.button("🏛️ See prices and apply", key=f"{prefix}_institutional", width="stretch"):
            st.switch_page("institutional.py")

    with reset_tab:
        _reset_form(prefix)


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
