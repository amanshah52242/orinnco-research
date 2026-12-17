"""Friendly error messages. The full error goes to the server log (Manage app > Logs), never to the user."""
import logging

import streamlit as st

log = logging.getLogger("orinnco")


def show_error(message, error=None, show_detail=False):
    """Show a short, friendly error. show_detail=True also shows our own input-check messages (ValueError)."""
    if error is not None:
        log.error("%s: %r", message, error, exc_info=error)
    if show_detail and isinstance(error, ValueError):
        st.error(f"{message}: {error}")
    else:
        st.error(f"{message} Please try again in a moment.")
