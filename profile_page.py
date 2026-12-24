"""👤 My Profile (/profile): account details, subscription controls, security, privacy and activity."""
import datetime as dt
import html
import json

import streamlit as st

from core import billing
from core.auth import (friendly_error, get_authenticated_supabase_client, get_current_profile, sign_in,
                       sign_out_everywhere, update_full_name, update_institution, update_researcher_profile,
                       update_password, delete_my_account)
from core.auth_ui import password_problem
from core.profile_store import get_avatar_url, remove_avatar, upload_avatar

MAX_PHOTO_MB = 2
SECTIONS = ["Overview", "Subscription", "Security", "Privacy & data", "Activity"]
SECTION_ICONS = {"Overview": "👤", "Subscription": "💳", "Security": "🔒", "Privacy & data": "📦", "Activity": "🕘"}

st.markdown("""
<style>
.orinnco-avatar { width: 112px; height: 112px; border-radius: 50%; object-fit: cover; border: 3px solid #7dd3fc;
    display: flex; align-items: center; justify-content: center; font-size: 48px; font-weight: 800; color: #fff;
    background: linear-gradient(135deg, #1769aa, #7045b5); }
.orinnco-plan-hero { border-radius: 16px; padding: 18px 20px; margin: 6px 0 14px 0;
    background: linear-gradient(135deg, rgba(245,158,11,0.18), rgba(167,139,250,0.16));
    border: 1px solid rgba(245,158,11,0.4); }
.orinnco-plan-hero .k { font-size: 12px; letter-spacing: 3px; color: #fcd34d; font-weight: 700; }
.orinnco-plan-hero .v { font-size: 26px; font-weight: 800; color: #fff7ed; margin: 2px 0; }
.orinnco-plan-hero small { color: #e2e8ff; }
@media (max-width: 760px) { .orinnco-avatar { width: 84px; height: 84px; font-size: 36px; } }
</style>
""", unsafe_allow_html=True)

user = st.session_state.get("sb_user")
if not user:
    st.title("👤 My Profile")
    st.info("Please log in (top right) to see your profile.")
    st.stop()

try:
    profile = get_current_profile() or {}
except Exception:
    profile = {}

email = user.get("email", "")
name = user.get("full_name") or profile.get("full_name") or email.split("@")[0]
avatar_url = get_avatar_url()

# ---------- Header ----------
photo_col, info_col = st.columns([1, 5], vertical_alignment="center")
with photo_col:
    if avatar_url:
        st.markdown(f'<img class="orinnco-avatar" src="{html.escape(avatar_url, quote=True)}">', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="orinnco-avatar">{html.escape((name[:1] or "?").upper())}</div>', unsafe_allow_html=True)
with info_col:
    st.title(name)
    st.caption(f"{email} · ⭐ {billing.plan_label()}")

# Restore the selected profile tab from the URL after browser Back/Forward.
_route = st.query_params.get("orinnco", "")
if _route.startswith("profile|"):
    _url_section = _route.split("|", 1)[1]
    if _url_section in SECTIONS:
        st.session_state["profile_section"] = _url_section

if st.session_state.get("profile_section") not in SECTIONS:
    st.session_state["profile_section"] = "Overview"


def _profile_section_changed():
    selected = st.session_state.get("profile_section", "Overview")
    if selected in SECTIONS:
        st.query_params["orinnco"] = f"profile|{selected}"


section = st.segmented_control("Section", SECTIONS, key="profile_section", label_visibility="collapsed",
                               format_func=lambda s: f"{SECTION_ICONS[s]} {s}",
                               on_change=_profile_section_changed) or "Overview"
st.divider()


def _date(value):
    t = billing._parse_time(value) if value else None
    return t.astimezone(billing.IST).strftime("%d %b %Y") if t else "-"


# ---------- Overview ----------
if section == "Overview":
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Your details")
        with st.form("profile_name"):
            new_name = st.text_input("Display name", value=name, max_chars=60)
            old_inst = user.get("institution") or ""
            new_inst = st.text_input("College / institute / university", value=old_inst, max_chars=150,
                                     placeholder="e.g. BRD Medical College, Gorakhpur", help="Not studying? Write Self-study.")
            st.text_input("Email", value=email, disabled=True, help="Your login email cannot be changed here.")
            if st.form_submit_button("Save details", type="primary"):
                if len(new_name.strip()) < 2:
                    st.warning("Please enter your name.")
                elif len(new_inst.strip()) < 2:
                    st.warning("Please enter your college, institute or university (or Self-study).")
                else:
                    try:
                        if new_inst.strip() != old_inst:
                            update_institution(new_inst)
                        update_full_name(new_name)
                        st.success("Saved.")
                        st.rerun()
                    except Exception as exc:
                        st.error(friendly_error(exc, "save your details"))
    with right:
        st.subheader("Profile photo")
        uploaded = st.file_uploader(f"PNG, JPG or WEBP, up to {MAX_PHOTO_MB} MB", type=["png", "jpg", "jpeg", "webp"])
        c1, c2 = st.columns(2)
        if c1.button("Save photo", type="primary", disabled=uploaded is None, width="stretch"):
            data = uploaded.getvalue()
            if len(data) > MAX_PHOTO_MB * 1024 * 1024:
                st.warning(f"Please choose a photo smaller than {MAX_PHOTO_MB} MB.")
            else:
                try:
                    upload_avatar(data, uploaded.type or "image/png")
                    st.success("Photo saved.")
                    st.rerun()
                except Exception:
                    st.error("The photo could not be saved right now. Please try again later.")
        if avatar_url and c2.button("Remove photo", width="stretch"):
            try:
                remove_avatar()
                st.rerun()
            except Exception:
                st.error("The photo could not be removed right now. Please try again later.")

    st.divider()
    st.subheader("🔬 Researcher portfolio")
    st.caption("Build a professional research profile. These optional details are private to your ORINNCO account unless you choose to share them.")
    with st.form("researcher_portfolio_form"):
        bio = st.text_area("About your research", value=user.get("research_bio", ""),
                           placeholder="Briefly describe your research interests, goals or current work...", max_chars=1000, height=90)
        interests = st.text_input("Research interests", value=user.get("research_interests", ""),
                                  placeholder="e.g. Biochemistry, Cellulase, Molecular Biology", max_chars=500)
        skills = st.text_input("Research skills", value=user.get("research_skills", ""),
                               placeholder="e.g. Gel electrophoresis, BLAST, Literature review", max_chars=500)
        p1, p2 = st.columns(2)
        orcid = p1.text_input("ORCID iD (optional)", value=user.get("orcid", ""), placeholder="0000-0000-0000-0000", max_chars=40)
        portfolio_url = p2.text_input("Portfolio / lab website (optional)", value=user.get("portfolio_url", ""),
                                      placeholder="https://...", max_chars=250)
        save_portfolio = st.form_submit_button("Save researcher profile", type="primary")
    if save_portfolio:
        if portfolio_url and not portfolio_url.startswith(("https://", "http://")):
            st.warning("Portfolio link must start with https:// or http://.")
        else:
            try:
                update_researcher_profile(bio, interests, skills, orcid, portfolio_url)
                st.success("Your researcher profile has been saved privately.")
                st.rerun()
            except Exception as exc:
                st.error(friendly_error(exc, "save your researcher profile"))

    @st.dialog("🎟️ Monthly lab credit usage")
    def show_credit_usage():
        total = billing.free_lab_credits()
        used = billing._credits_used()
        unlimited = billing._is_admin_user() or billing.has_paid_plan()
        st.caption("Credits are counted for machine tests and hands-on practicals. The monthly balance refreshes on the 1st.")
        if used is None:
            st.info("Your credit activity could not be loaded right now. Please try again shortly.")
        else:
            remaining = max(0, total - used)
            c1, c2, c3 = st.columns(3)
            c1.metric("Credits used", used)
            c2.metric("Monthly allowance", "Unlimited" if unlimited else total)
            c3.metric("Credits remaining", "Unlimited" if unlimited else remaining)
            if not unlimited:
                st.progress(min(1.0, used / total) if total else 1.0,
                            text=f"{used} of {total} monthly credits used")
                if remaining == 0:
                    st.warning("You have used all your monthly free lab credits. Your balance refreshes on the 1st.")
            else:
                st.success("Your account has unlimited lab credits.")
        st.caption("1 credit = 1 machine test or 1 hands-on practical. Other research tools do not use these lab credits.")

    st.subheader("Quick links")
    q = st.columns(4)
    q[0].button("💳 Manage subscription", width="stretch",
                on_click=lambda: st.session_state.update(profile_section="Subscription"))
    if q[1].button("🎓 My certificates", width="stretch"):
        st.switch_page("pricing.py")
    if q[2].button("🧰 All tools", width="stretch"):
        st.session_state["home_section"] = "Dashboard"
        st.switch_page("home.py")
    if q[3].button("🎟️ Credit usage", width="stretch"):
        show_credit_usage()

# ---------- Subscription ----------
elif section == "Subscription":
    row = billing.get_subscription(force=True)
    paid = billing.has_paid_plan(row)
    left = billing.days_left()
    if paid:
        end = billing.plan_end()
        lifetime = end and end.year > dt.datetime.now().year + 50
        detail = "Lifetime access" if lifetime else f"Valid until {_date(row.get('current_period_end'))} · {left} days left"
        source = {"admin_gift": "🎁 Given free by ORINNCO", "payment": "💳 Paid", "college": "🏫 College plan"}.get(
            row.get("source") or "", "")
    elif billing.free_for_me():
        detail, source = "Everything is free for everyone until paid plans start.", "🎉 Free launch"
    else:
        detail, source = "Basic tools are free, with monthly lab credits. Upgrade to the Student or Researcher plan for more.", ""
    st.markdown(f'<div class="orinnco-plan-hero"><div class="k">CURRENT PLAN</div>'
                f'<div class="v">{html.escape(billing.plan_name())}</div>'
                f'<small>{html.escape(detail)}{" · " + html.escape(source) if source else ""}</small></div>',
                unsafe_allow_html=True)
    if paid and left is not None and not lifetime:
        total = 365 if left > 182 else (182 if left > 30 else 30)
        st.progress(min(1.0, left / total), text=f"{left} days left in this plan")
        if left <= 7:
            st.warning("Your plan ends soon. Renew now so you don't lose access to your plan's tools.")

    st.subheader("What you can do")
    a, b, c = st.columns(3)
    with a:
        with st.container(border=True):
            st.markdown("**⭐ Upgrade or renew**")
            st.caption("Student and Researcher / PhD plans last 1 year. Renewing early adds the days on top of your current plan.")
            if st.button("See plans", key="sub_plans", type="primary", width="stretch"):
                st.switch_page("pricing.py")
    with b:
        with st.container(border=True):
            st.markdown("**🔄 Paid but not active?**")
            st.caption("UPI can take a minute. Check again for any payment that is still pending.")
            if st.button("Check my payment", key="sub_check", width="stretch", disabled=not billing.payment_option_added()):
                try:
                    n = billing.check_my_pending_payments(limit=10)
                    billing.get_subscription(force=True)
                    if n:
                        st.success("Payment found. Your plan is now active. 🎉")
                        st.rerun()
                    else:
                        st.info("No new paid payment found yet.")
                except Exception:
                    st.warning("Could not reach the payment service right now. Please try again in a minute.")
    with c:
        with st.container(border=True):
            st.markdown("**✋ Cancel / auto-renew**")
            st.caption("ORINNCO plans never renew by themselves, so there is nothing to cancel. "
                       "Your plan simply ends on its last day and you are never charged again.")

    st.subheader("Payment history")
    pays = billing.my_payments()
    if not pays:
        st.caption("No payments yet.")
    for i, p in enumerate(pays):
        plan = billing.PLANS.get(p["plan_id"], {}).get("name", p["plan_id"])
        with st.container(border=True):
            cols = st.columns([3, 2, 2, 2], vertical_alignment="center")
            cols[0].markdown(f"**{html.escape(str(plan))}**")
            cols[1].write(f"₹{p['amount_paise'] // 100}")
            cols[2].write({"paid": "✅ Paid", "created": "⏳ Not paid", "refunded": "↩️ Refunded"}.get(p["status"], p["status"]))
            if p["status"] == "paid":
                try:
                    from core.invoices import payment_invoice_pdf
                    pdf = payment_invoice_pdf(p, name, billing.app_url(), institution=user.get("institution") or "")
                    rid = str(p.get("id") or i).replace("-", "").upper()[-10:]
                    cols[3].download_button("⬇️ Receipt (PDF)", pdf, file_name=f"ORINNCO_Receipt_{rid}.pdf",
                                            mime="application/pdf", key=f"rcpt_{i}")
                except Exception:
                    cols[3].caption(f"Receipt: email {billing.support_email()}")
            else:
                cols[3].caption(_date(p.get("created_at")))

    st.subheader("Help with billing")
    st.markdown(f"For a refund or any payment problem, email **{billing.support_email()}** from your login email. "
                "See the refund rules on the Plans page.")
    st.link_button("📧 Email billing support", f"mailto:{billing.support_email()}?subject=ORINNCO%20billing%20help")

# ---------- Security ----------
elif section == "Security":
    st.subheader("Change password")
    with st.form("change_password", clear_on_submit=True):
        current = st.text_input("Current password", type="password", autocomplete="current-password")
        new = st.text_input("New password", type="password", autocomplete="new-password")
        confirm = st.text_input("Confirm new password", type="password", autocomplete="new-password")
        change = st.form_submit_button("Change password", type="primary")
    if change:
        problem = "Please enter your current password." if not current else password_problem(new, confirm)
        if not problem and new == current:
            problem = "The new password must be different from the current one."
        if problem:
            st.warning(problem)
        else:
            try:
                sign_in(email, current)  # checks the current password
            except Exception:
                st.error("Your current password is not correct.")
            else:
                try:
                    update_password(new)
                    st.success("Your password has been changed.")
                except Exception as exc:
                    st.error(friendly_error(exc, "change the password"))

    st.subheader("Sessions")
    st.caption("Lost your phone or used a shared computer? Sign out from every device where you are logged in.")
    if st.button("🚪 Sign out of all devices"):
        try:
            sign_out_everywhere()
        finally:
            st.switch_page("home.py")

# ---------- Privacy & data ----------
elif section == "Privacy & data":
    st.subheader("Download my data")
    st.caption("Download a readable, ORINNCO-branded copy of the information saved in your account.")
    st.info("Your export contains only your account information and your own saved records. Internal database IDs, user IDs, payment-provider links, API details and ORINNCO system data are excluded.")

    if st.button("Prepare my data", type="primary"):
        try:
            client = get_authenticated_supabase_client()
            # Export only user-facing fields. Never include internal IDs, user_id,
            # payment URLs, Razorpay references, credentials or application metadata.
            field_labels = {
                "research_projects": {
                    "project_name": "Project", "research_field": "Research field",
                    "status": "Status", "description": "Description",
                    "created_at": "Created", "updated_at": "Last updated",
                },
                "research_notes": {
                    "title": "Title", "content": "Note", "note": "Note",
                    "created_at": "Created", "updated_at": "Last updated",
                },
                "research_papers": {
                    "title": "Title", "authors": "Authors", "journal": "Journal",
                    "publication_year": "Year", "year": "Year", "doi": "DOI",
                    "abstract": "Abstract", "url": "Paper link", "saved_at": "Saved",
                    "created_at": "Saved",
                },
                "blast_results": {
                    "title": "Result", "accession": "Accession", "program": "BLAST program",
                    "identity": "Identity", "query_sequence": "Query sequence",
                    "subject_sequence": "Subject sequence", "saved_at": "Saved",
                    "created_at": "Saved",
                },
                "idea_submissions": {
                    "title": "Idea", "description": "Description", "category": "Category",
                    "status": "Status", "created_at": "Submitted",
                },
                "payments": {
                    "plan_id": "Plan", "amount_paise": "Amount (paise)",
                    "status": "Payment status", "created_at": "Created",
                    "paid_at": "Paid on",
                },
                "certificates": {
                    "id": "Certificate number", "full_name": "Name on certificate",
                    "course_title": "Course", "score": "Score",
                    "issued_at": "Issued on",
                },
            }
            section_titles = {
                "research_projects": "Research projects",
                "research_notes": "Research notes",
                "research_papers": "Saved papers",
                "blast_results": "BLAST results",
                "idea_submissions": "Idea submissions",
                "payments": "Payment history",
                "certificates": "Certificates",
            }
            exported = {}
            unavailable = []
            for table, labels in field_labels.items():
                try:
                    rows = client.table(table).select("*").eq("user_id", user["id"]).execute().data or []
                    clean_rows = []
                    for row in rows:
                        clean = {}
                        for key, label in labels.items():
                            value = row.get(key)
                            if value not in (None, ""):
                                if key == "amount_paise":
                                    clean["Amount (INR)"] = f"Rs {int(value) / 100:.2f}"
                                elif key == "plan_id":
                                    clean[label] = {
                                        "student_year": "Student",
                                        "researcher_year": "Researcher / PhD",
                                    }.get(str(value), str(value).replace("_", " ").title())
                                else:
                                    clean[label] = value
                        if clean:
                            clean_rows.append(clean)
                    exported[section_titles[table]] = clean_rows
                except Exception:
                    unavailable.append(section_titles[table])

            exported_at = dt.datetime.now(dt.timezone.utc).strftime("%d %B %Y, %H:%M UTC")
            account_data = {"Name": name, "Email": email, "Current plan": billing.plan_label()}
            bundle = {
                "brand": "ORINNCO Research",
                "tagline": "Research Beyond Boundaries",
                "account": account_data,
                "exported_at": exported_at,
                "my_data": exported,
            }
            st.session_state["my_data_export"] = json.dumps(bundle, indent=2, ensure_ascii=False, default=str)
            st.session_state["my_data_pdf"] = None

            # Build a simple branded PDF using the already-installed fpdf2 package.
            from fpdf import FPDF

            def _pdf_text(value):
                # Built-in PDF fonts support Latin-1; replace unsupported glyphs safely.
                return str(value).replace("\\n", " ").encode("latin-1", "replace").decode("latin-1")

            pdf = FPDF()
            pdf.set_auto_page_break(auto=True, margin=16)
            pdf.add_page()
            pdf.set_fill_color(10, 24, 48)
            pdf.rect(0, 0, 210, 43, style="F")
            pdf.set_draw_color(75, 180, 255)
            pdf.set_line_width(1.2)
            pdf.circle(18, 19, 6)
            pdf.set_text_color(255, 255, 255)
            pdf.set_xy(30, 10)
            pdf.set_font("Helvetica", "B", 21)
            pdf.cell(0, 10, "ORINNCO", ln=1)
            pdf.set_x(30)
            pdf.set_font("Helvetica", "", 9)
            pdf.cell(0, 6, "RESEARCH BEYOND BOUNDARIES", ln=1)
            pdf.set_xy(14, 51)
            pdf.set_text_color(25, 45, 75)
            pdf.set_font("Helvetica", "B", 17)
            pdf.cell(0, 10, "My Data Report", ln=1)
            pdf.set_font("Helvetica", "", 9)
            pdf.set_text_color(90, 100, 115)
            pdf.cell(0, 6, f"Prepared on {exported_at}", ln=1)
            pdf.ln(4)

            def _pdf_section(title, rows):
                pdf.set_fill_color(232, 242, 252)
                pdf.set_text_color(20, 55, 95)
                pdf.set_font("Helvetica", "B", 12)
                pdf.cell(0, 9, _pdf_text(title), ln=1, fill=True)
                pdf.ln(1)
                pdf.set_text_color(40, 48, 60)
                if not rows:
                    pdf.set_font("Helvetica", "I", 9)
                    pdf.multi_cell(0, 6, "No saved records.")
                else:
                    for index, record in enumerate(rows, 1):
                        pdf.set_font("Helvetica", "B", 9)
                        pdf.multi_cell(0, 6, f"Record {index}")
                        for label, value in record.items():
                            pdf.set_font("Helvetica", "B", 8)
                            pdf.write(5, _pdf_text(f"{label}: "))
                            pdf.set_font("Helvetica", "", 8)
                            pdf.multi_cell(0, 5, _pdf_text(value))
                        pdf.ln(2)
                pdf.ln(3)

            _pdf_section("Account information", [account_data])
            for title, rows in exported.items():
                _pdf_section(title, rows)
            if unavailable:
                _pdf_section("Export note", [{"Note": "Some sections could not be loaded: " + ", ".join(unavailable)}])

            pdf.set_y(-14)
            pdf.set_font("Helvetica", "I", 8)
            pdf.set_text_color(120, 130, 145)
            pdf.cell(0, 6, "ORINNCO Research | Personal data export", align="C")
            st.session_state["my_data_pdf"] = bytes(pdf.output())
            st.success("Your personal data report is ready.")
        except Exception:
            st.error("Your data could not be prepared right now. Please log in again and try once more.")

    if st.session_state.get("my_data_pdf"):
        st.download_button(
            "⬇️ Download readable PDF",
            st.session_state["my_data_pdf"],
            file_name="ORINNCO_My_Data.pdf",
            mime="application/pdf",
            type="primary",
        )
        with st.expander("Also download clean JSON (technical format)"):
            st.download_button(
                "Download JSON",
                st.session_state["my_data_export"],
                file_name="ORINNCO_My_Data.json",
                mime="application/json",
            )

    st.subheader("Delete my account")
    st.caption("This deletes your login and everything you saved in ORINNCO. It cannot be undone. "
               "Paid plan days are not refunded when you delete your account.")
    with st.expander("I want to delete my account"):
        with st.form("delete_account"):
            pw = st.text_input("Your password", type="password")
            typed = st.text_input('Type DELETE to confirm')
            go = st.form_submit_button("Delete my account forever")
        if go:
            if typed.strip() != "DELETE":
                st.warning("Please type DELETE in capital letters.")
            else:
                try:
                    sign_in(email, pw)
                except Exception:
                    st.error("Your password is not correct.")
                else:
                    try:
                        delete_my_account()
                        st.session_state["auth_flash"] = ("success", "Your account has been deleted. Thank you for using ORINNCO.")
                        st.switch_page("home.py")
                    except Exception:
                        st.error("The account could not be deleted right now. Please email "
                                 f"{billing.support_email()} and we will delete it for you.")
    st.caption("Read how we use your data in the Privacy Policy (footer, bottom of the page).")

# ---------- Activity ----------
else:
    SOURCES = [
        ("research_projects", "project_name,research_field,status,created_at", "created_at", "📁", "Project",
         lambda r: f"Created project “{r.get('project_name')}” ({r.get('research_field') or 'no field'}) · {r.get('status')}"),
        ("research_notes", "title,created_at", "created_at", "📝", "Note",
         lambda r: f"Wrote research note “{r.get('title')}”"),
        ("blast_results", "title,accession,program,identity,saved_at", "saved_at", "🧬", "BLAST",
         lambda r: f"Saved {r.get('program') or 'BLAST'} hit {r.get('accession') or ''}: {r.get('title') or ''}"),
        ("idea_submissions", "title,status,created_at", "created_at", "💡", "Idea",
         lambda r: f"Submitted idea “{r.get('title')}” · {r.get('status')}"),
    ]
    events, failed = [], []
    try:
        client = get_authenticated_supabase_client()
    except Exception:
        client = None
        st.error("Your activity could not be loaded right now. Please log in again.")
    if client:
        for table, columns, date_col, icon, label, text in SOURCES:
            try:
                rows = (client.table(table).select(columns).eq("user_id", user["id"])
                        .order(date_col, desc=True).limit(200).execute()).data or []
            except Exception:
                failed.append(label)
                continue
            for row in rows:
                events.append((str(row.get(date_col) or ""), icon, label, text(row)))
        counts = {src[4]: sum(1 for e in events if e[2] == src[4]) for src in SOURCES}
        cols = st.columns(len(counts))
        for col, (label, count) in zip(cols, counts.items()):
            col.metric(label + "s", count)
        shown = st.multiselect("Show", list(counts), default=list(counts))
        events.sort(key=lambda e: e[0], reverse=True)
        visible = [e for e in events if e[2] in shown]
        if not visible:
            st.info("No activity yet. Create a project, save BLAST results or submit an idea and it will appear here.")
        for when, icon, label, text in visible:
            with st.container(border=True):
                st.markdown(f"**{icon} {label}** · {html.escape(when[:16].replace('T', ' '))}")
                st.write(text)
        if failed:
            st.caption("Some activity could not be loaded: " + ", ".join(failed))
