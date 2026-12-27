"""Wet lab to bioinformatics: send a teaching sequence from the PCR / gel result into the app's own sequence tools."""
import streamlit as st

KEY = "bio_sample"
MACHINES = {"pcr-machine-thermal-cycler", "real-time-pcr-machine-qpcr", "digital-pcr-machine", "gel-electrophoresis-unit",
            "agarose-gel-electrophoresis-system", "gel-documentation-system", "dna-sequencer"}
SAMPLE = {
    "name": "Human beta-globin (HBB), start of the coding sequence",
    "dna": "ATGGTGCATCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGAGGCCCTGGGCAGGCTGCTGGTGGTCTACCCTTGGACCCAG",
    "uniprot": "P68871", "pdb": "4HHB"}
STEPS = [("app_pages/DNA_RNA_Analyzer.py", "1 · DNA analysis"), ("app_pages/BLAST_Explorer.py", "2 · BLAST search"),
         ("app_pages/Protein_Sequence_Explorer.py", "3 · Protein sequence"), ("app_pages/Protein_Structure_Analysis.py", "4 · 3D structure data")]


def fasta():
    return f">ORINNCO teaching sample | {SAMPLE['name']}\n{SAMPLE['dna']}"


def preset(field, default=""):
    """The sample's value for a tool's input box, or the tool's normal default."""
    return SAMPLE[field] if st.session_state.get(KEY) else default


def send_box(m, prefix):
    """Shown under a finished PCR / gel result."""
    if m["id"] not in MACHINES:
        return
    with st.container(border=True):
        st.markdown("**🧬 Next: from the wet lab to bioinformatics**")
        st.caption(f"Opens the DNA tool with a real reference sequence already filled in: {SAMPLE['name']} ({len(SAMPLE['dna'])} bases). "
                   "It is a teaching sample, not a sequence read from your virtual run.")
        if st.button("Send Sample to Bioinformatics →", key=f"{prefix}_bio_{m['id']}", type="primary"):
            st.session_state[KEY] = True
            for k in ("lab_sel", "exprep_sel"):
                st.session_state.pop(k, None)
            if "machine" in st.query_params:
                del st.query_params["machine"]
            st.switch_page(STEPS[0][0])


def banner(page):
    """On each sequence tool: where the student is in the pipeline, and the next tool."""
    if not st.session_state.get(KEY):
        return
    n = next(i for i, s in enumerate(STEPS) if s[0] == page)
    with st.container(border=True):
        st.markdown(f"**🧬 Teaching sample: {SAMPLE['name']}**")
        st.caption(f"Step {n + 1} of {len(STEPS)}. The box below is already filled in. UniProt {SAMPLE['uniprot']}, PDB {SAMPLE['pdb']}.")
        cols = st.columns(len(STEPS) + 1)
        for i, (path, label) in enumerate(STEPS):
            if cols[i].button(label, key=f"bio_step_{i}", disabled=i == n, use_container_width=True):
                st.switch_page(path)
        if cols[-1].button("✕ Remove sample", key="bio_clear", use_container_width=True):
            st.session_state.pop(KEY, None)
            st.rerun()
