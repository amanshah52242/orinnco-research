import streamlit as st

from services.ai_agent import stream_answer
from core import billing
from core import billing

# Set to True to allow only signed-in users to use the AI
AI_LOGIN_REQUIRED = True

AI_BUTTON_CSS = """
<style>
/* Floating AI button at the bottom right */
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
    if not billing.is_researcher():
        st.info("🔒 AI Research Assistant is included in the Researcher / PhD plan. Student plans do not include AI research access.")
        st.page_link("pricing.py", label="💎 Compare plans")
        return
    if AI_LOGIN_REQUIRED and not st.session_state.get("sb_user"):
        st.info("Please log in to use the AI Research Assistant.")
        return

    st.caption(
        "Ask a scientific question. Unless research evidence is provided, "
        "the answer is a general AI explanation, not a verified literature review."
    )

    if "ai_history" not in st.session_state:
        st.session_state.ai_history = []

    with st.form("ai_popup_form", clear_on_submit=True):
        question = st.text_area(
            "Your scientific question",
            placeholder="Example: Explain the mechanism of cellulase production by Trichoderma reesei.",
            height=110,
        )
        asked = st.form_submit_button("Generate Scientific Answer", type="primary")

    if asked:
        if not question.strip():
            st.warning("Please enter a question first.")
        else:
            # SPEED: the answer appears word by word while the AI is still writing it.
            with st.container(border=True):
                st.markdown(f"**Q:** {question}")
                try:
                    answer = st.write_stream(stream_answer(question))
                except Exception:
                    answer = "The AI service is not available right now. Please try again later."
                    st.markdown(answer)
            st.session_state.ai_history.append({"question": question, "answer": answer if isinstance(answer, str) else "".join(map(str, answer))})

    # Older answers (the newest one is already shown above)
    history = st.session_state.ai_history[:-1] if asked and question.strip() else st.session_state.ai_history
    for item in reversed(history):
        with st.container(border=True):
            st.markdown(f"**Q:** {item['question']}")
            st.markdown(item["answer"])

    if st.session_state.ai_history and st.button("Clear Conversation"):
        st.session_state.ai_history = []
        st.rerun()


def render_ai_button():
    if not billing.is_researcher():
        return
    st.markdown(AI_BUTTON_CSS, unsafe_allow_html=True)
    with st.container(key="orinnco_ai_fab"):
        if st.button("🤖 AI Research", key="open_ai_popup", type="primary"):
            ai_dialog()
