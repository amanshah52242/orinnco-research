"""The 3D pages published in docs/lab must match the code. If this fails run: python tools/build_static_lab.py"""
import json
import os

from core import lab3d, labtools_hands as H
from core.labdata import MACHINES
from core.labtools_tests import tests_for as _tests_for
from core.static_lab import MANIFEST, cfg_text, digest, fingerprint


def test_published_lab_pages_are_up_to_date():
    man = json.load(open(MANIFEST))
    for m in MACHINES:
        if m.get("sim"):
            assert man["sim"].get(m["sim"]) == digest(lab3d.machine_page(m["sim"], lab3d.HEIGHT)), m["sim"]
            continue
        for ti in range(len(_tests_for(m))):
            key = f"{m['id']}--{ti}"
            assert man["hands"].get(key) == digest(cfg_text(H.config(m, ti))), key
            assert os.path.exists(os.path.join(os.path.dirname(MANIFEST), "cfg", key + ".json"))
    engine = open(os.path.join(os.path.dirname(MANIFEST), "hands.html"), encoding="utf-8").read()
    assert man["engine"] == digest(engine) and "fetch(" in engine and '"__STATIC__"' not in engine
    assert man["source"] == fingerprint()   # the server trusts this instead of building every page again


def test_header_scripts_come_from_the_website():
    from core import fx3d
    from core.static_lab import digest
    script = fx3d.ui_script()
    path = os.path.join(os.path.dirname(MANIFEST), f"ui-{digest(script)}.js")
    assert os.path.exists(path), "run: python tools/build_static_lab.py"
    assert open(path, encoding="utf-8").read() == script and "script>" not in script and "__ON__" not in script


def _node(code):
    import shutil
    import subprocess
    import pytest
    if not shutil.which("node"):
        pytest.skip("node is not installed")
    lab = os.path.dirname(MANIFEST)
    pre = "import fs from 'fs';const load=f=>import('data:text/javascript;base64,'+fs.readFileSync(%s+'/'+f).toString('base64'));" % json.dumps(lab)
    r = subprocess.run(["node", "--input-type=module", "-e", pre + code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout)


def test_every_machine_has_parts_and_faults():
    rows = [[m["id"], m["kind"], m.get("mode") or ""] for m in MACHINES]
    out = _node("const P=await load('parts.js');const bad=[];const ms=%s;"
                "for(const m of ms){const x=P.machine(...m);if(!x||x.parts.length<3||x.parts.some(p=>!p||!p.fhi||!p.color)||x.care.length!==5||x.care.some(c=>c.length!==2))bad.push(m[0]);"
                "else if(!x.parts.some(p=>P.faults[p.id]&&P.faults[p.id].fx))bad.push(m[0]+' fault')}console.log(JSON.stringify(bad))" % json.dumps(rows))
    assert out == []


def test_hindi_covers_every_tutor_step():
    texts = set()
    folder = os.path.join(os.path.dirname(MANIFEST), "cfg")
    for name in os.listdir(folder):
        for s in json.load(open(os.path.join(folder, name), encoding="utf-8"))["steps"]:
            texts |= {s["text"], s["why"]}
    texts = [t for t in texts if t and not t.endswith("and let it finish its self-check.") and not t.startswith("Collect the sample in the correct tube:")]
    out = _node("const {HI}=await load('hi.js');console.log(JSON.stringify(%s.filter(t=>!HI[t])))" % json.dumps(texts))
    assert out == []


def test_every_language_is_complete():
    out = _node("const {LANGS}=await load('lang.js');const k=Object.keys(LANGS.hi).length;console.log(JSON.stringify(Object.entries(LANGS).filter(([,v])=>Object.values(v).filter(Boolean).length!==k).map(x=>x[0])))")
    assert out == []
