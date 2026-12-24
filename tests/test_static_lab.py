"""The 3D pages published in docs/lab must match the code. If this fails run: python tools/build_static_lab.py"""
import json
import os

from core import lab3d, labtools_hands as H
from core.labdata import MACHINES
from core.labtools_tests import tests_for as _tests_for
from core.static_lab import MANIFEST, cfg_text, digest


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
