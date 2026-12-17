
import streamlit as st

from services.sequence_analyzer import (
    analyze_sequence,
    reverse_complement,
    transcribe_dna_to_rna,
    get_six_reading_frames,
    validate_sequence
)

st.set_page_config(
    page_title="DNA & RNA Analyzer | BioResearch AI",
    page_icon="🧬",
    layout="wide"
)

st.title("🧬 DNA & RNA Sequence Analyzer")
st.caption("Nucleotide analysis, transcription, reverse complement and translation.")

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

sequence_type = st.radio(
    "Select sequence type",
    ["DNA", "RNA"],
    horizontal=True
)

uploaded_file = st.file_uploader(
    "Upload FASTA or TXT file",
    type=["fasta", "fa", "txt"]
)

default_sequence = "ATGGCCATTGTAATGGGCCGCTGAAAGGGTGCCCGATAG"

if uploaded_file:
    try:
        default_sequence = uploaded_file.getvalue().decode("utf-8")
    except UnicodeDecodeError:
        st.error("File must contain valid UTF-8 text.")

sequence_input = st.text_area(
    "Enter nucleotide sequence",
    value=default_sequence,
    height=150,
    placeholder="Paste your DNA or RNA sequence here..."
)

if st.button("🔬 Analyze Sequence", type="primary"):

    try:
        result = analyze_sequence(
            sequence_input,
            sequence_type
        )

        st.session_state["dna_analysis"] = result

        st.success("Sequence analyzed successfully!")

    except ValueError as error:
        st.error(str(error))

result = st.session_state.get("dna_analysis")

if result and result["type"] == sequence_type:

    sequence = result["sequence"]

    st.divider()
    st.subheader("📊 Sequence Statistics")

    col1, col2, col3 = st.columns(3)

    col1.metric("Sequence Length", f"{result['length']} nt")
    col2.metric("GC Content", f"{result['gc_percentage']}%")
    col3.metric("GC Nucleotides", result["gc_count"])

    st.subheader("🧪 Nucleotide Composition")

    nucleotides = (
        ["A", "T", "G", "C"]
        if sequence_type == "DNA"
        else ["A", "U", "G", "C"]
    )

    composition_rows = []

    for nucleotide in nucleotides:
        count = result["composition"].get(nucleotide, 0)

        composition_rows.append({
            "Nucleotide": nucleotide,
            "Count": count,
            "Percentage": round(
                count / result["length"] * 100, 2
            )
        })

    st.dataframe(
        composition_rows,
        use_container_width=True,
        hide_index=True
    )

    st.bar_chart({
        row["Nucleotide"]: row["Count"]
        for row in composition_rows
    })

    st.divider()

    if sequence_type == "DNA":

        st.subheader("🔁 Reverse Complement")

        reverse = reverse_complement(sequence)

        st.code(reverse, language="text")

        st.download_button(
            "Download Reverse Complement",
            reverse,
            file_name="reverse_complement.txt"
        )

        st.subheader("🧬 DNA to RNA Transcription")

        rna = transcribe_dna_to_rna(sequence)

        st.code(rna, language="text")

        st.download_button(
            "Download RNA Sequence",
            rna,
            file_name="transcribed_rna.txt"
        )

        st.divider()
        st.subheader("🧫 Six Reading Frames Translation")

        frames = get_six_reading_frames(sequence)

        for frame_name, protein in frames.items():

            with st.expander(frame_name):
                st.code(protein, language="text")

                st.download_button(
                    f"Download {frame_name}",
                    protein,
                    file_name=frame_name.replace(" ", "_") + ".txt",
                    key=frame_name
                )

    else:

        st.subheader("🧬 RNA Translation")

        frame = st.selectbox(
            "Select reading frame",
            [0, 1, 2],
            format_func=lambda x: f"Frame {x + 1}"
        )

        from services.sequence_analyzer import translate_rna

        protein = translate_rna(sequence, frame)

        st.write("**Translated amino acid sequence:**")
        st.code(protein, language="text")

        st.download_button(
            "Download Protein Sequence",
            protein,
            file_name="translated_protein.txt"
        )

    st.caption(
        "Translation uses the standard genetic code. "
        "Reading frames are computational translations, "
        "not confirmation of a biologically expressed protein."
    )

st.divider()
st.caption("BioResearch AI | DNA & RNA Research Tools")
