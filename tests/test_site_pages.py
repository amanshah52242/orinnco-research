"""orinnco.com pages built by tools/build_site_pages.py match the app's data."""
import re
from pathlib import Path

from core import courses as CO
from core import legal_text as L
from core.labdata import MACHINES

DOCS = Path(__file__).resolve().parent.parent / "docs"


def test_every_machine_has_a_page():
    built = {p.parent.name for p in (DOCS / "machines").glob("*/index.html")}
    assert built == {m["id"] for m in MACHINES}, "run: python tools/build_site_pages.py"
    html = (DOCS / "machines" / "laboratory-centrifuge" / "index.html").read_text(encoding="utf-8")
    assert "Working principle" in html and "step-by-step procedure" in html and 'href="/signup/"' in html


def test_courses_page_lists_every_course():
    html = (DOCS / "courses" / "index.html").read_text(encoding="utf-8")
    for cid in CO.COURSES:
        assert f'id="{cid}"' in html, cid


def test_policies_page_matches_app_text():
    html = (DOCS / "legal" / "index.html").read_text(encoding="utf-8")
    for anchor in ("privacy", "terms", "refund", "disclaimer", "cookies", "acceptable-use", "contact"):
        assert f'id="{anchor}"' in html
    assert L.LAST_UPDATED in html and L.GRIEVANCE_OFFICER in html and "7 days" in html
    assert "orn-target" not in html  # a real page, not a forward to the app


def test_sitemap_has_the_new_pages():
    xml = (DOCS / "sitemap.xml").read_text(encoding="utf-8")
    for path in ("/machines/", "/courses/", "/about/", "/legal/", "/machines/laboratory-centrifuge/"):
        assert f"<loc>https://orinnco.com{path}</loc>" in xml
    assert "<loc>https://orinnco.com/other-courses/</loc>" in xml
    assert xml.count("<loc>") == len(MACHINES) + 9   # home, practice, machines, courses, about, legal, brochure, body, other courses


def test_brochure_matches_app_prices():
    from tools import build_brochure as B
    def text(page):  # the QR picture's bytes differ between computers
        return re.sub(r"data:image/png;base64,[^\"]+", "QR", page)
    built = (DOCS / "brochure" / "index.html").read_text(encoding="utf-8")
    assert text(built) == text(B.html()), "run: python tools/build_brochure.py"
    assert (DOCS / "brochure" / B.PDF).read_bytes().startswith(b"%PDF")


def test_published_policies_are_the_same_as_in_the_app(monkeypatch):
    from tools import build_site_pages as B
    made = {}
    monkeypatch.setattr(B, "write", lambda path, text: made.update({path: text}))
    B.build_legal()
    for path, text in made.items():
        now = (DOCS / path.strip("/") / "index.html").read_text(encoding="utf-8")
        year = lambda s: re.sub(r"&copy; \d{4}", "", s)   # a new year alone must not stop anything
        assert year(now) == year(text), "run: python tools/build_site_pages.py"
