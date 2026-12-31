"""Daily challenge, flashcards, installable app, certificate sharing, and the college report."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
DOCS = ROOT / "docs"


def test_published_questions_match_the_code():
    import build_practice as P
    assert P.OUT.read_text(encoding="utf-8") == P.text(), "run: python tools/build_practice.py"
    page = (DOCS / "practice" / "index.html").read_text(encoding="utf-8")
    assert page == P.stamped(page) and page.count("?v=") == 3, "run: python tools/build_practice.py"


def test_questions_and_cards_are_complete():
    d = json.loads((DOCS / "practice" / "data.json").read_text(encoding="utf-8"))
    cards = {c["i"]: c for c in d["cards"]}
    assert len(cards) == len(d["cards"]) > 280 and len({q["i"] for q in d["questions"]}) == len(d["questions"]) > 450
    for q in d["questions"]:
        assert len(q["o"]) == 4 == len(set(q["o"])) and 0 <= q["a"] < 4 and q["c"] in cards
        assert "qh" not in q or len(q["oh"]) == 4
    assert all(c["b"] and all(f[1] for f in c["b"]) for c in cards.values())
    js = (DOCS / "practice" / "practice.js").read_text(encoding="utf-8")
    assert all(re.search(rf"\b{f[0]}: \[", js) for c in cards.values() for f in c["b"])   # every label has a translation


def test_app_can_be_installed_and_offline_copy_never_touches_login_or_payment():
    man = json.loads((DOCS / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert man["start_url"].startswith("/practice/") and all((DOCS / i["src"].lstrip("/")).exists() for i in man["icons"])
    sw = (DOCS / "sw.js").read_text(encoding="utf-8")
    core = re.findall(r'"(/[^"]+)"', sw.split("const CORE")[1].split("];")[0])
    assert core and all((DOCS / (u.lstrip("/") + ("index.html" if u.endswith("/") else ""))).exists() for u in core)
    keep = re.compile(re.search(r"const KEEP = /(.*)/;", sw).group(1).replace(r"\/", "/"))
    assert not any(keep.search(p) for p in ("/login/", "/signup/", "/plans/", "/app/", "/institutional/", "/verify/", "/lab/hands.html"))
    three = set(re.findall(r"three@[\d.]+", sw))
    assert all(set(re.findall(r"three@[\d.]+", (DOCS / f).read_text(encoding="utf-8"))) == three for f in ("lab/sim/microscope.html", "lab/sim/pcr.html"))


def test_certificate_share_links():
    from core.certificates import share_links
    wa, li = share_links({"id": "ORN-AB12CD34", "course_title": "PCR & gel", "score": 90, "issued_at": "2026-12-05T10:00:00+00:00"})
    assert wa.startswith("https://wa.me/?text=") and "ORN-AB12CD34" in wa and "PCR%20%26%20gel" in wa
    assert "issueYear=2026" in li and "issueMonth=12" in li and "certId=ORN-AB12CD34" in li


STUDENTS = [{"user_id": "u1", "roll_no": "2", "full_name": "Asha", "email": "a@x.in", "class_name": "BMLT 1"},
            {"user_id": "u2", "roll_no": "10", "full_name": "=HYPERLINK(1)", "email": "b@x.in", "class_name": "BMLT 2"},
            {"user_id": None, "roll_no": "", "full_name": "", "email": "c@x.in", "class_name": None}]
ROWS = [{"user_id": "u1", "kind": "test_run", "machine_id": "incubator", "created_at": "2026-12-04T20:00:00+00:00"},   # 5 Dec in India
        {"user_id": "u1", "kind": "submission", "machine_id": "incubator", "created_at": "2026-12-05T05:00:00+00:00"},
        {"user_id": "u2", "kind": "machine_open", "machine_id": "incubator", "created_at": "2026-12-05T05:00:00+00:00"}]


def test_attendance_counts_practice_only_and_uses_indian_days():
    from core import college_report as R
    first = dt.date(2026, 12, 1)
    lines = R.attendance_csv(STUDENTS, ROWS, first, on=dt.date(2026, 12, 10)).decode("utf-8-sig").splitlines()
    head, asha, second, third = (l.split(",") for l in lines)
    assert len(head) == 4 + 10 + 1 and head[8] == "05 Dec"
    assert asha[1] == "Asha" and asha.count("P") == 1 and asha[8] == "P" and asha[-1] == "1"
    assert second[1].startswith("'=") and second[-1] == "0" and third[-1] == "0"   # no formula in Excel; opening a page is not practice
    assert R.months(3, dt.date(2027, 1, 31)) == [dt.date(2027, 1, 1), dt.date(2026, 12, 1), dt.date(2026, 11, 1)]
    pdf = R.report_pdf({"name": "Test कॉलेज"}, STUDENTS, ROWS, first)
    assert pdf.startswith(b"%PDF") and R.report_pdf({"name": "Empty"}, [], [], first).startswith(b"%PDF")


def test_report_reads_every_page_of_rows(monkeypatch):
    from core import college_report as R
    asked = []

    class Q:
        def __getattr__(self, name):
            def step(*a):
                if name == "range":
                    asked.append(a)
                return self
            return step
    monkeypatch.setattr(R.C, "_db", lambda: Q())
    monkeypatch.setattr(R.C, "_rows", lambda q: [{}] * (R.PAGE if len(asked) < 3 else 7))
    rows, complete = R.month_activity("c1", dt.date(2026, 12, 1))
    assert len(rows) == 2 * R.PAGE + 7 and complete and asked == [(0, 999), (1000, 1999), (2000, 2999)]


MENU = '''
import streamlit as st
from core import billing, topbar
billing.get_subscription = lambda *a, **k: None
billing.has_paid_plan = lambda row=None: False
billing.has_college_access = lambda: False
billing._is_admin_user = lambda: False
topbar.open_target = lambda t: st.session_state.update(went=t)
topbar.menu_panel(False, st.session_state["role"])
'''


def test_menu_has_the_new_features():
    from streamlit.testing.v1 import AppTest
    for role in (None, "student", "admin", "owner"):
        at = AppTest.from_string(MENU, default_timeout=60)
        at.session_state["role"] = role
        at.run()
        assert not at.exception
        keys = {b.key for b in at.button}
        assert "menu_app" in keys and "menu_certs" in keys and ("menu_report" in keys) is (role in ("admin", "owner"))   # students never see the report


def test_installed_app_uses_the_same_servers_and_real_addresses():
    js = (DOCS / "practice" / "practice.js").read_text(encoding="utf-8")
    listed = re.findall(r'"(https://[^"]+)"', js.split("const APPS = [")[1].split("];")[0])
    go = (DOCS / "go.js").read_text(encoding="utf-8").split("var APPS = [", 1)[1].split("];", 1)[0]
    assert listed == re.findall(r'"(https://[^"]+)"', go)
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    for path in re.findall(r'acc\([^\n]*"(/[^"]*)"\)', js):
        name = path.strip("/").split("?")[0]
        assert not name or f'url_path="{name}"' in app or (ROOT / f"{name}.py").exists() or (ROOT / "app_pages" / f"{name}.py").exists(), path
    for path in re.findall(r'\], "(/[a-z]+/)', js):
        assert (DOCS / path.strip("/") / "index.html").exists(), path


def test_app_code_is_for_premium_members_only(monkeypatch):
    import pytest
    import streamlit as st
    from core import billing, practice_link as A
    saved, removed = {}, []

    class Table:
        def __init__(self, name): self.name, self.op = name, None
        def select(self, *_a): self.op = "select"; return self
        def upsert(self, row, **_k): saved.update(row); return self
        def delete(self): removed.append(self.name); return self
        def eq(self, *_a): return self
        def limit(self, _n): return self
        def execute(self):
            rows = [{k: saved[k] for k in ("version", "code_hash", "staff")}] if self.op == "select" and saved else []
            return type("R", (), {"data": rows})()
    monkeypatch.setattr(billing, "service_client", lambda: type("C", (), {"table": staticmethod(Table)})())
    monkeypatch.setattr(billing, "_secret", lambda *_a: "server-secret")
    monkeypatch.setattr(billing, "has_college_access", lambda: False)
    monkeypatch.setattr(billing, "_is_admin_user", lambda: False)
    monkeypatch.setattr(st, "session_state", {"sb_user": {"id": "u1"}})
    monkeypatch.setattr(billing, "has_paid_plan", lambda row=None: False)
    with pytest.raises(PermissionError):
        A.my_code()
    assert not saved
    monkeypatch.setattr(billing, "has_paid_plan", lambda row=None: True)
    code = A.my_code()
    assert re.fullmatch(r"[A-HJ-NP-Z2-9]{12}", code) and A.my_code() == code and saved["code_hash"] == A.code_hash(code)
    assert code not in str(saved) and not removed            # only the hash is stored
    assert A.my_code(new=True) != code and removed == ["app_devices"]
    assert A.make_code("server-secret", "u2", 1) != code


def test_only_members_can_install_and_nothing_says_free():
    for f in ("index.html", "body/index.html", "about/index.html", "practice/index.html"):
        assert 'rel="manifest"' not in (DOCS / f).read_text(encoding="utf-8"), f
    page = (DOCS / "practice" / "index.html").read_text(encoding="utf-8")
    assert '<section id="lock" hidden>' in page and "free" not in page.lower()
    js = (DOCS / "practice" / "practice.js").read_text(encoding="utf-8")
    assert "orinnco_app_open" in js and "service_role" not in js and "sb_secret" not in js
    assert "orinnco-pass" in (DOCS / "pwa.js").read_text(encoding="utf-8")
