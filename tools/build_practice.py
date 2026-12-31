"""Builds the data and icons of orinnco.com/practice (daily challenge and flashcards) and of the installable app.

Run after changing core/labdata, core/exam_prep.viva_questions or the notes in docs/body/info*.js:
    python tools/build_practice.py
Everything is a static file: the page works on the student's phone and never asks the app server for anything."""
import ast
import hashlib
import json
import pathlib
import random
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.exam_prep import viva_questions  # noqa: E402
from core.labdata import MACHINES  # noqa: E402

DOCS = ROOT / "docs"
OUT = DOCS / "practice" / "data.json"
PER_MACHINE = 2   # only a taste: the full viva practice stays in the app
SKIP = re.compile(r"penis|epididymis|gingiva|ligament|tarsus$|seminal gland", re.I)
# Some notes speak about a whole group, so the card gets the group's name instead of one member's.
TITLES = {
    "Fifth rib": "Ribs", "Vertebra C3": "Cervical vertebra", "Vertebra T1": "Thoracic vertebra", "Vertebra L1": "Lumbar vertebra",
    "Costal cartilage of fifth rib": "Costal cartilage", "Fifth metacarpal bone": "Metacarpal bone", "Fifth metatarsal bone": "Metatarsal bone",
    "Distal phalanx of thumb": "Phalanx", "Lower canine": "Teeth", "Medial cuneiform bone": "Cuneiform bone", "Body of sternum": "Sternum",
    "Manubrium of sternum": "Manubrium", "Sinus of frontal bone": "Paranasal sinus", "Major alar cartilage": "Nasal cartilage",
    "Inferior nasal concha bone": "Inferior nasal concha", "Non-coronary leaflet": "Heart valve leaflet",
    "Septal papillary muscle of right ventricle": "Papillary muscle", "Middle lobe of right lung": "Lung", "Left main bronchus": "Bronchus",
    "Epiglottis": "Larynx and epiglottis", "Posterior segment of liver (I)": "Liver", "Bile duct": "Bile and pancreatic ducts",
    "Jejunum": "Small intestine", "Meso-appendix": "Caecum and appendix", "Mesocolon": "Colon", "Oropharynx": "Pharynx",
    "Parotid duct": "Salivary glands", "Lesser omentum": "Omentum", "Left lobe of thymus": "Thymus", "Palatine tonsil": "Tonsil",
    "Cystic node": "Lymph node", "Inferior parathyroid gland": "Parathyroid gland", "Suprarenal gland": "Adrenal (suprarenal) gland",
    "Adenohypophysis": "Pituitary gland", "Sclera": "Eyeball", "Lacrimal sac": "Tear glands and ducts", "Superior vena cava": "Vena cava",
}


def _rows(file, name):
    text = (DOCS / "body" / file).read_text(encoding="utf-8")
    block = re.search(r"export const %s = String\.raw`\n(.*?)\n`" % name, text, re.S).group(1)
    for line in block.split("\n"):
        depth, cut = 0, None
        for i, ch in enumerate(line):   # the pattern may hold | inside brackets
            depth += (ch == "(") - (ch == ")")
            if ch == "|" and depth == 0:
                cut = i
                break
        yield re.compile(line[:cut], re.I), line[cut + 1:].split("|")


def _english_names():
    packs = json.loads((DOCS / "body" / "data" / "index.json").read_text(encoding="utf-8"))["packs"]
    return sorted({p[0] for k, v in packs.items() if k.startswith("human") for p in v["p"]}, key=lambda n: (len(n), n))


def body_cards():
    names, cards, used = _english_names(), [], set()
    for deck, file, table, col in (("bones", "info1.js", "BONES", dict(shape=2, work=4, joins=6, clinic=8)),
                                   ("organs", "info2.js", "ORGANS", dict(shape=1, place=3, work=5, tissue=7, clinic=9))):
        rows = list(_rows(file, table))
        for rx, c in rows:
            # the first note that matches a name is the one Body Lens shows for it
            name = next((n for n in names if rx.search(n) and next(r for r, _ in rows if r.search(n)) is rx and not SKIP.search(n)), None)
            if not name or name in used:
                continue
            used.add(name)
            name = TITLES.get(name, name)
            facts = [[k, c[i].strip(), c[i + 1].strip()] for k, i in col.items() if i + 1 < len(c) and c[i].strip()]
            cards.append({"i": f"b-{re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')}", "d": deck, "t": name[0].upper() + name[1:],
                          "h": c[0].strip(), "b": facts})
    return cards


def machine_cards():
    out = []
    for m in MACHINES:
        out.append({"i": "m-" + m["id"], "d": m["category"], "t": m["name"],
                    "b": [["principle", m["principle"]], ["uses", "; ".join(m["uses"][:3])], ["when", m["when"]]]})
    return out


def _fact(card, key):
    return next((f for f in card["b"] if f[0] == key), None)


def _words(text):
    return {w for w in re.findall(r"[a-z]{4,}", text.lower())} - {"with", "from", "that", "into", "when", "this", "bone", "body"}


def body_questions(cards):
    out = []
    for c in cards:
        work = _fact(c, "work")
        if not work or _words(c["t"]) & _words(work[1]):
            continue
        rng = random.Random(c["i"])
        far = [x for x in cards if x["d"] == c["d"] and x is not c and _fact(x, "work") and _fact(x, "work")[1] != work[1]
               and len(_words(_fact(x, "work")[1]) & _words(work[1])) == 0 and not _words(x["t"]) & (_words(work[1]) | _words(c["t"]))]
        if len(far) < 3:
            continue
        opts = rng.sample(far, 3) + [c]
        rng.shuffle(opts)
        out.append({"i": "q" + c["i"], "k": "body", "q": f"Which part does this work: {work[1]}?", "qh": f"यह काम कौन सा भाग करता है: {work[2]}?",
                    "o": [x["t"] for x in opts], "oh": [f"{x['h']}" for x in opts], "a": opts.index(c), "c": c["i"]})
    return out


def machine_questions():
    out = []
    for m in MACHINES:
        seen = set()
        for q in viva_questions(m, seed=7, n=8):
            if q["tag"] in ("next_step",) or q["q"] in seen or max(map(len, q["options"])) > 170:
                continue
            seen.add(q["q"])
            out.append({"i": f"qm-{m['id']}-{q['tag']}", "k": "lab", "q": q["q"], "o": q["options"], "a": q["answer"], "c": "m-" + m["id"]})
            if len(seen) == PER_MACHINE:
                break
    return out


def glossary():
    """The Student Learning Hub's glossary, read from its source (that file is a page, so it cannot be imported)."""
    found = {}
    for node in ast.parse((ROOT / "student_hub.py").read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("GLOSSARY", "GLOSSARY_EXAMPLES"):
            found[node.targets[0].id] = ast.literal_eval(node.value)
    return [[k, v, found["GLOSSARY_EXAMPLES"].get(k, "")] for k, v in sorted(found["GLOSSARY"].items(), key=lambda x: x[0].lower())]


def data():
    body = body_cards()
    questions = machine_questions() + body_questions(body)
    random.Random(2027).shuffle(questions)   # neighbours in the list are asked on the same day
    return {"cards": machine_cards() + body, "questions": questions, "glossary": glossary()}


def text():
    return json.dumps(data(), ensure_ascii=False, separators=(",", ":"))


def stamped(html):
    """The page asks for its files by version, so a phone never mixes an old page with new code."""
    here = DOCS / "practice"
    ver = hashlib.sha256(b"".join((here / n).read_bytes() for n in ("practice.js", "practice.css", "data.json")) + (DOCS / "pwa.js").read_bytes()).hexdigest()[:10]
    return re.sub(r'((?:src|href)="(?:practice\.(?:js|css)|/pwa\.js))(?:\?v=\w+)?"', rf'\1?v={ver}"', html)


def icons():
    from PIL import Image
    globe = Image.open(DOCS / "img" / "orinnco-globe.png").convert("RGBA")
    for name, size, share in (("icon-192", 192, .84), ("icon-512", 512, .84), ("maskable-512", 512, .62), ("apple-180", 180, .78)):
        img = Image.new("RGBA", (size, size), (11, 16, 34, 255))
        g = globe.resize((round(size * share),) * 2, Image.LANCZOS)
        img.alpha_composite(g, ((size - g.width) // 2,) * 2)
        (DOCS / "icons").mkdir(exist_ok=True)
        img.convert("RGB").save(DOCS / "icons" / f"{name}.png", optimize=True)


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(text(), encoding="utf-8")
    page = DOCS / "practice" / "index.html"
    page.write_text(stamped(page.read_text(encoding="utf-8")), encoding="utf-8")
    if "--icons" in sys.argv:
        icons()
    d = json.loads(OUT.read_text(encoding="utf-8"))
    print(len(d["cards"]), "cards,", len(d["questions"]), "questions,", OUT.stat().st_size // 1024, "KB")
