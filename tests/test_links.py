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


def test_app_servers_are_listed_in_go_js():
    js = (DOCS / "go.js").read_text(encoding="utf-8")
    block = js.split("var APPS = [", 1)[1].split("];", 1)[0]
    servers = re.findall(r'"(https://[^"]+)"', block)
    assert servers == ["https://app.orinnco.com", APP]   # own server first, Streamlit backup last
    assert "/orinnco-health" in js
    assert links.APP == APP          # no-JavaScript fallback links go to the backup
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


def test_indexnow_key_is_served_from_the_site():
    from tools import indexnow
    k = indexnow.key()
    assert (DOCS / f"{k}.txt").read_text() == k
    assert indexnow.page_url("login/index.html") is None and indexnow.page_url("lab/hands.html") is None
    assert indexnow.page_url("about/index.html") == "https://orinnco.com/about/"
