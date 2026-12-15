from concurrent.futures import ThreadPoolExecutor, as_completed

from services.europe_pmc import search_papers as search_europe_pmc
from services.pubmed import search_pubmed
from services.providers.normalizer import normalize_paper


def search_literature(query, limit=20, source="Both"):

    if not query or not query.strip():
        return {
            "query": query,
            "total_results": 0,
            "papers": [],
            "provider_status": {}
        }

    limit = max(1, min(int(limit), 100))

    available = {
        "Europe PMC": search_europe_pmc,
        "PubMed": search_pubmed
    }

    if source == "Both":
        providers = available
    elif source in available:
        providers = {source: available[source]}
    else:
        raise ValueError("Invalid literature source")

    all_papers = []
    provider_status = {}

    with ThreadPoolExecutor(max_workers=len(providers)) as executor:

        futures = {
            executor.submit(function, query, limit): name
            for name, function in providers.items()
        }

        for future in as_completed(futures):
            name = futures[future]

            try:
                records = future.result()
                provider_status[name] = "Success"

                for record in records or []:
                    paper = normalize_paper(record)

                    if paper:
                        all_papers.append(paper)

            except Exception as error:
                provider_status[name] = f"Failed: {error}"

    unique_papers = []
    seen_dois = set()
    seen_titles = set()

    for paper in all_papers:

        doi = (paper.get("doi") or "").lower()
        title = " ".join(paper["title"].lower().split())

        if doi and doi in seen_dois:
            continue

        if title in seen_titles:
            continue

        if doi:
            seen_dois.add(doi)

        seen_titles.add(title)
        unique_papers.append(paper)

    unique_papers.sort(
        key=lambda p: p.get("relevance_score") or 0,
        reverse=True
    )

    return {
        "query": query,
        "total_results": len(unique_papers),
        "papers": unique_papers[:limit],
        "provider_status": provider_status
    }