
import requests
import xml.etree.ElementTree as ET

BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
TIMEOUT = 45


def search_pubmed(query, page_size=10):
    if not query or not query.strip():
        return []

    try:
        search_response = requests.get(
            BASE_URL + "esearch.fcgi",
            params={
                "db": "pubmed",
                "term": query.strip(),
                "retmax": page_size,
                "retmode": "json"
            },
            timeout=TIMEOUT
        )
        search_response.raise_for_status()

        ids = search_response.json().get(
            "esearchresult", {}
        ).get("idlist", [])

        if not ids:
            return []

        fetch_response = requests.get(
            BASE_URL + "efetch.fcgi",
            params={
                "db": "pubmed",
                "id": ",".join(ids),
                "rettype": "abstract",
                "retmode": "xml"
            },
            timeout=TIMEOUT
        )
        fetch_response.raise_for_status()

        root = ET.fromstring(fetch_response.content)
        papers = []

        for article in root.findall(".//PubmedArticle"):
            title_node = article.find(".//ArticleTitle")
            title = (
                "".join(title_node.itertext())
                if title_node is not None else "Untitled"
            )

            authors = []
            for author in article.findall(".//Author"):
                first = author.findtext("ForeName", "")
                last = author.findtext("LastName", "")
                name = f"{first} {last}".strip()
                if name:
                    authors.append(name)

            journal = article.findtext(
                ".//Journal/Title", "Unknown"
            )
            year = article.findtext(".//PubDate/Year", "")

            abstract_parts = []
            for part in article.findall(
                ".//Abstract/AbstractText"
            ):
                text = "".join(part.itertext())
                if text:
                    abstract_parts.append(text)

            pmid = article.findtext(".//PMID", "")
            doi = ""

            for article_id in article.findall(".//ArticleId"):
                if article_id.get("IdType") == "doi":
                    doi = article_id.text or ""
                    break

            papers.append({
                "title": title,
                "authors": ", ".join(authors) or "Unknown",
                "journal": journal,
                "year": year or None,
                "doi": doi or None,
                "abstract": "\n".join(abstract_parts),
                "source": "PubMed",
                "url": (
                    f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
                    if pmid else ""
                )
            })

        return papers

    except (
        requests.RequestException,
        ET.ParseError,
        ValueError
    ) as error:
        print(f"PubMed search error: {error}")
        return []
