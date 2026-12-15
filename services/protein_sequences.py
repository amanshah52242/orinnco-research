
import requests

BASE_URL = "https://rest.uniprot.org/uniprotkb"
TIMEOUT = 40


def get_protein_sequence(accession):
    accession = (accession or "").strip()

    if not accession:
        raise ValueError("Please provide a UniProt accession ID.")

    response = requests.get(
        f"{BASE_URL}/{accession}.fasta",
        timeout=TIMEOUT,
        headers={"User-Agent": "BioResearch-AI/1.0"}
    )
    response.raise_for_status()

    fasta = response.text.strip()

    if not fasta.startswith(">"):
        raise ValueError("No valid FASTA sequence was returned.")

    lines = fasta.splitlines()
    header = lines[0]
    sequence = "".join(lines[1:]).replace(" ", "").upper()

    if not sequence:
        raise ValueError("The protein sequence is empty.")

    return {
        "accession": accession,
        "header": header,
        "sequence": sequence,
        "length": len(sequence),
        "fasta": fasta,
        "source": "UniProt",
        "url": f"https://www.uniprot.org/uniprotkb/{accession}"
    }


def get_protein_details(accession):
    accession = (accession or "").strip()

    if not accession:
        raise ValueError("Please provide a UniProt accession ID.")

    response = requests.get(
        f"{BASE_URL}/{accession}.json",
        timeout=TIMEOUT,
        headers={"User-Agent": "BioResearch-AI/1.0"}
    )
    response.raise_for_status()

    data = response.json()

    description = data.get("proteinDescription", {})
    recommended = description.get("recommendedName", {})
    protein_name = (
        recommended.get("fullName", {}).get("value")
        or "Name unavailable"
    )

    organism = data.get("organism", {}).get(
        "scientificName", "Unknown"
    )

    genes = data.get("genes", [])
    gene_name = "Not available"

    if genes:
        gene_name = genes[0].get(
            "geneName", {}
        ).get("value", "Not available")

    return {
        "accession": accession,
        "protein_name": protein_name,
        "organism": organism,
        "gene": gene_name,
        "url": f"https://www.uniprot.org/uniprotkb/{accession}"
    }
