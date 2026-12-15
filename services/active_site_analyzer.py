
import requests

UNIPROT_URL = "https://rest.uniprot.org/uniprotkb"
TIMEOUT = 40

TARGET_FEATURES = {
    "Active site",
    "Binding site",
    "Site",
    "Metal ion-binding site"
}


def get_active_site_analysis(accession="P07981"):
    accession = (accession or "").strip().upper()

    if not accession:
        raise ValueError("Enter a UniProt accession.")

    response = requests.get(
        f"{UNIPROT_URL}/{accession}.json",
        timeout=TIMEOUT,
        headers={"User-Agent": "BioResearch-AI/1.0"}
    )
    response.raise_for_status()

    data = response.json()

    protein_name = (
        data.get("proteinDescription", {})
        .get("recommendedName", {})
        .get("fullName", {})
        .get("value", "Unknown protein")
    )

    organism = data.get("organism", {}).get(
        "scientificName", "Unknown organism"
    )

    sequence = data.get("sequence", {}).get("value", "")

    features = []

    for feature in data.get("features", []):
        feature_type = feature.get("type", "")

        if feature_type not in TARGET_FEATURES:
            continue

        location = feature.get("location", {})
        start = location.get("start", {}).get("value")
        end = location.get("end", {}).get("value")

        if not isinstance(start, int):
            continue

        if not isinstance(end, int):
            end = start

        residue = (
            sequence[start - 1]
            if 1 <= start <= len(sequence)
            else "Unknown"
        )

        features.append({
            "type": feature_type,
            "start": start,
            "end": end,
            "residue": residue,
            "description": feature.get(
                "description", "No description"
            ),
            "evidence": feature.get("evidences", [])
        })

    return {
        "accession": accession,
        "protein_name": protein_name,
        "organism": organism,
        "sequence_length": len(sequence),
        "sequence": sequence,
        "features": features,
        "source": "UniProt"
    }
