"""Body Lens is a static page: every file it asks for must exist, every part must have a card, and the server sends nothing."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

BODY = Path(__file__).resolve().parent.parent / "docs" / "body"
IDX = json.loads((BODY / "data" / "index.json").read_text())


def test_all_files_are_there():
    for key, pack in IDX["packs"].items():
        assert (BODY / "data" / pack["f"]).stat().st_size > pack["vl"], key
    for f in ("index.html", "body.js", "camera.js", "card.js", "live.js", "info1.js", "info2.js", "data/wiki.json", "models/pose.task", "models/animals.tflite"):
        assert (BODY / f).exists(), f
    assert sum(len(p["p"]) for k, p in IDX["packs"].items() if k.startswith("human/")) > 2600


def test_parts_that_may_not_be_used_commercially_are_left_out():
    names = {p[0] for k, pack in IDX["packs"].items() if k.startswith("human/") for p in pack["p"]}
    assert not {"Vestibule", "Renal pelvis", "Tympanic membrane"} & names
    credits = (BODY / "body.js").read_text(encoding="utf-8")
    assert "BodyParts3D" in credits and "Z-Anatomy" in credits and "CC BY-SA 4.0" in credits


def test_every_animal_has_moving_paths():
    for sp in ("human", "dog", "cat", "horse", "bird"):
        flow = IDX["flows"][sp]
        assert flow["heart"] and all(len(flow[k]) for k in ("art", "vein", "pa", "pv", "air", "gut", "urine", "nerve")), sp


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_every_part_has_a_card_in_both_languages():
    code = """
import fs from 'fs'; const {card}=await import(process.argv[1]); const ix=JSON.parse(fs.readFileSync(process.argv[2])); let bad=[];
for(const [k,p] of Object.entries(ix.packs)){const [sp,pk]=k.split('/');for(const x of p.p)for(const l of [0,1]){const r=card(sp,pk,x[0],x[1],'nerve',[.1,.02,.01],l);if(!r.hi||r.rows.length<2||JSON.stringify(r).includes('undefined'))bad.push(k+' '+x[0])}}
console.log(bad.slice(0,5).join('; '))"""
    out = subprocess.run(["node", "--input-type=module", "-e", code, (BODY / "card.js").as_uri(), str(BODY / "data" / "index.json")], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr[-500:]
    assert out.stdout.strip() == ""


def test_main_page_has_header_shortcuts_and_the_footer_brochure():
    root = BODY.parent.parent
    app = (root / "app.py").read_text(encoding="utf-8")
    assert "render_feature_shortcuts(logged_in=True)" in app
    assert "render_feature_shortcuts(logged_in=False)" in app
    assert app.index("render_topbar()") < app.index("render_feature_shortcuts(logged_in=True)") < app.index("pg.run()")
    assert "render_footer(legal_page)" in app
    assert "orinnco.com/brochure/" in (root / "core" / "footer.py").read_text(encoding="utf-8")


def test_popup_links():
    from core import body_lens
    page = (BODY / "body.js").read_text(encoding="utf-8")
    assert body_lens.URL.endswith("/body/") and all(q.startswith("?") for _, _, q in body_lens.OPTIONS)
    assert "qs.get('m')" in page and "qs.get('sp')" in page


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_scripts_have_no_syntax_errors(tmp_path):
    for f in BODY.glob("*.js"):
        copy = tmp_path / (f.stem + ".mjs")  # .mjs makes node check it as a module
        copy.write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
        out = subprocess.run(["node", "--check", str(copy)], capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, f.name + out.stderr[-300:]
