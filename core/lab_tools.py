"""Entry point for the Laboratory Tools popup.

`render_lab_tools_button()` draws the "Laboratory Tools" button that opens the popup with every
lab machine. app.py calls it right under the header; it is safe to call on every page.
"""
from core.labtools_ui import labtools_dialog, render_body, render_button

__all__ = ["render_lab_tools_button", "labtools_dialog", "render_body"]


def render_lab_tools_button(auto_open=True):
    render_button(auto_open=auto_open)


def search_entries():
    """Machine names for the header search. Picking one: st.session_state["lab_tools_query"] = name, then labtools_dialog()."""
    from core.labdata import MACHINES
    return [m["name"] for m in MACHINES]
