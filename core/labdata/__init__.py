"""Laboratory Tools catalog: every machine, instrument and apparatus in the virtual lab.

Each entry says what the machine is, how it works, what it is used for, how much
sample it takes, when and why to use it, which domains use it most, typical
specifications, an approximate price in India, makers, the 3D model to draw
(arch) and the kind of test it runs (kind, see core/labtools_sim.py).
Prices are rough guides for students and buyers, not quotes.
"""
import re

from core.labdata import part1, part2, part3, part4

SECTIONS = part1.SECTIONS + part2.SECTIONS + part3.SECTIONS + part4.SECTIONS

# Which students mostly use each domain (shown as "For whom").
WHO = {
    "Biochemistry": "B.Sc / M.Sc Biochemistry",
    "Biotechnology": "B.Sc / B.Tech / M.Sc Biotechnology",
    "Microbiology": "B.Sc / M.Sc Microbiology",
    "Molecular Biology": "Molecular biology and genetics students",
    "Clinical": "MBBS, BMLT, MD Biochemistry and Pathology",
    "Food Science": "B.Sc / B.Tech Food Technology, Nutrition",
    "Research": "M.Sc, PhD and research labs",
    "Chemistry": "B.Sc / M.Sc Chemistry",
    "Pharmacy": "B.Pharm, M.Pharm, Pharm.D",
    "Cell Biology": "Cell biology, cell culture and immunology",
    "Materials": "Physics, nanotech and materials science",
    "Environmental": "Environmental science and water testing",
    "Forensic": "B.Sc / M.Sc Forensic Science",
    "Medical": "MBBS, Nursing, Radiology and Paramedical",
    "Industrial Biotech": "Bioprocess, fermentation and pharma industry",
    "General": "Every science student",
}


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _build():
    machines, seen = [], {}
    for cat, icon, items in SECTIONS:
        for m in items:
            mid = m.get("id") or _slug(m["name"])
            if mid in seen:                 # listed in two sections: keep one machine with both categories
                seen[mid]["also"].append(cat)
                continue
            m = dict(m, id=mid, category=cat, cat_icon=icon, also=[])
            m["who"] = m.get("who") or ", ".join(dict.fromkeys(WHO.get(d, d) for d in m["domains"]))
            seen[mid] = m
            machines.append(m)
    return machines


MACHINES = _build()
BY_ID = {m["id"]: m for m in MACHINES}
CATEGORIES = [(cat, icon) for cat, icon, _ in SECTIONS]


def search(query="", category=None):
    """Machines whose name (or alias, domain or use) matches every word of the query."""
    words = [w for w in re.split(r"\s+", (query or "").lower().strip()) if w]
    out = []
    for m in MACHINES:
        if category and category != m["category"] and category not in m["also"]:
            continue
        name = (m["name"] + " " + " ".join(m.get("alias", []))).lower()
        rest = (" ".join(m["domains"]) + " " + " ".join(m["uses"]) + " " + m["category"]).lower()
        if all(w in name or w in rest for w in words):
            # name matches first
            out.append((0 if all(w in name for w in words) else 1, m))
    out.sort(key=lambda x: x[0])
    return [m for _, m in out]
