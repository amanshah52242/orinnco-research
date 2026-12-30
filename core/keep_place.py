"""After a refresh the person is where they were: the open section is kept in the address.

    bind("view", key, options, default)    # before the widget or the code that reads st.session_state[key]
    save("view", key, default)             # after it
"""
import re

import streamlit as st


def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-")


def bind(param, key, options, default):
    """Take the section from the address on a new visit, and when the browser's Back button changed the address."""
    asked, memo = st.query_params.get(param, ""), f"_place_{key}"
    if key not in st.session_state or st.session_state.get(memo) != asked:
        if asked or key not in st.session_state or memo in st.session_state:
            st.session_state[key] = next((o for o in options if asked and slug(o) == asked), default)
        st.session_state[memo] = asked


def save(param, key, default):
    value = st.session_state.get(key)
    now = "" if value in (None, default) else slug(value)
    if st.query_params.get(param, "") != now:
        if now:
            st.query_params[param] = now
        else:
            st.query_params.pop(param, None)
    st.session_state[f"_place_{key}"] = now
