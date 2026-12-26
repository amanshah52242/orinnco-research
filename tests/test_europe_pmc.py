"""Europe PMC 'core' results keep the journal name in journalInfo, not journalTitle."""
from services import europe_pmc


class _Resp:
    def __init__(self, data): self._data = data
    def raise_for_status(self): pass
    def json(self): return self._data


def test_journal_name_sources():
    assert europe_pmc.journal_name({"journalTitle": "Nature"}) == "Nature"
    assert europe_pmc.journal_name({"journalInfo": {"journal": {"title": "Blood", "medlineAbbreviation": "Blood"}}}) == "Blood"
    assert europe_pmc.journal_name({"journalInfo": {"journal": {"medlineAbbreviation": "JAMA Pediatr"}}}) == "JAMA Pediatr"
    assert europe_pmc.journal_name({"bookOrReportDetails": {"publisher": "bioRxiv"}}) == "bioRxiv"
    assert europe_pmc.journal_name({}) == "Unknown"


def test_search_papers_core_record_shows_journal(monkeypatch):
    record = {  # trimmed from a real resultType=core record
        "id": "42623099", "source": "MED", "pmid": "42623099", "doi": "10.1182/blood.2026034779",
        "title": "Sickle cell gene therapy: the longer, the stronger.", "authorString": "Gupta AO.",
        "journalInfo": {"volume": "148", "journal": {"medlineAbbreviation": "Blood", "title": "Blood"}},
        "pubYear": "2026",
    }
    monkeypatch.setattr(europe_pmc.requests, "get", lambda *a, **k: _Resp({"resultList": {"result": [record]}}))
    papers = europe_pmc.search_papers("sickle cell gene therapy", 5)
    assert papers and papers[0]["journal"] == "Blood"
    assert papers[0]["year"] == "2026"
