
import streamlit as st
from core.errors import show_error
import pandas as pd

from services.residue_analyzer import get_residue_analysis

st.set_page_config(
    page_title="Amino Acid Explorer",
    page_icon="🧬",
    layout="wide"
)

st.title("🧬 Amino Acid Composition Explorer")
st.caption("Explore protein sequences and amino acid composition using RCSB PDB data.")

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

pdb_id = st.text_input(
    "Enter PDB ID",
    value="1EG1"
)

if st.button("Analyse Amino Acids", type="primary"):
    try:
        with st.spinner("Analysing protein sequence..."):
            data = get_residue_analysis(pdb_id)

        st.session_state["residue_data"] = data
        st.success("Amino acid analysis completed!")

    except Exception as error:
        show_error("Analysis failed.", error, show_detail=True)

data = st.session_state.get("residue_data")

if data:
    st.divider()

    entities = data["entities"]

    selected_index = st.selectbox(
        "Select protein entity",
        range(len(entities)),
        format_func=lambda i: (
            f"{entities[i]['protein_name']} "
            f"(Entity {entities[i]['entity_id']})"
        )
    )

    protein = entities[selected_index]

    st.subheader(protein["protein_name"])

    col1, col2, col3 = st.columns(3)

    col1.metric("PDB ID", data["pdb_id"])
    col2.metric("Amino Acid Length", protein["length"])
    col3.metric("Chains", ", ".join(protein["chains"]))

    st.divider()

    st.subheader("📊 Amino Acid Composition")

    composition = pd.DataFrame(protein["composition"])
    composition = composition[
        composition["count"] > 0
    ].sort_values("count", ascending=False)

    st.bar_chart(
        composition.set_index("amino_acid")["count"],
        x_label="Amino Acid",
        y_label="Residue Count"
    )

    st.dataframe(
        composition,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("🧬 Protein Sequence")

    sequence = protein["sequence"]

    st.code(
        "\n".join(
            sequence[i:i + 60]
            for i in range(0, len(sequence), 60)
        ),
        language="text"
    )

    st.download_button(
        "⬇️ Download FASTA",
        data=f">{protein['protein_name']}|PDB:{data['pdb_id']}\n" +
             "\n".join(
                 sequence[i:i + 60]
                 for i in range(0, len(sequence), 60)
             ),
        file_name=f"{data['pdb_id']}_protein.fasta",
        mime="text/plain"
    )

    st.download_button(
        "⬇️ Download Composition CSV",
        data=composition.to_csv(index=False).encode("utf-8"),
        file_name=f"{data['pdb_id']}_amino_acid_composition.csv",
        mime="text/csv"
    )

st.divider()
st.caption("Data source: RCSB Protein Data Bank.")
