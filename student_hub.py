import streamlit as st

st.title("🎓 Student Learning Hub")
st.caption("Learn the basics, practise with real sequences, test yourself and use everyday lab calculators.")

glossary_tab, practice_tab, quiz_tab, calc_tab = st.tabs(
    ["📖 Glossary", "🧬 Practice Sequences", "📝 Quiz", "🧮 Lab Calculators"]
)

# --------------------------------------------------
# GLOSSARY
# --------------------------------------------------
GLOSSARY = {
    "Allele": "One of two or more versions of a gene found at the same place on a chromosome.",
    "Amino acid": "Building block of proteins. There are 20 standard amino acids.",
    "BLAST": "Basic Local Alignment Search Tool. Finds sequences in databases that are similar to your query.",
    "Codon": "A group of three nucleotides in mRNA that codes for one amino acid or a stop signal.",
    "DNA": "Deoxyribonucleic acid. Double-stranded molecule that stores genetic information using A, T, G and C.",
    "E-value": "In BLAST, the number of hits you would expect by chance. Smaller means more significant.",
    "Enzyme": "A protein that speeds up a chemical reaction without being used up.",
    "Exon": "Part of a gene that remains in the mature mRNA and is usually translated into protein.",
    "FASTA": "Simple text format for sequences. A header line starting with > followed by the sequence.",
    "GC content": "Percentage of G and C bases in DNA. Higher GC usually means a more stable double helix.",
    "Gene": "A DNA segment that carries the instructions to make a functional product, usually a protein.",
    "Genome": "The complete set of DNA in an organism.",
    "Intron": "Part of a gene that is removed from the RNA during splicing.",
    "Mutation": "A change in the DNA sequence.",
    "ORF": "Open Reading Frame. A stretch of DNA that starts with a start codon and ends with a stop codon.",
    "PCR": "Polymerase Chain Reaction. A method to copy a selected DNA region millions of times.",
    "PDB": "Protein Data Bank. Public database of 3D protein and nucleic acid structures.",
    "Primer": "A short DNA strand that gives DNA polymerase a starting point during PCR.",
    "Promoter": "DNA region where RNA polymerase binds to start transcription.",
    "Protein": "A chain of amino acids that folds into a 3D shape and performs a job in the cell.",
    "Restriction enzyme": "An enzyme that cuts DNA at a specific short sequence.",
    "RNA": "Ribonucleic acid. Usually single-stranded and uses U instead of T.",
    "Sequence alignment": "Lining up sequences to find regions of similarity.",
    "Transcription": "Copying DNA into RNA.",
    "Translation": "Reading mRNA codons to build a protein.",
    "UniProt": "Public database of protein sequences and functional information.",
}

from pathlib import Path

GLOSSARY_EXAMPLES = {
    "Allele": "The ABO blood group gene has A, B and O alleles.",
    "Amino acid": "Glycine (G), Alanine (A) and Leucine (L) are amino acids.",
    "BLAST": "Paste an unknown DNA sequence and BLAST tells you it matches E. coli lacZ.",
    "Codon": "AUG codes for Methionine and is the start codon. UAA, UAG and UGA are stop codons.",
    "DNA": "5'-ATGCGTAC-3' pairs with 3'-TACGCATG-5'.",
    "E-value": "An E-value of 1e-50 is a very strong match; 5 is likely just chance.",
    "Enzyme": "Amylase breaks starch into sugars in your saliva.",
    "Exon": "The human beta-globin gene has 3 exons.",
    "FASTA": ">my_gene\nATGCGTACGTTAG",
    "GC content": "ATGCGC has 4 G/C out of 6 bases, so GC content = 66.7%.",
    "Gene": "The INS gene carries the instructions to make insulin.",
    "Genome": "The human genome has about 3.1 billion base pairs.",
    "Intron": "Introns are spliced out of pre-mRNA before it leaves the nucleus.",
    "Mutation": "Changing GAG to GTG in the beta-globin gene causes sickle cell disease.",
    "ORF": "ATG AAA CCC GGG TAA is a short ORF: start, 3 codons, stop.",
    "PCR": "Copying a COVID-19 gene region to detect the virus in a test.",
    "PDB": "PDB ID 1HHO is the 3D structure of human haemoglobin.",
    "Primer": "A 20-base primer like 5'-AGAGTTTGATCCTGGCTCAG-3' is used for 16S rRNA PCR.",
    "Promoter": "The TATA box is a common promoter element about 25 bases before the start site.",
    "Protein": "Haemoglobin is a protein that carries oxygen in blood.",
    "Restriction enzyme": "EcoRI cuts DNA at the sequence GAATTC.",
    "RNA": "DNA ATGC becomes RNA AUGC.",
    "Sequence alignment": "ACGT-A and ACGTTA aligned show one gap.",
    "Transcription": "DNA template TACG gives mRNA AUGC.",
    "Translation": "mRNA AUG GCU UAA gives Met-Ala, then stop.",
    "UniProt": "UniProt ID P69905 is human haemoglobin alpha.",
}

GLOSSARY_TOOLS = {
    "BLAST": ("app_pages/BLAST_Explorer.py", "BLAST Explorer"),
    "E-value": ("app_pages/BLAST_Explorer.py", "BLAST Explorer"),
    "Sequence alignment": ("app_pages/BLAST_Explorer.py", "BLAST Explorer"),
    "DNA": ("app_pages/DNA_RNA_Analyzer.py", "DNA / RNA Analyzer"),
    "RNA": ("app_pages/DNA_RNA_Analyzer.py", "DNA / RNA Analyzer"),
    "GC content": ("app_pages/DNA_RNA_Analyzer.py", "DNA / RNA Analyzer"),
    "Codon": ("app_pages/DNA_RNA_Analyzer.py", "DNA / RNA Analyzer"),
    "Transcription": ("app_pages/DNA_RNA_Analyzer.py", "DNA / RNA Analyzer"),
    "Translation": ("app_pages/DNA_RNA_Analyzer.py", "DNA / RNA Analyzer"),
    "ORF": ("app_pages/DNA_RNA_Analyzer.py", "DNA / RNA Analyzer"),
    "Amino acid": ("app_pages/Amino_Acid_Explorer.py", "Amino Acid Explorer"),
    "Protein": ("app_pages/Protein_Sequence_Explorer.py", "Protein Sequence Explorer"),
    "UniProt": ("app_pages/Protein_Sequence_Explorer.py", "Protein Sequence Explorer"),
    "PDB": ("app_pages/Protein_3D_Structure_Explorer.py", "Protein 3D Structure"),
}

with glossary_tab:
    term = st.text_input("Search a term", placeholder="Example: codon, BLAST, PCR")
    matches = {
        k: v for k, v in GLOSSARY.items()
        if term.strip().lower() in k.lower() or term.strip().lower() in v.lower()
    }
    st.caption(f"{len(matches)} of {len(GLOSSARY)} terms")
    # GLOSSARY_CLICK_BLOCK
    for name, meaning in sorted(matches.items()):
        with st.expander(f"**{name}**", expanded=bool(term.strip())):
            st.write(meaning)
            example = GLOSSARY_EXAMPLES.get(name)
            if example:
                st.info(f"Example: {example}")
            tool = GLOSSARY_TOOLS.get(name)
            if tool and Path(tool[0]).exists():
                st.page_link(tool[0], label=f"Try it: {tool[1]}")

# --------------------------------------------------
# PRACTICE SEQUENCES
# --------------------------------------------------
SAMPLES = [
    {
        "name": "Human insulin (protein, chain B)",
        "type": "Protein",
        "seq": "FVNQHLCGSHLVEALYLVCGERGFFYTPKT",
        "try": "Paste into Protein Sequence Explorer or BLAST (protein) to find insulin in other species.",
    },
    {
        "name": "GFP chromophore region (protein)",
        "type": "Protein",
        "seq": "MSKGEELFTGVVPILVELDGDVNGHKFSVSGEGEGDATYGKLTLKFICTTGKLPVPWPTLVTTFSYGVQCFS",
        "try": "BLAST it and see how many fluorescent proteins come up.",
    },
    {
        "name": "Short DNA with an open reading frame",
        "type": "DNA",
        "seq": "ATGGCTAGCAAAGGAGAAGAACTTTTCACTGGAGTTGTCCCAATTCTTGTTGAATTAGATGGTGATGTTAATGGGCACAAATTTTCTGTCAGTGGAGAGGGTGAAGGTGATGCTACATACGGAAAGCTTACCTAA",
        "try": "Use the DNA RNA Analyzer to find GC content and translate it.",
    },
    {
        "name": "16S rRNA fragment (bacteria)",
        "type": "DNA",
        "seq": "AGAGTTTGATCCTGGCTCAGATTGAACGCTGGCGGCAGGCCTAACACATGCAAGTCGAACGGTAACAGGAAGAAGCTTGCTTCTTTGCTGACGAGTGGCGGACGGGTGAGTAATGTCTGGGAAACTGCCTGATGGAGGGGGATAACTACTGGAAACGGTAGCTAATACCGCATAACGTCGCAAGACCAAAGAGGGGGACC",
        "try": "BLAST (nucleotide) it to identify the bacterium. This is how microbiologists identify species.",
    },
]

with practice_tab:
    st.write("Copy a sequence (use the copy icon on the box), then open the suggested tool from ☰ Menu.")
    for sample in SAMPLES:
        with st.container(border=True):
            st.markdown(f"**{sample['name']}** · {sample['type']} · {len(sample['seq'])} residues")
            st.code(sample["seq"], language=None, wrap_lines=True)
            st.caption("Try this: " + sample["try"])

# --------------------------------------------------
# QUIZ
# --------------------------------------------------
QUIZ = [
    ("Which base is found in RNA but not in DNA?", ["Thymine", "Uracil", "Guanine", "Cytosine"], "Uracil"),
    ("How many nucleotides make one codon?", ["2", "3", "4", "64"], "3"),
    ("Which codon is the usual start codon?", ["UAA", "AUG", "UGA", "GGC"], "AUG"),
    ("In BLAST results, a better match usually has...", ["A larger E-value", "A smaller E-value", "No E-value", "An E-value of 1"], "A smaller E-value"),
    ("Which database stores 3D protein structures?", ["PDB", "PubMed", "GenBank", "KEGG"], "PDB"),
    ("What does PCR do?", ["Cuts DNA", "Copies a DNA region many times", "Translates RNA", "Sequences proteins"], "Copies a DNA region many times"),
    ("Which file format starts with a '>' header line?", ["CSV", "PDB", "FASTA", "JSON"], "FASTA"),
    ("Removing introns from RNA is called...", ["Translation", "Replication", "Splicing", "Mutation"], "Splicing"),
]

with quiz_tab:
    st.write("Answer all questions, then press **Check my answers**.")
    with st.form("student_quiz"):
        answers = []
        for number, (question, options, _) in enumerate(QUIZ, 1):
            answers.append(st.radio(f"{number}. {question}", options, index=None, key=f"quiz_{number}"))
        checked = st.form_submit_button("Check my answers", type="primary")

    if checked:
        score = sum(1 for given, (_, _, right) in zip(answers, QUIZ) if given == right)
        st.metric("Your score", f"{score} / {len(QUIZ)}")
        if score == len(QUIZ):
            st.success("Perfect score. Great work.")
        for number, (given, (question, _, right)) in enumerate(zip(answers, QUIZ), 1):
            if given != right:
                st.write(f"**{number}.** {question} Correct answer: **{right}**")

# --------------------------------------------------
# LAB CALCULATORS
# --------------------------------------------------
with calc_tab:
    st.subheader("Dilution (C1 × V1 = C2 × V2)")
    c1, c2, v2 = st.columns(3)
    stock = c1.number_input("Stock concentration (C1)", min_value=0.0, value=10.0)
    final = c2.number_input("Final concentration (C2)", min_value=0.0, value=1.0)
    volume = v2.number_input("Final volume (V2, mL)", min_value=0.0, value=100.0)
    if stock > 0:
        needed = final * volume / stock
        st.info(f"Take **{needed:.3f} mL** of stock and add **{volume - needed:.3f} mL** of diluent.")

    st.divider()
    st.subheader("Molarity: mass needed")
    m1, m2, m3 = st.columns(3)
    mw = m1.number_input("Molecular weight (g/mol)", min_value=0.0, value=58.44)
    molarity = m2.number_input("Desired molarity (M)", min_value=0.0, value=0.5)
    litres = m3.number_input("Volume (L)", min_value=0.0, value=1.0)
    st.info(f"Weigh **{mw * molarity * litres:.3f} g** and make up to {litres} L.")

    st.divider()
    st.subheader("DNA concentration from A260")
    a1, a2, a3 = st.columns(3)
    a260 = a1.number_input("A260 reading", min_value=0.0, value=0.5)
    dilution = a2.number_input("Dilution factor", min_value=1.0, value=1.0)
    kind = a3.selectbox("Sample type", ["dsDNA (50)", "ssDNA (33)", "RNA (40)"])
    factor = {"dsDNA (50)": 50, "ssDNA (33)": 33, "RNA (40)": 40}[kind]
    st.info(f"Concentration ≈ **{a260 * dilution * factor:.1f} ng/µL**")

    st.divider()
    st.subheader("Primer melting temperature (Tm)")
    primer = st.text_input("Primer sequence (DNA)", value="AGAGTTTGATCCTGGCTCAG").upper().replace(" ", "")
    if primer and set(primer) <= set("ATGC"):
        gc = primer.count("G") + primer.count("C")
        at = primer.count("A") + primer.count("T")
        if len(primer) < 14:
            tm = 2 * at + 4 * gc
            rule = "Wallace rule"
        else:
            tm = 64.9 + 41 * (gc - 16.4) / len(primer)
            rule = "basic GC formula"
        st.info(f"Length {len(primer)} · GC {100 * gc / len(primer):.1f}% · Tm ≈ **{tm:.1f} °C** ({rule})")
    elif primer:
        st.warning("Use only the letters A, T, G and C.")
