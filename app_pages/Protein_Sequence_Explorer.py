
import streamlit as st
from core.errors import show_error
import pandas as pd
from collections import Counter

from services.protein_sequences import (
    get_protein_sequence,
    get_protein_details
)


st.set_page_config(
    page_title="Protein Sequence Explorer | BioResearch AI",
    page_icon="🧬",
    layout="wide"
)

st.title("🧬 Protein Sequence Explorer")
st.caption("Retrieve, explore and export real protein sequences from UniProt.")

from core.billing import require_research_access  # noqa: E402
require_research_access("Protein Sequence Explorer")

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0b1020, #151638);
}
div[data-testid="stMetric"] {
    background: #20264a;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #424b80;
}
.sequence-box {
    background: #10182e;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #39466e;
    color: #8de4ff;
    font-family: monospace;
    overflow-wrap: anywhere;
}
</style>
""", unsafe_allow_html=True)

from core import bio_handoff  # noqa: E402
bio_handoff.banner("app_pages/Protein_Sequence_Explorer.py")

st.subheader("Search protein by UniProt accession")

accession = st.text_input(
    "UniProt Accession ID",
    value=bio_handoff.preset("uniprot", "P26222"),
    placeholder="Example: P26222"
)

if st.button("🔍 Retrieve Protein Sequence", type="primary"):
    if not accession.strip():
        st.warning("Please enter a UniProt accession ID.")
    else:
        with st.spinner("Retrieving protein data from UniProt..."):
            try:
                sequence_data = get_protein_sequence(accession)
                details = get_protein_details(accession)

                st.session_state["protein_sequence_data"] = sequence_data
                st.session_state["protein_details"] = details

            except Exception as error:
                st.session_state.pop("protein_sequence_data", None)
                st.session_state.pop("protein_details", None)
                show_error("Could not get this protein", error, show_detail=True)

sequence_data = st.session_state.get("protein_sequence_data")
details = st.session_state.get("protein_details")

if sequence_data and details:

    st.divider()
    st.subheader("Protein Information")

    st.markdown(f"### {details['protein_name']}")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Sequence Length", f"{sequence_data['length']} aa")

    with col2:
        st.metric("Accession", details["accession"])

    with col3:
        st.metric("Unique Amino Acids", len(set(sequence_data["sequence"])))

    st.write("**Organism:**", details["organism"])
    st.write("**Gene:**", details["gene"])
    st.write("**Database:** UniProt")

    st.markdown(
        f"[Open UniProt Record ↗]({sequence_data['url']})"
    )

    st.divider()
    st.subheader("Amino Acid Sequence")

    sequence = sequence_data["sequence"]

    formatted_sequence = "\n".join(
        sequence[i:i + 60]
        for i in range(0, len(sequence), 60)
    )

    st.code(formatted_sequence, language="text")

    from core.pdf_export import Doc, download, user_name

    def _protein_pdf():
        comp = Counter(sequence)
        rows = [{"Amino acid": a, "Count": c, "Percentage": round(c / len(sequence) * 100, 2)} for a, c in sorted(comp.items())]
        doc = Doc(details["protein_name"], f"UniProt {details['accession']} · {details['organism']} · {sequence_data['length']} amino acids",
                  kind="PROTEIN REPORT", user=user_name())
        doc.h("Protein information").kv([("Protein", details["protein_name"]), ("UniProt accession", details["accession"]),
                                         ("Organism", details["organism"]), ("Gene", details["gene"]),
                                         ("Length", f"{sequence_data['length']} aa"), ("Unique amino acids", len(set(sequence))),
                                         ("UniProt record", sequence_data["url"])])
        doc.h("Amino acid sequence").seq(sequence)
        doc.h("Amino acid composition").table(rows, ["Amino acid", "Count", "Percentage"], widths=[60, 60, 62])
        return doc.note("Sequence and annotations from UniProt. Composition calculated by ORINNCO.")

    download("📄 Download protein report (PDF)", _protein_pdf, f"ORINNCO_{details['accession']}_protein.pdf", key="prot_pdf", type="primary")
    with st.expander("FASTA file (for BLAST and other software)"):
        st.download_button(
            label="⬇️ Download FASTA File",
            data=sequence_data["fasta"],
            file_name=f"{details['accession']}.fasta",
            mime="text/plain"
        )

    st.divider()
    st.subheader("Amino Acid Composition")

    composition = Counter(sequence)

    composition_data = pd.DataFrame(
        [
            {
                "Amino Acid": amino_acid,
                "Count": count,
                "Percentage": round(
                    count / len(sequence) * 100, 2
                )
            }
            for amino_acid, count in sorted(composition.items())
        ]
    )

    col1, col2 = st.columns(2)

    with col1:
        st.dataframe(
            composition_data,
            width="stretch",
            hide_index=True
        )

    with col2:
        st.bar_chart(
            composition_data.set_index("Amino Acid")["Count"]
        )

    st.caption(
        "Sequence and protein annotations are retrieved from UniProt. "
        "Amino acid composition is calculated locally."
    )

else:
    st.info(
        "Enter a UniProt accession ID and retrieve a protein to begin."
    )

st.divider()
st.caption("BioResearch AI | Protein Sequence Explorer")
