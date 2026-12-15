
import requests
from collections import Counter

BASE_URL = "https://data.rcsb.org/rest/v1/core"
TIMEOUT = 40

AMINO_ACIDS = set("ACDEFGHIKLMNPQRSTVWY")


def get_residue_analysis(pdb_id):
    pdb_id = (pdb_id or "").strip().upper()

    if len(pdb_id) != 4:
        raise ValueError("Enter a valid four-character PDB ID.")

    response = requests.get(
        f"{BASE_URL}/entry/{pdb_id}",
        timeout=TIMEOUT
    )
    response.raise_for_status()

    entry = response.json()

    identifiers = entry.get(
        "rcsb_entry_container_identifiers", {}
    )

    entity_ids = identifiers.get("polymer_entity_ids", [])

    if not entity_ids:
        raise ValueError("No polymer entities found.")

    results = []

    for entity_id in entity_ids:
        url = f"{BASE_URL}/polymer_entity/{pdb_id}/{entity_id}"

        entity_response = requests.get(
            url,
            timeout=TIMEOUT
        )
        entity_response.raise_for_status()

        entity = entity_response.json()

        sequence = entity.get(
            "entity_poly", {}
        ).get("pdbx_seq_one_letter_code_can", "")

        sequence = "".join(sequence.split())
        sequence = sequence.replace("(", "").replace(")", "").upper()

        counts = Counter(
            aa for aa in sequence if aa in AMINO_ACIDS
        )

        length = len(sequence)

        if length == 0:
            continue

        composition = []

        for aa in sorted(AMINO_ACIDS):
            count = counts.get(aa, 0)

            composition.append({
                "amino_acid": aa,
                "count": count,
                "percentage": round(count / length * 100, 2)
            })

        results.append({
            "entity_id": entity_id,
            "protein_name": entity.get(
                "rcsb_polymer_entity", {}
            ).get("pdbx_description", "Unknown protein"),
            "chains": entity.get(
                "rcsb_polymer_entity_container_identifiers", {}
            ).get("auth_asym_ids", []),
            "sequence": sequence,
            "length": length,
            "amino_acid_counts": dict(counts),
            "composition": composition
        })

    if not results:
        raise ValueError("No protein sequences available.")

    return {
        "pdb_id": pdb_id,
        "entities": results,
        "source": "RCSB PDB"
    }
