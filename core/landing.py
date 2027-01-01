"""After signing in, people of a college start on their own dashboard, not on the general tools page.

A Dean, HOD or lab instructor gets the College Dashboard, a student the Student Dashboard. Both live on /institutional;
which one opens is decided there from the database (core/college_ui.role), never from the login form that was used."""
import streamlit as st

LANDED = "_landed_user"          # who was already sent to the dashboard in this visit
FORCE = "_open_dashboard"        # signed in with the Institution admin form: open it from every page


def again():
    """Somebody has just joined a college: take them to their new dashboard on the next run."""
    st.session_state.pop(LANDED, None)


def wanted(on_home, role):
    """True once per sign-in, for people of a college. A link to a certain page or section is never replaced."""
    user = st.session_state.get("sb_user")
    if not user:
        st.session_state.pop(LANDED, None)
        return False
    force = bool(st.session_state.pop(FORCE, False))
    first = st.session_state.get(LANDED) != user["id"]
    st.session_state[LANDED] = user["id"]
    if role not in ("admin", "student") or st.session_state.get("password_recovery"):
        return False
    plain_home = on_home and not (set(st.query_params) - {"auth"})
    return (force and role == "admin") or (first and plain_home)
