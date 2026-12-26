
import streamlit as st
from core.errors import show_error
import pandas as pd

from services.active_site_analyzer import get_active_site_analysis

st.set_page_config(
    page_title="Active Site Explorer",
    page_icon="⚗️",
    layout="wide"
)

st.title("⚗️ Active Site & Catalytic Residue Explorer")

from core.billing import require_researcher  # noqa: E402
require_researcher("Active Site Explorer")
st.caption("Explore experimentally annotated protein functional sites.")

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0b1024, #17183b, #241747);
}
[data-testid="stMetric"] {
    background: rgba(85, 105, 190, 0.15);
    padding: 15px;
    border-radius: 12px;
    border: 1px solid rgba(120, 140, 255, 0.3);
}
</style>
""", unsafe_allow_html=True)

accession = st.text_input(
    "UniProt Accession",
    value="P07981"
)

if st.button("Analyse Functional Sites", type="primary"):
    try:
        with st.spinner("Fetching UniProt annotations..."):
            result = get_active_site_analysis(accession)

        st.session_state["active_site_data"] = result
        st.success("Functional site analysis completed!")

    except Exception as error:
        show_error("Analysis failed.", error, show_detail=True)

result = st.session_state.get("active_site_data")

if result:
    st.divider()

    st.subheader(result["protein_name"])
    st.write("**Organism:**", result["organism"])

    active_sites = [
        item for item in result["features"]
        if item["type"] == "Active site"
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric("Sequence Length", result["sequence_length"])
    col2.metric("Catalytic Sites", len(active_sites))
    col3.metric("Total Annotations", len(result["features"]))

    st.divider()

    st.subheader("🧪 Catalytic Residues")

    if active_sites:
        for item in active_sites:
            st.markdown(
                f"**Position {item['start']} — "
                f"{item['residue']} — {item['description']}**"
            )
    else:
        st.info("No active-site annotations found.")

    st.divider()

    st.subheader("📊 All Functional Annotations")

    if result["features"]:
        df = pd.DataFrame([
            {
                "Feature": item["type"],
                "Position": item["start"],
                "Residue": item["residue"],
                "Function": item["description"]
            }
            for item in result["features"]
        ])

        st.dataframe(
            df,
            width="stretch",
            hide_index=True
        )

        from core.pdf_export import Doc, download, user_name

        def _sites_pdf():
            doc = Doc(f"Functional sites · {result['accession']}", f"{len(result['features'])} annotations · {len(active_sites)} catalytic sites",
                      kind="ACTIVE SITE REPORT", user=user_name())
            doc.h("Summary").kv([("UniProt accession", result["accession"]), ("Sequence length", result["sequence_length"]),
                                 ("Catalytic sites", len(active_sites)), ("Total annotations", len(result["features"]))])
            if active_sites:
                doc.h("Catalytic residues").bullets([f"Position {x['start']} · {x['residue']} · {x['description']}" for x in active_sites])
            doc.h("All functional annotations").table(df, ["Feature", "Position", "Residue", "Function"], widths=[34, 22, 22, 104])
            return doc.note("Annotations come from UniProt.")

        download("📄 Download annotations (PDF)", _sites_pdf, f"ORINNCO_{result['accession']}_functional_sites.pdf", key="sites_pdf")
        with st.expander("Spreadsheet file (CSV)"):
            st.download_button(
                "Download Annotations CSV",
                data=df.to_csv(index=False).encode("utf-8"),
                file_name=f"{result['accession']}_functional_sites.csv",
                mime="text/csv"
            )
    else:
        st.info("No functional annotations available.")

    st.divider()

    st.subheader("🧬 Catalytic Residue Positions")

    if active_sites:
        positions = pd.DataFrame([
            {
                "Residue Position": item["start"],
                "Residue": item["residue"],
                "Function": item["description"]
            }
            for item in active_sites
        ])

        st.dataframe(
            positions,
            width="stretch",
            hide_index=True
        )

st.caption("Source: UniProt protein annotations.")
