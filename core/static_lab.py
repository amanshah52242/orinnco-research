"""3D machine pages served as plain files from orinnco.com (GitHub Pages, free) instead of the app server.

COST: each hands-on page used to be built on the Streamlit server and pushed to the browser (about 110 KB) every
time a student opened a machine. Now the browser loads one shared engine page (about 100 KB, cached after the
first machine) plus a 4 KB settings file per machine straight from GitHub Pages, so the free app server does far
less work and can serve many more students.

The files are made by tools/build_static_lab.py into docs/lab/. Before using a file the app checks (once per
server start) that it matches the current code; if it does not, or the switch is off, the page is built on the
server as before, so nothing breaks.
"""
import hashlib
import json
import os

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


@st.cache_resource(show_spinner=False)
def _checked():
    return {}


def _fresh(key, expected, build):
    """True when the published file still matches what the code would build now (checked once per server start)."""
    seen = _checked()
    if key not in seen:
        try:
            seen[key] = digest(build()) == expected
        except Exception:
            seen[key] = False
    return seen[key]


def hands_url(mid, ti, build_cfg):
    base, man = base_url(), _manifest()
    key = f"{mid}--{ti}"
    h = (man.get("hands") or {}).get(key)
    if not (base and h and man.get("engine")) or not _fresh("h:" + key, h, lambda: cfg_text(build_cfg())):
        return None
    return f"{base}/hands.html?c={key}&v={man['engine']}{h}"


def sim_url(name, build_page):
    base, man = base_url(), _manifest()
    h = (man.get("sim") or {}).get(name)
    if not (base and h) or not _fresh("s:" + name, h, build_page):
        return None
    return f"{base}/sim/{name}.html?v={h}"
