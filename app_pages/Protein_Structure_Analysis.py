
import streamlit as st
from core.errors import show_error
import pandas as pd

from services.structure_analysis import analyze_structure

st.set_page_config(
    page_title="Protein Structure Analysis",
    page_icon="🔬",
    layout="wide"
)

st.title("🔬 Protein Structure Analysis")

from core.billing import require_researcher  # noqa: E402
require_researcher("Protein Structure Analysis")
st.caption("Scientific analysis of experimental protein structures")

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0b1024, #17183b, #241747);
}
[data-testid="stMetric"] {
    background: rgba(85, 105, 190, 0.15);
    padding: 16px;
    border-radius: 12px;
    border: 1px solid rgba(120, 140, 255, 0.3);
}
</style>
""", unsafe_allow_html=True)

from core import bio_handoff  # noqa: E402
bio_handoff.banner("app_pages/Protein_Structure_Analysis.py")

pdb_id = st.text_input(
    "Enter PDB ID",
    value=bio_handoff.preset("pdb", "1EG1"),
    placeholder="Example: 1EG1"
)

if st.button("Analyse Structure", type="primary"):
    try:
        with st.spinner("Fetching structure information..."):
            result = analyze_structure(pdb_id)

        st.session_state["structure_analysis"] = result
        st.success("Structure analysis completed!")

    except Exception as error:
        show_error("Could not analyse this structure", error, show_detail=True)

result = st.session_state.get("structure_analysis")

if result:
    st.divider()

    st.subheader(result["title"])

    st.markdown(f"**PDB ID:** `{result['pdb_id']}`")

    col1, col2, col3 = st.columns(3)

    col1.metric("Polymer chains", result["protein_chains"])
    col2.metric("Polymer entities", result["polymer_entities"])

    resolution = result["resolution"]
    col3.metric(
        "Resolution",
        f"{resolution} Å" if resolution is not None else "N/A"
    )

    st.divider()
    st.subheader("🧪 Experimental Information")

    details = {
        "Experimental method": result["method"],
        "Release date": result["release_date"],
        "Molecular weight (kDa)": result["molecular_weight"],
        "Publication": result["publication"],
        "Data source": result["source"]
    }

    st.dataframe(
        pd.DataFrame(
            details.items(),
            columns=["Parameter", "Value"]
        ),
        width="stretch",
        hide_index=True
    )

    st.markdown(
        f"[Open structure on RCSB PDB](https://www.rcsb.org/structure/{result['pdb_id']})"
    )

    from core.pdf_export import Doc, download, user_name

    def _structure_pdf():
        doc = Doc(result["title"], f"PDB {result['pdb_id']} · {result['method']}", kind="STRUCTURE REPORT", user=user_name())
        doc.h("Structure").kv([("PDB ID", result["pdb_id"]), ("Polymer chains", result["protein_chains"]),
                               ("Polymer entities", result["polymer_entities"]),
                               ("Resolution", f"{resolution} Å" if resolution is not None else "N/A")])
        doc.h("Experimental information").kv(list(details.items()))
        doc.p(f"RCSB PDB page: https://www.rcsb.org/structure/{result['pdb_id']}", 9)
        return doc.note("Data source: RCSB Protein Data Bank.")

    download("📄 Download analysis (PDF)", _structure_pdf, f"ORINNCO_{result['pdb_id']}_structure.pdf", key="struct_pdf")
