
from collections import Counter


CODON_TABLE = {
    "UUU": "F", "UUC": "F", "UUA": "L", "UUG": "L",
    "UCU": "S", "UCC": "S", "UCA": "S", "UCG": "S",
    "UAU": "Y", "UAC": "Y", "UAA": "*", "UAG": "*",
    "UGU": "C", "UGC": "C", "UGA": "*", "UGG": "W",

    "CUU": "L", "CUC": "L", "CUA": "L", "CUG": "L",
    "CCU": "P", "CCC": "P", "CCA": "P", "CCG": "P",
    "CAU": "H", "CAC": "H", "CAA": "Q", "CAG": "Q",
    "CGU": "R", "CGC": "R", "CGA": "R", "CGG": "R",

    "AUU": "I", "AUC": "I", "AUA": "I", "AUG": "M",
    "ACU": "T", "ACC": "T", "ACA": "T", "ACG": "T",
    "AAU": "N", "AAC": "N", "AAA": "K", "AAG": "K",
    "AGU": "S", "AGC": "S", "AGA": "R", "AGG": "R",

    "GUU": "V", "GUC": "V", "GUA": "V", "GUG": "V",
    "GCU": "A", "GCC": "A", "GCA": "A", "GCG": "A",
    "GAU": "D", "GAC": "D", "GAA": "E", "GAG": "E",
    "GGU": "G", "GGC": "G", "GGA": "G", "GGG": "G"
}


def clean_sequence(sequence):
    lines = []

    for line in sequence.splitlines():
        line = line.strip()

        if line and not line.startswith(">"):
            lines.append(line)

    return "".join(lines).replace(" ", "").upper()


def validate_sequence(sequence, sequence_type):
    sequence = clean_sequence(sequence)

    if not sequence:
        raise ValueError("Please enter a nucleotide sequence.")

    if sequence_type == "DNA":
        allowed = set("ATGC")
    elif sequence_type == "RNA":
        allowed = set("AUGC")
    else:
        raise ValueError("Select DNA or RNA.")

    invalid = sorted(set(sequence) - allowed)

    if invalid:
        raise ValueError(
            "Invalid nucleotide(s): " + ", ".join(invalid)
        )

    return sequence


def analyze_sequence(sequence, sequence_type):
    sequence = validate_sequence(sequence, sequence_type)

    composition = Counter(sequence)

    total = len(sequence)
    gc_count = composition.get("G", 0) + composition.get("C", 0)

    gc_percentage = round(
        (gc_count / total) * 100, 2
    )

    at_count = (
        composition.get("A", 0)
        + composition.get("T", 0)
        + composition.get("U", 0)
    )

    return {
        "sequence": sequence,
        "type": sequence_type,
        "length": total,
        "composition": dict(composition),
        "gc_count": gc_count,
        "gc_percentage": gc_percentage,
        "at_count": at_count
    }


def reverse_complement(sequence):
    sequence = validate_sequence(sequence, "DNA")

    complement = str.maketrans(
        "ATGC",
        "TACG"
    )

    return sequence.translate(complement)[::-1]


def transcribe_dna_to_rna(sequence):
    sequence = validate_sequence(sequence, "DNA")
    return sequence.replace("T", "U")


def translate_rna(sequence, frame=0):
    sequence = validate_sequence(sequence, "RNA")

    if frame not in (0, 1, 2):
        raise ValueError("Reading frame must be 0, 1 or 2.")

    sequence = sequence[frame:]

    protein = []

    for index in range(0, len(sequence) - 2, 3):
        codon = sequence[index:index + 3]
        amino_acid = CODON_TABLE.get(codon, "X")
        protein.append(amino_acid)

    return "".join(protein)


def get_six_reading_frames(sequence):
    sequence = validate_sequence(sequence, "DNA")

    reverse = reverse_complement(sequence)

    frames = {}

    for frame in range(3):
        frames[f"Forward Frame {frame + 1}"] = translate_rna(
            transcribe_dna_to_rna(sequence), frame
        )

        frames[f"Reverse Frame {frame + 1}"] = translate_rna(
            transcribe_dna_to_rna(reverse), frame
        )

    return frames
