"""Focused demonstration hub for the Open University of Sri Lanka.

This page groups the requested microscopy, imaging and spectrophotometry
instruments in one place. All activities are educational simulations.
"""
import streamlit as st

from core.labdata import search
from core.labtools_ui import render_body

st.set_page_config(page_title="ORINNCO | University Demonstration", page_icon="🧪", layout="wide")

st.markdown("""
<style>
.demo-hero{padding:26px 28px;border-radius:18px;background:linear-gradient(120deg,#0b1022,#12345a 60%,#312e81);
border:1px solid #315078;color:#eef6ff;margin-bottom:18px}
.demo-hero h1{font-size:2rem;margin:0 0 8px;color:#fff}
.demo-hero p{color:#d5e8ff;margin:0}
.demo-note{padding:12px 15px;border-radius:12px;background:#10243b;border:1px solid #285078;color:#dbeafe}
.demo-card{padding:14px;border:1px solid rgba(56,189,248,.25);border-radius:14px;background:rgba(15,23,42,.45)}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="demo-hero">
  <div style="letter-spacing:.14em;font-size:.75rem;color:#7dd3fc;font-weight:700">INSTITUTIONAL PRODUCT WALKTHROUGH</div>
  <h1>ORINNCO × University Demonstration</h1>
  <p>Focused access to virtual laboratory learning: microscopy, imaging and spectrophotometry.</p>
</div>
""", unsafe_allow_html=True)

st.caption("A guided demonstration workspace prepared around the areas requested by the Department of Medical Laboratory Sciences.")

# Match catalogue entries by their displayed names rather than hard-coding internal IDs.
def find_machine(name):
    matches = search(name)
    return next((m for m in matches if m.get("name", "").casefold() == name.casefold()), None)

sections = [
    {
        "title": "Microscopy",
        "icon": "🔬",
        "intro": "Demonstrate the compound microscope workflow and explain magnification, focusing and specimen observation.",
        "machines": ["Compound Microscope", "Stereo Microscope", "Phase Contrast Microscope"],
        "focus": ["Objective selection and total magnification", "Coarse and fine focus", "Illumination and specimen observation"],
    },
    {
        "title": "Spectrophotometry",
        "icon": "📈",
        "intro": "Demonstrate a UV-Visible spectrophotometer workflow, including blanking, wavelength selection and absorbance concepts.",
        "machines": ["UV-Visible Spectrophotometer", "Colorimeter", "NanoDrop Spectrophotometer"],
        "focus": ["Blank and sample handling", "Wavelength and absorbance", "Beer–Lambert law and concentration interpretation"],
    },
    {
        "title": "Imaging",
        "icon": "🧫",
        "intro": "Introduce gel imaging instruments and explain how gel documentation is used to record electrophoresis results.",
        "machines": ["Gel Documentation System", "Transilluminator", "Digital Microscope", "Confocal Microscope"],
        "focus": ["Visualising stained nucleic-acid gels", "Transillumination and image capture concepts", "Recording and interpreting teaching examples"],
    },
]

st.markdown("### Choose a demonstration")
cols = st.columns(3)
for idx, section in enumerate(sections):
    with cols[idx]:
        st.markdown(f'<div class="demo-card"><div style="font-size:1.5rem">{section["icon"]}</div><h3>{section["title"]}</h3><p>{section["intro"]}</p></div>', unsafe_allow_html=True)
        with st.expander(f"Show {section['title']} instruments", expanded=(idx == 0)):
            for machine_name in section["machines"]:
                machine = find_machine(machine_name)
                if not machine:
                    st.caption(f"Catalogue entry not found: {machine_name}")
                    continue
                def _open_demo(mid):
                    st.session_state["lab_sel"] = mid
                    st.session_state["ousl_demo_active"] = True

                st.button(
                    f"Open {machine_name}",
                    key=f"ousl_open_{machine['id']}",
                    use_container_width=True,
                    on_click=_open_demo,
                    args=(machine["id"],),
                )

st.markdown("---")
st.markdown("### Suggested teaching points")
tabs = st.tabs([s["title"] for s in sections])
for tab, section in zip(tabs, sections):
    with tab:
        st.write(section["intro"])
        for item in section["focus"]:
            st.markdown(f"- {item}")

if st.session_state.get("ousl_demo_active") and st.session_state.get("lab_sel"):
    st.markdown("---")
    st.markdown("### Interactive instrument demonstration")
    if st.button("← Back to demonstration menu", key="ousl_demo_back"):
        st.session_state["lab_sel"] = None
        st.session_state["ousl_demo_active"] = False
        if "machine" in st.query_params:
            del st.query_params["machine"]
        st.rerun()
    render_body("ousl_demo")
else:
    st.markdown("""
    <div class="demo-note">
    <b>How to present this session</b><br>
    1. Open the relevant instrument from the cards above.<br>
    2. Rotate and inspect the 3D model where available.<br>
    3. Follow the guided practical steps and explain the scientific principle.<br>
    4. Run the available simulated test and discuss the output.<br>
    5. Invite faculty questions and record requested improvements.
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")
st.caption("Educational simulation only. Virtual outputs are illustrative and are not clinical results or substitutes for supervised laboratory training, validated instruments, institutional SOPs or professional judgement. Availability of individual controls varies by instrument.")
