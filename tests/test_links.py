"""orinnco.com short links: every page exists and forwards through docs/go.js."""
import re
from pathlib import Path

from core import billing
from tools import build_link_pages as links

DOCS = Path(__file__).resolve().parent.parent / "docs"
APP = "https://orinnco-research.streamlit.app"


def test_every_link_page_is_built():
    for name, (target, _msg) in links.PAGES.items():
        html = (DOCS / name / "index.html").read_text(encoding="utf-8")
        assert f'name="orn-target" content="{target}"' in html
        assert '<script src="/go.js"></script>' in html
        assert 'name="robots" content="noindex"' in html


def test_app_address_is_in_one_place():
    js = (DOCS / "go.js").read_text(encoding="utf-8")
    assert re.findall(r'var APP = "([^"]+)"', js) == [APP]
    assert links.APP == APP
    assert billing.app_url() == APP


def test_website_links_use_own_domain():
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    assert "streamlit.app" not in html
    for name in ("login", "signup", "legal", "machines", "courses"):
        assert f'href="/{name}/' in html


def test_certificate_and_college_links():
    assert billing.verify_link("ORN-1A2B3C4D") == "https://orinnco.com/verify/?id=ORN-1A2B3C4D"
    assert billing.site_link("college") == "https://orinnco.com/college/"
    src = (DOCS.parent / "core" / "certificates.py").read_text(encoding="utf-8")
    assert "verify_link(cert['id'])" in src and "app_url" not in src
