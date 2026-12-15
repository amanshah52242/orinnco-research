
import requests

TIMEOUT = 30

UNIPROT_URL = "https://rest.uniprot.org/uniprotkb/search"
NCBI_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"


def search_uniprot(query, limit=10):
    if not query or not query.strip():
        return []

    response = requests.get(
        UNIPROT_URL,
        params={
            "query": query.strip(),
            "format": "json",
            "size": min(max(int(limit), 1), 50),
            "fields": "accession,protein_name,organism_name,gene_names,length"
        },
        timeout=TIMEOUT
    )
    response.raise_for_status()

    proteins = []

    for item in response.json().get("results", []):
        description = item.get("proteinDescription", {})
        recommended = description.get("recommendedName", {})
        full_name = recommended.get("fullName", {}).get("value")

        genes = item.get("genes", [])
        gene_name = ""

        if genes:
            gene_name = genes[0].get("geneName", {}).get("value", "")

        organism = item.get("organism", {})
        accession = item.get("primaryAccession", "")

        proteins.append({
            "accession": accession,
            "protein_name": full_name or "Name unavailable",
            "gene": gene_name or "Not available",
            "organism": organism.get("scientificName", "Unknown"),
            "length": item.get("sequence", {}).get("length"),
            "source": "UniProt",
            "url": "https://www.uniprot.org/uniprotkb/" + accession
        })

    return proteins


def search_ncbi_gene(query, limit=10):
    if not query or not query.strip():
        return []

    response = requests.get(
        NCBI_URL + "esearch.fcgi",
        params={
            "db": "gene",
            "term": query.strip(),
            "retmax": min(max(int(limit), 1), 50),
            "retmode": "json"
        },
        timeout=TIMEOUT
    )
    response.raise_for_status()

    ids = response.json().get("esearchresult", {}).get("idlist", [])

    if not ids:
        return []

    response = requests.get(
        NCBI_URL + "esummary.fcgi",
        params={
            "db": "gene",
            "id": ",".join(ids),
            "retmode": "json"
        },
        timeout=TIMEOUT
    )
    response.raise_for_status()

    records = response.json().get("result", {})
    genes = []

    for gene_id in ids:
        item = records.get(gene_id, {})

        if not item:
            continue

        organism = item.get("organism", {})

        genes.append({
            "gene_id": gene_id,
            "name": item.get("name", "Unknown"),
            "description": item.get("description", ""),
            "organism": organism.get("scientificname", "Unknown"),
            "source": "NCBI Gene",
            "url": "https://www.ncbi.nlm.nih.gov/gene/" + str(gene_id)
        })

    return genes


def search_ncbi_taxonomy(query, limit=10):
    if not query or not query.strip():
        return []

    response = requests.get(
        NCBI_URL + "esearch.fcgi",
        params={
            "db": "taxonomy",
            "term": query.strip(),
            "retmax": min(max(int(limit), 1), 50),
            "retmode": "json"
        },
        timeout=TIMEOUT
    )
    response.raise_for_status()

    ids = response.json().get("esearchresult", {}).get("idlist", [])

    if not ids:
        return []

    response = requests.get(
        NCBI_URL + "esummary.fcgi",
        params={
            "db": "taxonomy",
            "id": ",".join(ids),
            "retmode": "json"
        },
        timeout=TIMEOUT
    )
    response.raise_for_status()

    records = response.json().get("result", {})
    organisms = []

    for tax_id in ids:
        item = records.get(tax_id, {})

        if not item:
            continue

        organisms.append({
            "tax_id": tax_id,
            "scientific_name": item.get("scientificname", "Unknown"),
            "rank": item.get("rank", "Unknown"),
            "division": item.get("division", "Unknown"),
            "source": "NCBI Taxonomy",
            "url": (
                "https://www.ncbi.nlm.nih.gov/Taxonomy/"
                "Browser/wwwtax.cgi?id=" + str(tax_id)
            )
        })

    return organisms
