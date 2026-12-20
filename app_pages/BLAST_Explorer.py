
import streamlit as st
from core.errors import show_error
import pandas as pd

from services.blast_search import submit_blast, fetch_blast_results
from core.blast_manager import (
    save_blast_results,
    get_saved_blast_results,
    search_saved_blast_results
)

st.set_page_config(
    page_title="BLAST Explorer | BioResearch AI",
    page_icon="🧬",
    layout="wide"
)

st.title("🧬 BLAST Sequence Similarity Explorer")

from core.billing import require_researcher  # noqa: E402
require_researcher("BLAST Explorer")
st.caption("NCBI sequence similarity search and research library")

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0b1020, #151638);
}
div[data-testid="stMetric"] {
    background: #20264a;
    padding: 16px;
    border-radius: 12px;
    border: 1px solid #424b80;
}
</style>
""", unsafe_allow_html=True)

tab1, tab2 = st.tabs([
    "🔬 BLAST Search",
    "📚 BLAST Research Library"
])

with tab1:

    st.subheader("Sequence Search")

    program_label = st.selectbox(
        "Sequence Type",
        ["DNA / Nucleotide (BLASTN)", "Protein (BLASTP)"]
    )

    program = "blastn" if program_label.startswith("DNA") else "blastp"
    database = "nt" if program == "blastn" else "nr"

    st.info(f"NCBI Database: {database}")

    sequence = st.text_area(
        "Paste biological sequence",
        height=160,
        placeholder="Paste DNA or protein sequence..."
    )

    if st.button("🚀 Submit BLAST Search", type="primary"):

        if not sequence.strip():
            st.warning("Enter a sequence first.")

        else:
            with st.spinner("Submitting to NCBI..."):
                try:
                    job = submit_blast(
                        sequence,
                        program=program,
                        database=database
                    )

                    st.session_state["blast_job"] = job
                    st.session_state.pop("blast_results", None)

                    st.success("BLAST search submitted!")

                except Exception as error:
                    show_error("BLAST submission failed", error, show_detail=True)

    job = st.session_state.get("blast_job")

    if job:

        st.divider()
        st.subheader("BLAST Job Information")

        col1, col2, col3 = st.columns(3)

        col1.metric("Request ID", job["rid"])
        col2.metric("Sequence Length", job["sequence_length"])
        col3.metric("Estimated Wait", f"{job['estimated_seconds']} sec")

        st.markdown(
            f"[Open NCBI BLAST Job ↗]"
            f"(https://blast.ncbi.nlm.nih.gov/Blast.cgi?CMD=Get&RID={job['rid']})"
        )

        if st.button("📥 Retrieve BLAST Results"):

            with st.spinner("Waiting for NCBI results..."):

                try:
                    results = fetch_blast_results(job["rid"])
                    st.session_state["blast_results"] = results

                    st.success(
                        f"Retrieved {len(results)} matches."
                    )

                except Exception as error:
                    show_error("Could not get the BLAST results.", error)

    results = st.session_state.get("blast_results")

    if results is not None:

        st.divider()
        st.subheader("Sequence Similarity Results")

        if results:

            df = pd.DataFrame(results)

            columns = [
                "title",
                "accession",
                "identity",
                "query_coverage",
                "evalue",
                "bit_score"
            ]

            st.dataframe(
                df[columns],
                width="stretch",
                hide_index=True
            )

            if st.button("💾 Save Results to Research Library"):

                try:
                    count = save_blast_results(job, results)

                    st.success(
                        f"{count} new matches saved successfully!"
                    )

                except Exception as error:
                    show_error("Could not save the results.", error)

            st.download_button(
                "⬇️ Download CSV",
                df.to_csv(index=False).encode("utf-8"),
                file_name="blast_results.csv",
                mime="text/csv"
            )

        else:
            st.info("No matching sequences found.")

with tab2:

    st.subheader("📚 Saved BLAST Research")

    keyword = st.text_input(
        "Search saved matches",
        placeholder="Search accession, title or request ID..."
    )

    try:
        if keyword.strip():
            saved = search_saved_blast_results(keyword)
        else:
            saved = get_saved_blast_results()

        if saved:

            st.metric("Saved Matches", len(saved))

            library_df = pd.DataFrame(saved)

            st.dataframe(
                library_df,
                width="stretch",
                hide_index=True
            )

            st.download_button(
                "⬇️ Export Research Library",
                library_df.to_csv(index=False).encode("utf-8"),
                file_name="blast_research_library.csv",
                mime="text/csv"
            )

        else:
            st.info("No saved BLAST matches yet.")

    except Exception as error:
        show_error("Your saved BLAST results could not be loaded.", error)

st.divider()
st.caption("BioResearch AI | NCBI BLAST Research Workspace")
