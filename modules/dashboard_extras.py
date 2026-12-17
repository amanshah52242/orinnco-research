from pathlib import Path

import requests
import streamlit as st

EUROPE_PMC_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

TOOLS = [
    ("app_pages/BLAST_Explorer.py", "🧬 BLAST Explorer", "Sequence similarity search (NCBI)"),
    ("app_pages/DNA_RNA_Analyzer.py", "🧪 DNA / RNA Analyzer", "GC content, translation, composition"),
    ("app_pages/Protein_3D_Structure_Explorer.py", "🔬 Protein 3D Structure", "PDB structures in 3D"),
    ("app_pages/Protein_Sequence_Explorer.py", "🧫 Protein Sequence", "UniProt sequence lookup"),
]


@st.cache_data(ttl=6 * 60 * 60, show_spinner=False)
def latest_publications(limit=4):
    """Newest open-access bioinformatics papers from Europe PMC (cached for 6 hours)."""
    try:
        response = requests.get(
            EUROPE_PMC_URL,
            params={
                "query": '(bioinformatics OR "molecular biology" OR biotechnology) AND OPEN_ACCESS:y',
                "format": "json",
                "resultType": "lite",
                "pageSize": limit,
                "sort": "P_PDATE_D desc",
            },
            timeout=15,
        )
        response.raise_for_status()
        results = response.json().get("resultList", {}).get("result", [])
    except Exception:
        return []

    papers = []
    for item in results:
        doi = item.get("doi")
        pmid = item.get("pmid")
        url = f"https://doi.org/{doi}" if doi else (
            f"https://europepmc.org/article/MED/{pmid}" if pmid else "")
        papers.append({
            "title": item.get("title", "Untitled"),
            "journal": item.get("journalTitle", ""),
            "date": item.get("firstPublicationDate", item.get("pubYear", "")),
            "url": url,
        })
    return papers


def render_dashboard_extras():
    """Shown below Recent Research: quick tools and latest publications."""
    st.markdown("#### Quick Research Tools")
    cols = st.columns(2)
    for index, (path, label, note) in enumerate(TOOLS):
        if not Path(path).exists():
            continue
        with cols[index % 2]:
            with st.container(border=True):
                st.page_link(path, label=label)
                st.caption(note)

    st.markdown("#### Latest Open-Access Publications")
    papers = latest_publications()
    if not papers:
        st.caption("Latest publications could not be loaded right now. Please refresh in a little while.")
        return
    for paper in papers:
        with st.container(border=True):
            if paper["url"]:
                st.markdown(f"**[{paper['title']}]({paper['url']})**")
            else:
                st.markdown(f"**{paper['title']}**")
            st.caption(f"{paper['journal']} · {paper['date']} · Europe PMC")
