"""The tool grid on the Dashboard: every tool as a popup button, one group per line."""
import streamlit as st

from core.catalog import TOOL_GROUPS, lab_tools_available
from core.topbar import open_target

GRID_CSS = """
<style>
.orinnco-welcome { margin: 4px 0 18px 0; }
.orinnco-welcome .eyebrow { font-size: 12px; letter-spacing: 3px; color: #7dd3fc; font-weight: 700; }
.orinnco-welcome h2 { margin: 6px 0 4px 0 !important; font-size: clamp(24px, 4vw, 34px) !important; }
.orinnco-welcome p { color: #a9b9dd; margin: 0; }
.orinnco-group { margin: 22px 0 8px 0; display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.orinnco-group b { font-size: 1.15rem; color: #e0f2fe; letter-spacing: 1px; }
.orinnco-group small { color: #8fa3cc; }
[class*="st-key-toolrow_"] { gap: 10px !important; }
[class*="st-key-toolrow_"] > div { flex: 1 1 220px !important; max-width: 320px; min-width: 0; }
[class*="st-key-tool_"] button {
    width: 100% !important; min-height: 64px !important; justify-content: flex-start !important;
    text-align: left !important; padding: 10px 14px !important; border-radius: 14px !important;
    border: 1px solid #2f3f6b !important; color: #e2e8ff !important;
    background: linear-gradient(135deg, rgba(23,39,71,0.92), rgba(36,28,67,0.92)) !important;
    transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease !important;
}
[class*="st-key-tool_"] button:hover {
    transform: translateY(-2px); border-color: #7dd3fc !important;
    box-shadow: 0 10px 26px rgba(56,189,248,0.22) !important;
}
[class*="st-key-tool_"] button p { font-weight: 700 !important; white-space: normal !important; }
.orinnco-tool-pop h4 { margin: 0 0 4px 0; color: #e0f2fe; }
.orinnco-tool-pop p { margin: 0 0 8px 0; color: #cbd5f5; }
.orinnco-badge { display: inline-block; font-size: 0.75rem; padding: 2px 10px; border-radius: 999px; margin-bottom: 8px; }
.orinnco-badge.free { color: #34d399; border: 1px solid rgba(52,211,153,0.5); }
.orinnco-badge.pro { color: #fde68a; border: 1px solid rgba(245,158,11,0.6); }
.st-key-back_to_tools button { background: transparent !important; border: 1px solid rgba(125,211,252,0.35) !important;
    color: #e2e8ff !important; }
@media (max-width: 760px) {
    [class*="st-key-toolrow_"] > div { flex: 1 1 100% !important; max-width: none; }
    [class*="st-key-tool_"] button { min-height: 54px !important; }
}
</style>
"""


def _tool_popup(key, icon, name, desc, target, premium, unlocked):
    researcher_only = premium == "researcher"
    research_access = premium == "research"
    star = premium is True or researcher_only
    with st.popover(f"{icon}  {name}" + ("  ⭐" if star else ""), key=f"tool_{key}", width="stretch"):
        if researcher_only:
            label = "⭐ Researcher / College Student plan"
        elif research_access:
            label = "Research access · Free + Researcher / College Student"
        else:
            label = "⭐ Student plan"
        badge = (f'<span class="orinnco-badge pro">{label}' + (" · unlocked" if unlocked else " · 🔒 locked") + "</span>"
                 if premium else '<span class="orinnco-badge free">Free</span>')
        st.markdown(f'<div class="orinnco-tool-pop"><h4>{icon} {name}</h4>{badge}<p>{desc}</p></div>',
                    unsafe_allow_html=True)
        if premium and not unlocked:
            if research_access:
                st.caption("Available on Free and Researcher / College Student plans; not included in the Student plan.")
            elif researcher_only:
                st.caption("This tool requires the Researcher / College Student plan.")
            else:
                st.caption("This tool needs the Student plan.")
        if st.button("Open " + name + " →", key=f"grid_open_{key}", type="primary", width="stretch"):
            open_target(target)
        if premium and not unlocked and st.button("⭐ See plans", key=f"grid_plans_{key}", width="stretch"):
            st.switch_page("pricing.py")


def render_tool_grid():
    from core import billing
    st.markdown(GRID_CSS, unsafe_allow_html=True)
    unlocked = {True: billing.is_pro(), "research": billing.has_research_access(), "researcher": billing.is_researcher()}
    groups = list(TOOL_GROUPS)
    if lab_tools_available():
        groups.insert(0, ("Laboratory", "Virtual lab machines and instruments.", [
            ("labtools", "🧪", "Laboratory Tools", "Use lab machines virtually, run tests and save results.",
             ("page", "lab_tools.py"), False)]))
    for group, caption, tools in groups:
        st.markdown(f'<div class="orinnco-group"><b>{group}</b><small>{caption}</small></div>', unsafe_allow_html=True)
        with st.container(key=f"toolrow_{group.lower()}", horizontal=True, wrap=True, gap="small"):
            for key, icon, name, desc, target, premium in tools:
                if key == "labtools":  # goes straight to the page with every machine
                    if st.button(f"{icon}  {name}", key=f"tool_{key}", help=desc, width="stretch"):
                        open_target(target)
                    continue
                _tool_popup(key, icon, name, desc, target, premium, unlocked.get(premium, True))


def render_back_to_tools():
    st.markdown(GRID_CSS, unsafe_allow_html=True)
    if st.button("← All tools", key="back_to_tools"):
        open_target(("page", "home.py"))
