
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Protein 3D Structure Explorer",
    page_icon="🧬",
    layout="wide"
)

st.title("🧬 Protein 3D Structure Explorer")

from core.billing import require_researcher  # noqa: E402
require_researcher("Protein 3D Structure Explorer")
st.caption("Explore real experimental protein structures in 3D.")

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0b1024, #17183b, #241747);
}
</style>
""", unsafe_allow_html=True)

st.subheader("🔬 Cellulase — Endoglucanase I")

st.markdown("""
**PDB ID:** 1EG1  
**Organism:** *Trichoderma reesei*  
**UniProt:** P07981  
**Method:** X-ray diffraction  
**Resolution:** 3.60 Å
""")

components.iframe(
    "https://www.rcsb.org/3d-view/1EG1/1",
    height=650,
    scrolling=True
)

st.markdown(
    "[Open full 3D viewer on RCSB PDB](https://www.rcsb.org/3d-view/1EG1/1)"
)
