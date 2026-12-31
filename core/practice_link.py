"""Daily Challenge & Flashcards popup. The page is a static file on orinnco.com/practice: questions, cards, streak and
badges all stay on the student's phone, never on this server."""
import streamlit as st

URL = "https://orinnco.com/practice/"
OPTIONS = [
    ("🔥 Today's challenge", "5 new questions on lab machines and the human body. Practise daily to keep your streak.", "#today"),
    ("🧠 Flashcards", "Lab machines, bones and organs. Cards you miss come back sooner.", "#cards"),
    ("🏅 My streak and badges", "Your days, best streak and badges on this phone.", "#me"),
]


@st.dialog("🔥 Daily Challenge & Flashcards")
def practice_dialog():
    st.caption("It opens in a new tab. Free, and it also works without internet after the first visit.")
    for i, (label, text, part) in enumerate(OPTIONS):
        st.link_button(label, URL + part, type="primary" if i == 0 else "secondary", width="stretch", help=text)
    st.caption("To put ORINNCO on your home screen, press Install app on that page. Progress is saved in that browser only.")
