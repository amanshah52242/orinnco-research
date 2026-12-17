import streamlit as st

from core.edu_data import ALL_FIELDS, CATEGORIES, CONFIRM
from core.edu_tools import render_domain_tools

st.markdown("""
<style>
.st-key-edu_grid button {
    min-height: 44px !important; padding: 4px 8px !important; font-size: 0.85rem !important;
    white-space: normal !important; line-height: 1.2 !important;
    border: 1px solid rgba(56,189,248,0.35) !important;
    background: rgba(15,23,42,0.75) !important; color: #e2e8ff !important;
    transition: transform 0.2s ease, box-shadow 0.2s ease !important;
}
.st-key-edu_grid [data-testid="stButtonGroup"] button { min-height: 0 !important; font-size: 0.9rem !important; }
.st-key-edu_grid button p { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; }
.st-key-edu_grid button:hover {
    transform: perspective(600px) rotateX(4deg) translateY(-3px) !important;
    box-shadow: 0 0 18px rgba(56,189,248,0.55) !important;
}
</style>
""", unsafe_allow_html=True)


def open_field(name):
    st.session_state["edu_field"] = name


def close_field():
    st.session_state["edu_field"] = None


def show_field(f):
    st.button("← All fields", on_click=close_field, key="edu_back")
    st.title(f"{f['icon']} {f['name']}")
    st.write(f["about"])
    c1, c2, c3 = st.columns(3)
    with c1:
        with st.container(border=True):
            st.caption("DURATION")
            st.write(f["duration"])
    with c2:
        with st.container(border=True):
            st.caption("ELIGIBILITY")
            st.write(f["eligibility"])
    with c3:
        with st.container(border=True):
            st.caption("REGULATOR")
            st.write(f["regulator"])

    tab_list = st.tabs(["📖 Subjects by year", "🛠️ Tools & Virtual Lab", "📝 Entrance exams", "🔗 Free resources",
                        "❓ Practice questions", "💬 FAQs", "🚀 Careers & higher studies"])
    tabs = [tab_list[0]] + list(tab_list[2:])
    with tab_list[1]:
        render_domain_tools(f["name"])

    with tabs[0]:
        for label, subjects in f["years"]:
            with st.expander(label, expanded=True):
                for s in subjects:
                    st.markdown(f"- {s}")
        st.caption(CONFIRM)

    with tabs[1]:
        for e in f["exams"]:
            st.markdown(f"- {e}")
        st.info("Exam dates, patterns and eligibility change every year. Check the official exam website.")

    with tabs[2]:
        for name, url in f["resources"]:
            st.markdown(f"- [{name}]({url})")

    with tabs[3]:
        st.write("Test yourself. Pick an answer for each question, then press **Check my answers**.")
        key = "edu_q_" + f["name"]
        answers = []
        for i, (q, options, correct, why) in enumerate(f["questions"]):
            answers.append(st.radio(f"**Q{i + 1}.** {q}", options, index=None, key=f"{key}_{i}"))
        if st.button("Check my answers", key=f"{key}_check", type="primary"):
            score = 0
            for i, (q, options, correct, why) in enumerate(f["questions"]):
                if answers[i] == options[correct]:
                    score += 1
                    st.success(f"Q{i + 1}: Correct. {why}")
                else:
                    st.error(f"Q{i + 1}: The answer is **{options[correct]}**. {why}")
            st.metric("Your score", f"{score} / {len(f['questions'])}")
        st.page_link("student_hub.py", label="🎓 More practice in the Student Learning Hub")

    with tabs[4]:
        for q, a in f["faqs"]:
            with st.expander(q):
                st.write(a)

    with tabs[5]:
        st.markdown("**Careers**")
        for c in f["careers"]:
            st.markdown(f"- {c}")
        if f["higher"]:
            st.markdown("**Higher studies**")
            for h in f["higher"]:
                st.markdown(f"- {h}")


STREAM_ORDER = ["⚙️ Engineering", "🩺 Medical & Dental", "🌿 AYUSH", "👩‍⚕️ Nursing", "💊 Pharmacy",
                "🧪 Allied Health", "🧬 Life Sciences & Biotech", "🐄 Veterinary & Agriculture",
                "🌍 Science, Commerce, Arts & More"]
STREAMS = [c for c in STREAM_ORDER if c in CATEGORIES] + [c for c in CATEGORIES if c not in STREAM_ORDER]


def domain_cards(fields, key_prefix):
    cols = st.columns(6)
    for i, f in enumerate(fields):
        cols[i % 6].button(f"{f['icon']} {f['name']}", key=f"{key_prefix}_{f['name']}", help=f["duration"],
                           on_click=open_field, args=(f["name"],), use_container_width=True)


def show_grid():
    st.title("📚 Education Hub")
    st.caption("Pick a stream, then click a domain to see subjects year by year, entrance exams, "
               "free resources, practice questions, FAQs and careers.")
    fields_tab, tools_tab = st.tabs(["🎓 Streams & domains", "🧪 Study Tools"])

    with fields_tab:
        search = st.text_input("🔎 Search any course", placeholder="e.g. MBBS, B.Pharm, Biotech, Civil, Law...")
        with st.container(key="edu_grid"):
            if search:
                hits = [f for c in STREAMS for f in CATEGORIES[c]
                        if search.lower() in (f["name"] + " " + f["about"] + " " + c).lower()]
                st.caption(f"{len(hits)} result(s)")
                domain_cards(hits, "edu_hit")
            else:
                stream = st.pills("Stream", STREAMS, default=STREAMS[0], key="edu_stream",
                                  label_visibility="collapsed") or STREAMS[0]
                st.subheader(f"{stream} · {len(CATEGORIES[stream])} domains")
                domain_cards(CATEGORIES[stream], "edu_open")
        st.caption(CONFIRM)

    with tools_tab:
        st.write("Practise and build your skills with ORINNCO's student tools.")
        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                st.page_link("student_hub.py", label="🎓 Student Learning Hub")
                st.caption("Science glossary, practice sequences, quiz and lab calculators.")
        with c2:
            with st.container(border=True):
                st.page_link("idea_submission.py", label="💡 Submit Your Idea")
                st.caption("Share a research idea or startup plan with ORINNCO.")


selected = st.session_state.get("edu_field")
if selected in ALL_FIELDS:
    show_field(ALL_FIELDS[selected])
else:
    show_grid()
