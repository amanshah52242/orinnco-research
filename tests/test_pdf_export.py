"""Every download is a branded, readable PDF."""
import pandas as pd

from core import pdf_export as P


def _ok(data):
    assert isinstance(data, bytes) and data.startswith(b"%PDF") and len(data) > 1500


def test_doc_blocks_with_unicode_and_emoji():
    doc = P.Doc("BLAST results 🧬", "120 nt query · NCBI nt", kind="BLAST REPORT", user="Ananya Singh")
    doc.h("Search").kv([("Request ID", "JZCPJH7R014"), ("Resolution", "1.74 Å"), ("Force", "5,098 × g"), ("Empty", "")])
    doc.seq("ATGGTGCATCTGACTCCTGAGGAGAAGTCTGCC" * 5, "Query")
    doc.table([{"title": "Homo sapiens hemoglobin subunit beta (HBB), mRNA", "identity": 100.0, "evalue": 2.70733e-52}])
    doc.table(pd.DataFrame({"Amino acid": ["A", "V"], "Count": [15, 18]}))
    doc.bullets(["one", "two"], numbered=True).note("µ, °C, β-globin")
    _ok(doc.output())


def test_text_report_parses_headings_rows_and_lists():
    txt = ("ORINNCO Research · Virtual Laboratory result\n" + "=" * 46 + "\nMachine: Centrifuge\nSample: Blood\n\nSettings:\n"
           "  - rpm: 7550\n\nAIM\n  To separate serum.\nPRECAUTIONS\n  1. Balance the tubes.\n  2. Close the lid.\n")
    _ok(P.Doc("Record", kind="PRACTICAL RECORD").text(txt).output())


def test_lab_record_and_data_docs():
    rec = {"machine_name": "Refrigerated Centrifuge", "sample": "Bacterial culture", "created_at": "2026-12-26 19:50",
           "headline": "98% separated at 5,098 × g", "verdict": "Good", "settings": {"rpm": 7550, "temp": 4},
           "metrics": [["RCF", "5,098 × g"], ["Separation", "98%"]], "result_table": [{"Tube": 1, "Pellet": "Yes"}],
           "notes": ["Balanced"]}
    pr = {"aim": "Separate cells.", "principle": "Centrifugal force.", "need": ["Tubes"], "ppe": ["Gloves"],
          "precautions": ["Balance"], "before": ["Check tubes"], "during": [{"text": "Close lid"}], "after": ["Clean"]}
    _ok(P.lab_doc("Refrigerated Centrifuge", rec, pr, "The experiment was done correctly.", "Bacterial culture").output())
    _ok(P.lab_doc("Refrigerated Centrifuge", pr=pr).output())
    _ok(P.data_doc("Spectrophotometer", pd.DataFrame({"Absorbance": [0.1, 0.2]}, index=pd.Index([400, 500], name="nm"))).output())


def test_project_report():
    _ok(P.project_report({"project_name": "Cellulase", "research_field": "Biotech", "description": "Study"},
                         [{"title": "Note", "content": "Text", "created_at": "2026-12-26T10:00:00"}]).output())


def test_helvetica_fallback_without_fonts(monkeypatch):
    monkeypatch.setattr(P, "FONTS", "/nonexistent")
    _ok(P.Doc("Fallback · 1.74 Å", kind="TEST").kv([("Force", "5,098 × g")]).seq("ACGT" * 20).output())
