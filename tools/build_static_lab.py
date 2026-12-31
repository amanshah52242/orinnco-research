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

from core import lab3d, labtools_3d as V, labtools_hands as H  # noqa: E402
from core.labdata import MACHINES  # noqa: E402
from core.labtools_tests import tests_for  # noqa: E402
from core.static_lab import cfg_text, digest, fingerprint  # noqa: E402

OUT = os.path.join(ROOT, "docs", "lab")
NOINDEX = '<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">'
LOAD_CFG = ('await (async () => { const q = new URLSearchParams(location.search); '
            'const r = await fetch("cfg/" + encodeURIComponent(q.get("c") || "") + ".json?v=" + encodeURIComponent(q.get("v") || "")); '
            'if (!r.ok) throw new Error("settings not found"); return r.json(); })()')

VIEW_CFG = ('(() => { addEventListener("hashchange", () => location.reload()); '
            'return JSON.parse(decodeURIComponent(location.hash.slice(3))); })()')


def m_has_settings(text):
    return bool(json.loads(text)["hands"]["params"])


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
    view = V.page({"__STATIC__": 1}, 470)
    assert marker in view
    view = add_noindex(view.replace(marker, VIEW_CFG))
    changed += write(os.path.join(OUT, "view.html"), view)
    manifest = {"engine": digest(engine), "view": digest(view), "source": fingerprint(), "hands": {}, "sim": {}}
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
            if m_has_settings(text):
                path = os.path.join(OUT, "var", key + ".json")
                keep.add(path)
                changed += write(path, cfg_text(H.variants(m, ti)))
    for path in glob.glob(os.path.join(OUT, "cfg", "*.json")) + glob.glob(os.path.join(OUT, "var", "*.json")):
        if path not in keep:
            os.remove(path)
            changed += 1
    for name in sorted({m["sim"] for m in MACHINES if m.get("sim")}):
        page = lab3d.machine_page(name, lab3d.HEIGHT)
        manifest["sim"][name] = digest(page)
        changed += write(os.path.join(OUT, "sim", name + ".html"), add_noindex(page))
    from core.fx3d import ui_script
    script = ui_script()   # older ui-*.js files stay: pages that are still open use them
    changed += write(os.path.join(OUT, f"ui-{digest(script)}.js"), script)
    changed += write(os.path.join(OUT, "manifest.json"), json.dumps(manifest, indent=1, sort_keys=True))
    print(f"static lab: {len(manifest['hands'])} hands-on pages, {len(manifest['sim'])} custom machines, {changed} files changed")


if __name__ == "__main__":
    main()
