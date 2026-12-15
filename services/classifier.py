
from config.settings import SCIENTIFIC_FIELDS


def classify_research(title="", abstract="", keywords=""):
    """
    Classifies a scientific research paper
    into one or more life-science fields.
    """

    text = f"{title} {abstract} {keywords}".lower()

    field_scores = {}

    field_keywords = {
        "Biochemistry": [
            "enzyme", "protein", "metabolism",
            "amino acid", "carbohydrate", "lipid",
            "cellulase", "biochemical"
        ],

        "Microbiology": [
            "bacteria", "bacterial", "microorganism",
            "microbial", "fungus", "fungi",
            "virus", "yeast", "pathogen"
        ],

        "Biotechnology": [
            "fermentation", "bioprocess",
            "genetic engineering", "industrial production",
            "biotechnology", "recombinant",
            "agricultural waste"
        ],

        "Molecular Biology": [
            "dna", "rna", "gene expression",
            "polymerase chain reaction", "pcr",
            "genetic sequence", "molecular"
        ],

        "Bioinformatics": [
            "bioinformatics", "genome",
            "genomics", "proteomics",
            "sequence analysis", "computational biology"
        ],

        "Cell Biology": [
            "cell division", "cell signalling",
            "cell membrane", "organelle",
            "apoptosis", "cell cycle"
        ],

        "Immunology": [
            "antibody", "antigen", "immune response",
            "immunity", "vaccine", "immunological"
        ],

        "Neuroscience": [
            "neuron", "neural", "brain",
            "neurotransmitter", "neuroscience",
            "nervous system"
        ]
    }

    for field, terms in field_keywords.items():
        score = sum(
            text.count(term)
            for term in terms
        )

        if score > 0:
            field_scores[field] = score

    if not field_scores:
        return {
            "primary_field": "Unclassified",
            "related_fields": [],
            "confidence": "Low",
            "scores": {}
        }

    ranked_fields = sorted(
        field_scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    primary_field = ranked_fields[0][0]

    related_fields = [
        field for field, score in ranked_fields[1:]
        if score >= 1
    ]

    total_score = sum(field_scores.values())
    confidence_ratio = field_scores[primary_field] / total_score

    if confidence_ratio >= 0.70:
        confidence = "High"
    elif confidence_ratio >= 0.45:
        confidence = "Medium"
    else:
        confidence = "Low"

    return {
        "primary_field": primary_field,
        "related_fields": related_fields,
        "confidence": confidence,
        "scores": field_scores
    }
