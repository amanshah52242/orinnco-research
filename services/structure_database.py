
import re
import requests

UNIPROT_URL = "https://rest.uniprot.org/uniprotkb"
RCSB_SEARCH_URL = "https://search.rcsb.org/rcsbsearch/v2/query"
RCSB_DATA_URL = "https://data.rcsb.org/rest/v1/core/entry"
TIMEOUT = 40


def _get_json(url, params=None, payload=None):
    response = requests.get(url, params=params, timeout=TIMEOUT) if payload is None else requests.post(
        url,
        json=payload,
        timeout=TIMEOUT,
        headers={"Content-Type": "application/json"}
    )
    response.raise_for_status()
    return response.json()


def _is_pdb_id(value):
    return bool(re.fullmatch(r"[0-9][A-Za-z0-9]{3}", value))


def _get_uniprot_pdb_ids(accession):
    data = _get_json(f"{UNIPROT_URL}/{accession}.json")

    return list(dict.fromkeys(
        item.get("id")
        for item in data.get("uniProtKBCrossReferences", [])
        if item.get("database") == "PDB" and item.get("id")
    ))


def _search_rcsb(query, limit):
    payload = {
        "query": {
            "type": "terminal",
            "service": "full_text",
            "parameters": {
                "value": query
            }
        },
        "return_type": "entry",
        "request_options": {
            "paginate": {
                "start": 0,
                "rows": limit
            },
            "sort": [
                {
                    "sort_by": "score",
                    "direction": "desc"
                }
            ]
        }
    }

    data = _get_json(RCSB_SEARCH_URL, payload=payload)
    return [
        item.get("identifier")
        for item in data.get("result_set", [])
        if item.get("identifier")
    ]


def get_structure_details(pdb_id):
    pdb_id = (pdb_id or "").strip().upper()

    if not _is_pdb_id(pdb_id):
        raise ValueError("Enter a valid 4-character PDB ID.")

    data = _get_json(f"{RCSB_DATA_URL}/{pdb_id}")

    info = data.get("rcsb_entry_info", {})
    experimental = data.get("exptl", [{}])
    citation = data.get("rcsb_primary_citation", {})

    resolution = info.get("resolution_combined") or []
    resolution = resolution[0] if resolution else None

    return {
        "pdb_id": pdb_id,
        "title": data.get("struct", {}).get("title", "Title unavailable"),
        "method": experimental[0].get("method", "Not available"),
        "resolution": resolution,
        "release_date": data.get("rcsb_accession_info", {}).get(
            "initial_release_date", "Not available"
        ),
        "polymer_entities": info.get("polymer_entity_count", 0),
        "citation": citation.get("title", "Citation unavailable"),
        "authors": citation.get("rcsb_authors", []),
        "url": f"https://www.rcsb.org/structure/{pdb_id}",
        "download_url": f"https://files.rcsb.org/download/{pdb_id}.pdb"
    }


def search_structures(query, limit=10):
    query = (query or "").strip()

    if not query:
        raise ValueError("Enter a protein name, UniProt accession, or PDB ID.")

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50.")

    if _is_pdb_id(query):
        pdb_ids = [query.upper()]

    elif re.fullmatch(r"[A-Za-z0-9]{6,10}", query):
        try:
            pdb_ids = _get_uniprot_pdb_ids(query.upper())
        except requests.HTTPError:
            pdb_ids = _search_rcsb(query, limit)

    else:
        pdb_ids = _search_rcsb(query, limit)

    results = []

    for pdb_id in pdb_ids[:limit]:
        try:
            results.append(get_structure_details(pdb_id))
        except (requests.RequestException, ValueError, KeyError):
            continue

    return results
