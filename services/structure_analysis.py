
import requests

BASE_URL = "https://data.rcsb.org/rest/v1/core"
TIMEOUT = 40


def analyze_structure(pdb_id):
    pdb_id = (pdb_id or "").strip().upper()

    if len(pdb_id) != 4:
        raise ValueError("Enter a valid four-character PDB ID.")

    response = requests.get(
        f"{BASE_URL}/entry/{pdb_id}",
        timeout=TIMEOUT
    )
    response.raise_for_status()
    entry = response.json()

    info = entry.get("rcsb_entry_info", {})
    citation = entry.get("rcsb_primary_citation", {})
    experiment = entry.get("exptl", [{}])

    resolution = info.get("resolution_combined") or []
    resolution = resolution[0] if resolution else None

    return {
        "pdb_id": pdb_id,
        "title": entry.get("struct", {}).get(
            "title", "Not available"
        ),
        "method": experiment[0].get(
            "method", "Not available"
        ),
        "resolution": resolution,
        "protein_chains": info.get(
            "deposited_polymer_entity_instance_count", 0
        ),
        "polymer_entities": info.get(
            "polymer_entity_count", 0
        ),
        "molecular_weight": info.get(
            "molecular_weight", 0
        ),
        "release_date": entry.get(
            "rcsb_accession_info", {}
        ).get("initial_release_date", "Not available"),
        "publication": citation.get(
            "title", "Not available"
        ),
        "source": "RCSB PDB"
    }
