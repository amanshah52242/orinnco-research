import streamlit as st

from services.ai_agent import generate_answer

# True karoge to AI sirf login wale users use kar payenge
AI_LOGIN_REQUIRED = False

AI_BUTTON_CSS = """
<style>
/* Right side neeche floating AI button */
.st-key-orinnco_ai_fab {
    position: fixed; right: 28px; bottom: 28px;
    width: auto; z-index: 999988;
}
.st-key-orinnco_ai_fab button {
    border-radius: 999px; padding: 12px 22px;
    font-weight: 700;
    box-shadow: 0 6px 20px rgba(0,0,0,0.35);
}
</style>
"""


@st.dialog("AI Research Assistant", width="large")
def ai_dialog():
    if AI_LOGIN_REQUIRED and not st.session_state.get("sb_user"):
        st.info("AI Research Assistant use karne ke liye pehle Login kariye.")
        return

    st.caption(
        "Scientific sawaal poochiye. Jab tak research evidence na diya ho, "
        "jawab general AI explanation hai, verified literature review nahi."
    )

    if "ai_history" not in st.session_state:
        st.session_state.ai_history = []

    with st.form("ai_popup_form", clear_on_submit=True):
        question = st.text_area(
            "Aapka scientific question",
            placeholder="Example: Explain the mechanism of cellulase production by Trichoderma reesei.",
            height=110,
        )
        asked = st.form_submit_button("Generate Scientific Answer", type="primary")

    if asked:
        if not question.strip():
            st.warning("Pehle question likhiye.")
        else:
            with st.spinner("AI jawab taiyar kar raha hai..."):
                try:
                    answer = generate_answer(question)
                except Exception:
                    answer = "AI service abhi available nahi hai. Thodi der baad try kariye."
            st.session_state.ai_history.append({"question": question, "answer": answer})

    for item in reversed(st.session_state.ai_history):
        with st.container(border=True):
            st.markdown(f"**Q:** {item['question']}")
            st.markdown(item["answer"])

    if st.session_state.ai_history and st.button("Clear Conversation"):
        st.session_state.ai_history = []
        st.rerun()


def render_ai_button():
    st.markdown(AI_BUTTON_CSS, unsafe_allow_html=True)
    with st.container(key="orinnco_ai_fab"):
        if st.button("🤖 AI Research", key="open_ai_popup", type="primary"):
            ai_dialog()
