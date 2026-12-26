"""3D machine pages served as plain files from orinnco.com (GitHub Pages, free) instead of the app server.

COST: each hands-on page used to be built on the Streamlit server and pushed to the browser (about 110 KB) every
time a student opened a machine. Now the browser loads one shared engine page (about 100 KB, cached after the
first machine) plus a 4 KB settings file per machine straight from GitHub Pages, so the free app server does far
less work and can serve many more students. The extra features (docs/lab/extra.js) also run only in the browser.

The files are made by tools/build_static_lab.py into docs/lab/. Before using them the app checks (once per
server start) that they were built from the current code; if it does not, or the switch is off, the page is built on the
server as before, so nothing breaks.
"""
import hashlib
import json
import os
from urllib.parse import quote

import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "docs", "lab", "manifest.json")
DEFAULT_BASE = "https://orinnco.com/lab"


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def cfg_text(cfg):
    return json.dumps(cfg, separators=(",", ":"), sort_keys=True)


def _secret(name, default=""):
    value = os.environ.get(name, "").strip()
    if value:
        return value
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default


def base_url():
    if _secret("STATIC_LAB", "true").lower() in ("false", "0", "no", "off"):
        return None
    return _secret("STATIC_LAB_URL", DEFAULT_BASE).rstrip("/")


@st.cache_resource(show_spinner=False)
def _manifest():
    try:
        with open(MANIFEST, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


# Everything the published pages are made from. tools/build_static_lab.py saves a fingerprint of these files.
SOURCES = ["core/lab3d.py", "core/labtools_3d.py", "core/labtools_hands.py", "core/labsound.py", "core/labtools_sim.py", "core/labtools_sim2.py",
           "core/labtools_sim3.py", "core/labtools_svg.py", "core/labtools_tests.py", "core/labtools_practical.py", "core/labdata/__init__.py",
           "core/labdata/base.py", "core/labdata/part1.py", "core/labdata/part2.py", "core/labdata/part3.py", "core/labdata/part4.py",
           "docs/lab/extra.js", "docs/lab/parts.js", "docs/lab/lang.js", "docs/lab/hi.js"]


def fingerprint():
    h = hashlib.sha256()
    for name in SOURCES:
        with open(os.path.join(ROOT, *name.split("/")), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


@st.cache_resource(show_spinner=False)
def _fresh():
    """True when the published pages were built from the code that is running. Checked once per server start by reading
    a few files, so the server never has to calculate a practical again."""
    try:
        return _manifest().get("source") == fingerprint()
    except OSError:
        return False


def hands_url(mid, ti):
    base, man = base_url(), _manifest()
    key = f"{mid}--{ti}"
    h = (man.get("hands") or {}).get(key)
    if not (base and h and man.get("engine") and _fresh()):
        return None
    return f"{base}/hands.html?c={key}&v={man['engine']}{h}"


def sim_url(name):
    base, man = base_url(), _manifest()
    h = (man.get("sim") or {}).get(name)
    return f"{base}/sim/{name}.html?v={h}" if base and h and _fresh() else None


def view_url(cfg):
    """The machine view of the "Use the machine" tab: the settings travel in the address after #."""
    base, man = base_url(), _manifest()
    if not (base and man.get("view") and _fresh()):
        return None
    return f"{base}/view.html?v={man['view']}#c={quote(json.dumps(cfg, separators=(',', ':'), ensure_ascii=False), safe='')}"
