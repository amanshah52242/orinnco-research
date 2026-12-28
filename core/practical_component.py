"""Bridge browser practical-action events into Streamlit's server-side session."""
from pathlib import Path

import streamlit.components.v1 as components

_COMPONENT = components.declare_component(
    "orinnco_practical_assessment",
    path=str(Path(__file__).parent / "components" / "practical_assessment"),
)


def render_assessment(html, key, height=560):
    """Render an interactive practical and return its event log to Python."""
    return _COMPONENT(html=html, height=height, key=key, default=[])
