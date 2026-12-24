"""Build the static 3D lab pages into docs/lab/ (served free from orinnco.com by GitHub Pages).

Run after changing any machine, test or 3D page code:   python tools/build_static_lab.py
"""
import glob
import json
import logging
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
logging.disable(logging.WARNING)

from core import lab3d, labtools_hands as H  # noqa: E402
from core.labdata import MACHINES  # noqa: E402
from core.labtools_tests import tests_for  # noqa: E402
from core.static_lab import cfg_text, digest  # noqa: E402

OUT = os.path.join(ROOT, "docs", "lab")
NOINDEX = '<meta charset="utf-8"><meta name="robots" content="noindex">'
LOAD_CFG = ('await (async () => { const q = new URLSearchParams(location.search); '
            'const r = await fetch("cfg/" + encodeURIComponent(q.get("c") || "") + ".json?v=" + encodeURIComponent(q.get("v") || "")); '
            'if (!r.ok) throw new Error("settings not found"); return r.json(); })()')


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    if old != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return 1
    return 0


def add_noindex(html):
    return html.replace("<head>", "<head>" + NOINDEX, 1) if "<head>" in html else NOINDEX + html


def main():
    changed = 0
    marker = json.dumps({"__STATIC__": 1})
    engine = H.page({"__STATIC__": 1})
    assert marker in engine
    engine = add_noindex(engine.replace(marker, LOAD_CFG))
    changed += write(os.path.join(OUT, "hands.html"), engine)
    manifest = {"engine": digest(engine), "hands": {}, "sim": {}}
    keep = set()
    for m in MACHINES:
        if m.get("sim"):
            continue
        for ti in range(len(tests_for(m))):
            key = f"{m['id']}--{ti}"
            text = cfg_text(H.config(m, ti))
            manifest["hands"][key] = digest(text)
            path = os.path.join(OUT, "cfg", key + ".json")
            keep.add(path)
            changed += write(path, text)
    for path in glob.glob(os.path.join(OUT, "cfg", "*.json")):
        if path not in keep:
            os.remove(path)
            changed += 1
    for name in sorted({m["sim"] for m in MACHINES if m.get("sim")}):
        page = lab3d.machine_page(name, lab3d.HEIGHT)
        manifest["sim"][name] = digest(page)
        changed += write(os.path.join(OUT, "sim", name + ".html"), add_noindex(page))
    changed += write(os.path.join(OUT, "manifest.json"), json.dumps(manifest, indent=1, sort_keys=True))
    print(f"static lab: {len(manifest['hands'])} hands-on pages, {len(manifest['sim'])} custom machines, {changed} files changed")


if __name__ == "__main__":
    main()
