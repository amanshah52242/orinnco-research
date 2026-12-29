"""Entry point for the Virtual Laboratory: the button below the header and the names for the header search."""
from core.labtools_ui import render_button

__all__ = ["render_lab_tools_button", "search_entries"]


def render_lab_tools_button():
    render_button()


def search_entries():
    """(machine id, name) for the header search."""
    from core.labdata import MACHINES
    return [(m["id"], m["name"]) for m in MACHINES]
