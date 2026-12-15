
from pathlib import Path

# ORINNCO Research - Central Configuration

APP_NAME = "ORINNCO Research"
BRAND_NAME = "ORINNCO"
APP_TAGLINE = "Research Beyond Boundaries."
APP_VERSION = "0.4.0"
APP_MODE = "Personal Research"

# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
EXPORT_DIR = BASE_DIR / "exports"
ASSETS_DIR = BASE_DIR / "assets"

# Keep the existing database location to protect saved data
DATABASE_PATH = DATA_DIR / "bioresearch.db"

# Scientific disciplines
SCIENTIFIC_FIELDS = {
    "Biochemistry": [
        "Enzymes", "Proteins", "Metabolism",
        "Clinical Biochemistry", "Carbohydrates", "Lipids"
    ],
    "Microbiology": [
        "Bacteriology", "Virology", "Mycology",
        "Microbial Genetics", "Industrial Microbiology"
    ],
    "Biotechnology": [
        "Genetic Engineering", "Fermentation",
        "Bioprocess Engineering", "Industrial Biotechnology",
        "Plant Biotechnology"
    ],
    "Molecular Biology": [
        "DNA", "RNA", "Gene Expression", "PCR",
        "Molecular Genetics"
    ],
    "Bioinformatics": [
        "Genomics", "Proteomics", "Sequence Analysis",
        "Computational Biology"
    ],
    "Cell Biology": [
        "Cell Structure", "Cell Signalling",
        "Cell Division", "Cancer Biology"
    ],
    "Immunology": [
        "Immune System", "Antibodies", "Vaccines",
        "Immunological Techniques"
    ],
    "Neuroscience": [
        "Neurobiology", "Neurochemistry", "Brain Research"
    ]
}

# Literature search provider
EUROPE_PMC_URL = (
    "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
)

REQUEST_TIMEOUT = 60
DEFAULT_PAGE_SIZE = 10

# Create required directories
DATA_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
ASSETS_DIR.mkdir(parents=True, exist_ok=True)
