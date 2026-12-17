import streamlit as st

from core.auth import get_authenticated_supabase_client

TYPES = ["Research idea", "Startup plan", "Product or device", "Social innovation", "Other"]
SECTORS = [
    "Healthcare and diagnostics", "Agriculture and food", "Bioinformatics and AI",
    "Industrial biotechnology", "Environment and energy", "Education", "Other",
]
STAGES = [
    "Just an idea", "Early research / proof of concept", "Working prototype",
    "Tested with users or in the lab", "Ready to launch",
]
IP_OPTIONS = ["Not applicable / not yet", "Planning to file", "Patent filed", "Patent granted"]

st.title("💡 Submit Your Idea")
st.caption(
    "Have a research idea or a startup plan? Share it with ORINNCO Research. "
    "The form follows the structure used by innovation grant programmes, so it also helps you prepare a strong proposal."
)

user = st.session_state.get("sb_user")
if not user:
    st.info("Please log in (top right) to submit an idea and see your submissions.")
    st.stop()

submit_tab, mine_tab = st.tabs(["📝 New submission", "📂 My submissions"])

with submit_tab:
    with st.form("idea_form", clear_on_submit=True):
        st.subheader("1. Your idea")
        title = st.text_input("Title of the idea *", max_chars=150)
        c1, c2, c3 = st.columns(3)
        submission_type = c1.selectbox("Type *", TYPES)
        sector = c2.selectbox("Sector", SECTORS)
        stage = c3.selectbox("Current stage", STAGES)

        st.subheader("2. Problem and solution")
        problem = st.text_area("What problem are you solving? *", height=110, max_chars=2000,
                               placeholder="Who faces this problem, how big is it, and why does it matter?")
        solution = st.text_area("Your proposed solution *", height=110, max_chars=2000,
                                placeholder="How does your idea solve the problem? How will it work?")
        novelty = st.text_area("What is new or better about it?", height=90, max_chars=1500,
                               placeholder="How is it different from what already exists?")
        target_users = st.text_area("Who will use or buy it?", height=80, max_chars=1000)

        st.subheader("3. Team")
        t1, t2, t3 = st.columns([2, 2, 1])
        applicant_name = t1.text_input("Your full name *", max_chars=100)
        institution = t2.text_input("College / institution", max_chars=150)
        team_size = t3.number_input("Team size", min_value=1, max_value=50, value=1)
        team_details = st.text_area("Team members and their roles", height=80, max_chars=1000)

        st.subheader("4. Plan and funding")
        f1, f2 = st.columns([1, 2])
        funding = f1.number_input("Funding needed (₹)", min_value=0, step=10000, value=0)
        ip_status = f2.selectbox("Intellectual property status", IP_OPTIONS)
        use_of_funds = st.text_area("How will you use the funds?", height=80, max_chars=1500)
        milestones = st.text_area("Key milestones for the next 12 months", height=90, max_chars=1500,
                                  placeholder="Example: Month 1-3 lab validation, Month 4-6 prototype...")

        agree = st.checkbox("I confirm this is my own work and the information is correct.")
        sent = st.form_submit_button("Submit idea", type="primary")

    if sent:
        missing = [name for name, value in [
            ("Title", title), ("Problem", problem), ("Solution", solution), ("Your full name", applicant_name),
        ] if not value.strip()]
        if missing:
            st.warning("Please fill in: " + ", ".join(missing))
        elif not agree:
            st.warning("Please tick the confirmation box.")
        else:
            try:
                client = get_authenticated_supabase_client()
                client.table("idea_submissions").insert({
                    "user_id": user["id"],
                    "email": user.get("email"),
                    "title": title.strip(),
                    "submission_type": submission_type,
                    "sector": sector,
                    "stage": stage,
                    "problem": problem.strip(),
                    "solution": solution.strip(),
                    "novelty": novelty.strip(),
                    "target_users": target_users.strip(),
                    "applicant_name": applicant_name.strip(),
                    "institution": institution.strip(),
                    "team_size": int(team_size),
                    "team_details": team_details.strip(),
                    "funding_needed_inr": int(funding),
                    "use_of_funds": use_of_funds.strip(),
                    "milestones": milestones.strip(),
                    "ip_status": ip_status,
                }).execute()
                st.success("Thank you. Your idea has been submitted. You can see it under My submissions.")
            except Exception:
                st.error("Your idea could not be submitted right now. Please try again later.")

with mine_tab:
    try:
        client = get_authenticated_supabase_client()
        rows = (
            client.table("idea_submissions")
            .select("*")
            .eq("user_id", user["id"])
            .order("created_at", desc=True)
            .execute()
        ).data or []
    except Exception:
        rows = None
        st.error("Your submissions could not be loaded right now. Please try again later.")

    if rows == []:
        st.info("You have not submitted any ideas yet.")
    for row in rows or []:
        with st.expander(f"{row['title']}  ·  {row['status']}  ·  {str(row['created_at'])[:10]}"):
            st.write(f"**Type:** {row['submission_type']}  ·  **Sector:** {row['sector']}  ·  **Stage:** {row['stage']}")
            st.markdown("**Problem**")
            st.write(row["problem"])
            st.markdown("**Solution**")
            st.write(row["solution"])
            if row.get("novelty"):
                st.markdown("**What is new**")
                st.write(row["novelty"])
            st.write(f"**Team:** {row['applicant_name']} ({row.get('institution') or 'no institution'}), team of {row.get('team_size') or 1}")
            if row.get("funding_needed_inr"):
                st.write(f"**Funding needed:** ₹{row['funding_needed_inr']:,}")
