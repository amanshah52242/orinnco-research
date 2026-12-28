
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

from core.billing import require_research_access  # noqa: E402
require_research_access("DNA & RNA Analyzer")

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

from core import bio_handoff  # noqa: E402
bio_handoff.banner("app_pages/DNA_RNA_Analyzer.py")

sequence_type = st.radio(
    "Select sequence type",
    ["DNA", "RNA"],
    horizontal=True
)

uploaded_file = st.file_uploader(
    "Upload FASTA or TXT file",
    type=["fasta", "fa", "txt"]
)

default_sequence = bio_handoff.preset("dna", "ATGGCCATTGTAATGGGCCGCTGAAAGGGTGCCCGATAG")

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
        width="stretch",
        hide_index=True
    )

    st.bar_chart({
        row["Nucleotide"]: row["Count"]
        for row in composition_rows
    })

    from core.pdf_export import Doc, download, user_name

    def _seq_doc(title, seq_text, label, kind="SEQUENCE"):
        doc = Doc(title, f"From a {result['length']} nt {sequence_type} sequence · GC {result['gc_percentage']}%", kind=kind, user=user_name())
        doc.seq(sequence, "Input sequence").seq(seq_text, label)
        return doc.note("Translation uses the standard genetic code. Reading frames are computational translations, "
                        "not confirmation of a biologically expressed protein.")

    def _full_report():
        doc = Doc(f"{sequence_type} sequence analysis", f"{result['length']} nucleotides analysed with ORINNCO", kind="SEQUENCE ANALYSIS", user=user_name())
        doc.h("Input sequence").seq(sequence)
        doc.h("Sequence statistics").kv([("Sequence type", sequence_type), ("Length", f"{result['length']} nt"),
                                         ("GC content", f"{result['gc_percentage']}%"), ("GC nucleotides", result["gc_count"])])
        doc.h("Nucleotide composition").table(composition_rows, ["Nucleotide", "Count", "Percentage"], widths=[60, 60, 62])
        if sequence_type == "DNA":
            doc.h("Reverse complement").seq(reverse_complement(sequence))
            doc.h("DNA to RNA transcription").seq(transcribe_dna_to_rna(sequence))
            doc.h("Six reading frames translation")
            for name, prot in get_six_reading_frames(sequence).items():
                doc.seq(prot, name)
        else:
            from services.sequence_analyzer import translate_rna
            doc.h("RNA translation")
            for fr in (0, 1, 2):
                doc.seq(translate_rna(sequence, fr), f"Frame {fr + 1}")
        return doc.note("Translation uses the standard genetic code. Reading frames are computational translations, "
                        "not confirmation of a biologically expressed protein.")

    download("📄 Download full analysis report (PDF)", _full_report, f"ORINNCO_{sequence_type}_analysis.pdf",
             key="dna_full_pdf", type="primary")

    st.divider()

    if sequence_type == "DNA":

        st.subheader("🔁 Reverse Complement")

        reverse = reverse_complement(sequence)

        st.code(reverse, language="text")

        download("⬇️ Reverse complement (PDF)", lambda: _seq_doc("Reverse complement", reverse, "Reverse complement (5' to 3')"),
                 "ORINNCO_reverse_complement.pdf", key="dna_rc_pdf")

        st.subheader("🧬 DNA to RNA Transcription")

        rna = transcribe_dna_to_rna(sequence)

        st.code(rna, language="text")

        download("⬇️ RNA sequence (PDF)", lambda: _seq_doc("DNA to RNA transcription", rna, "Transcribed RNA"),
                 "ORINNCO_transcribed_RNA.pdf", key="dna_rna_pdf")

        st.divider()
        st.subheader("🧫 Six Reading Frames Translation")

        frames = get_six_reading_frames(sequence)

        for frame_name, protein in frames.items():

            with st.expander(frame_name):
                st.code(protein, language="text")

                download(f"⬇️ {frame_name} (PDF)",
                         lambda frame_name=frame_name, protein=protein: _seq_doc(f"Translation · {frame_name}", protein, f"{frame_name} (amino acids)", "TRANSLATION"),
                         "ORINNCO_" + frame_name.replace(" ", "_") + ".pdf", key=frame_name)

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

        download("⬇️ Protein sequence (PDF)",
                 lambda: _seq_doc(f"RNA translation · Frame {frame + 1}", protein, "Translated amino acid sequence", "TRANSLATION"),
                 "ORINNCO_translated_protein.pdf", key="rna_prot_pdf")

    st.caption(
        "Translation uses the standard genetic code. "
        "Reading frames are computational translations, "
        "not confirmation of a biologically expressed protein."
    )

st.divider()
st.caption("BioResearch AI | DNA & RNA Research Tools")
