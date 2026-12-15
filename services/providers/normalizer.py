def normalize_paper(paper):
    """Convert different literature-provider records into one format."""

    if not isinstance(paper, dict):
        return None

    title = str(paper.get("title") or "").strip()

    if not title:
        return None

    doi = str(paper.get("doi") or "").strip()

    if doi.lower().startswith("https://doi.org/"):
        doi = doi[16:]
    elif doi.lower().startswith("http://doi.org/"):
        doi = doi[15:]

    year = paper.get("year")

    try:
        year = int(year) if year else None
    except (ValueError, TypeError):
        year = None

    url = str(paper.get("url") or "").strip()

    if not url and doi:
        url = f"https://doi.org/{doi}"

    return {
        "title": title,
        "authors": paper.get("authors") or "",
        "journal": paper.get("journal") or "Unknown",
        "year": year,
        "doi": doi or None,
        "abstract": paper.get("abstract") or "",
        "source": paper.get("source") or "Unknown",
        "url": url,
        "keywords": paper.get("keywords") or "",
        "relevance_score": paper.get("relevance_score", 0)
    }