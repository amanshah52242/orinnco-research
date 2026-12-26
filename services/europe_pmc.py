
import requests
import time
import re
import html

from config.settings import (
    EUROPE_PMC_URL,
    REQUEST_TIMEOUT,
    DEFAULT_PAGE_SIZE
)


def clean_text(value):
    value = html.unescape(str(value or ""))
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def calculate_relevance(query, title, abstract):
    query = clean_text(query).lower()
    title = clean_text(title).lower()
    abstract = clean_text(abstract).lower()

    terms = re.findall(r"\b[a-z0-9]+\b", query)

    if not terms:
        return 0

    score = 0

    for term in terms:
        if term in title:
            score += 20
        elif term in abstract:
            score += 5
        else:
            return 0

    if query in title:
        score += 100
    elif query in abstract:
        score += 50

    return score


def journal_name(item):
    """Journal title of a Europe PMC record.
    'core' results keep it in journalInfo.journal.title ('lite' results use journalTitle);
    preprints and books name their publisher instead."""
    journal = (item.get("journalInfo") or {}).get("journal") or {}
    book = item.get("bookOrReportDetails") or {}
    return clean_text(
        item.get("journalTitle")
        or journal.get("title")
        or journal.get("medlineAbbreviation")
        or book.get("publisher")
        or "Unknown"
    )


def search_papers(query, page_size=DEFAULT_PAGE_SIZE):

    if not query or not query.strip():
        return []

    query = clean_text(query)

    params = {
        "query": query,
        "format": "json",
        "resultType": "core",
        "pageSize": min(max(int(page_size), 1), 100)
    }

    for attempt in range(3):
        try:
            response = requests.get(
                EUROPE_PMC_URL,
                params=params,
                timeout=REQUEST_TIMEOUT,
                headers={"User-Agent": "BioResearch-AI/0.3"}
            )

            response.raise_for_status()

            data = response.json()
            results = data.get(
                "resultList", {}
            ).get("result", [])

            papers = []

            for item in results:
                title = clean_text(item.get("title", "Untitled"))
                abstract = clean_text(item.get("abstractText", ""))

                relevance = calculate_relevance(
                    query, title, abstract
                )

                if relevance <= 0:
                    continue

                doi = item.get("doi")
                pmid = item.get("pmid")

                if doi:
                    url = "https://doi.org/" + doi
                elif pmid:
                    url = (
                        "https://pubmed.ncbi.nlm.nih.gov/"
                        + str(pmid) + "/"
                    )
                else:
                    url = ""

                papers.append({
                    "title": title,
                    "authors": item.get("authorString", "Unknown"),
                    "journal": journal_name(item),
                    "year": item.get("pubYear"),
                    "doi": doi,
                    "abstract": abstract,
                    "source": "Europe PMC",
                    "url": url,
                    "relevance_score": relevance
                })

            papers.sort(
                key=lambda paper: paper["relevance_score"],
                reverse=True
            )

            return papers[:page_size]

        except requests.RequestException as error:
            print(
                f"Europe PMC attempt {attempt + 1}/3 failed: {error}"
            )

            if attempt < 2:
                time.sleep(2 * (attempt + 1))

        except (ValueError, TypeError) as error:
            print("Europe PMC response error:", error)
            return []

    return []
