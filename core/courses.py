"""Certificate courses for every lab machine.

* 182 machine courses  - "<Machine>: Operation and Safety" (6 short modules + a 10-question final test)
* 12 professional programs - one per equipment category (every machine in it, 20-question final test)
* career tracks - one per study area (Clinical, Microbiology, Biotechnology ...), 20-question final test

Pass the final test with 70% or more and the certificate is saved in the `certificates` table, like the
handcrafted courses in core/certificates.py, so the same Verify page and QR code work.
"""
import random
import re
import secrets

from core.labdata import BY_ID, CATEGORIES, MACHINES

PASS = 70
TRACK_MIN = 10   # a study area needs this many machines to get its own track
TRACK_TITLES = {"Clinical": "Clinical (BMLT / MLT)", "Food Science": "Food Science and Quality Testing",
                "Industrial Biotech": "Industrial Biotechnology", "Medical": "Medical Diagnostics", "Materials": "Materials Testing"}
PROGRAM_TITLES = {"Microscopy and Imaging Instruments": "Microscopy and Imaging", "Centrifugation Instruments": "Centrifugation",
                  "Chromatography Instruments": "Chromatography",
                  "Clinical Biochemistry and Diagnostic Instruments": "Clinical Biochemistry and Diagnostics",
                  "Food Science and Food Testing Instruments": "Food Science and Food Testing",
                  "Bioprocess and Industrial Biotechnology Equipment": "Bioprocess and Industrial Biotechnology",
                  "Basic Laboratory Apparatus (Glassware & Plasticware)": "Laboratory Glassware and Plasticware"}


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]


def _build():
    courses = {}
    for m in MACHINES:
        courses["mc_" + m["id"]] = {"id": "mc_" + m["id"], "kind": "machine", "icon": m["cat_icon"],
                                    "title": f"{m['name']}: Operation and Safety", "machines": [m["id"]],
                                    "category": m["category"], "questions": 10}
    for cat, icon in CATEGORIES:
        ids = [m["id"] for m in MACHINES if m["category"] == cat or cat in m.get("also", [])]
        if len(ids) >= 2:
            name = PROGRAM_TITLES.get(cat, cat)
            courses["cat_" + _slug(cat)] = {"id": "cat_" + _slug(cat), "kind": "program", "icon": icon,
                                            "title": f"Professional Certificate in {name}", "machines": ids,
                                            "category": cat, "questions": 20}
    areas = {}
    for m in MACHINES:
        for d in m["domains"][:3]:
            areas.setdefault(d, []).append(m["id"])
    for d, ids in sorted(areas.items(), key=lambda kv: -len(kv[1])):
        if len(ids) >= TRACK_MIN:
            courses["tr_" + _slug(d)] = {"id": "tr_" + _slug(d), "kind": "track", "icon": "🎯",
                                         "title": f"{TRACK_TITLES.get(d, d)} Lab Skills Track", "machines": ids,
                                         "category": d, "questions": 20}
    return courses


COURSES = _build()
KIND_LABEL = {"machine": "Machine course", "program": "Professional program", "track": "Career track"}


def get(course_id):
    return COURSES.get(course_id)


def by_kind(kind):
    return [c for c in COURSES.values() if c["kind"] == kind]


def extra_line(course_id):
    """Text for the certificate under the score line."""
    c = COURSES.get(course_id)
    if not c:
        return ""
    if c["kind"] == "machine":
        return "Principle, uses, standard operating procedure, safety and a final test"
    return f"Covers {len(c['machines'])} lab machines: principles, operating procedures and safety"


def search(query="", kind=None, category=None):
    q = (query or "").lower().strip()
    out = []
    for c in COURSES.values():
        if kind and c["kind"] != kind:
            continue
        if category and c["category"] != category:
            continue
        if q and q not in c["title"].lower() and not any(q in BY_ID[x]["name"].lower() for x in c["machines"][:1]):
            continue
        out.append(c)
    return sorted(out, key=lambda c: c["title"])


def quiz(course, seed=0):
    """Final-test questions (same format as the viva: q, options, answer, tag)."""
    from core.exam_prep import viva_questions
    rng = random.Random(f"{course['id']}:{seed}")
    want = course["questions"]
    out, seen = [], set()
    if course["kind"] == "machine":
        m = BY_ID[course["machines"][0]]
        for s in range(seed, seed + 6):
            for q in viva_questions(m, s, n=12):
                key = (q["q"], q["options"][q["answer"]])
                if key not in seen:
                    seen.add(key)
                    out.append(q)
            if len(out) >= want:
                break
        rng.shuffle(out)
        return out[:want]
    ids = course["machines"][:]
    rng.shuffle(ids)
    per = 2 if len(ids) <= want // 2 else 1
    for mid in ids:
        qs = viva_questions(BY_ID[mid], seed)
        tags = set()
        for q in qs:
            if q["tag"] in tags:
                continue
            tags.add(q["tag"])
            out.append(q)
            if len(tags) >= per:
                break
        if len(out) >= want:
            break
    if len(out) < want:  # small programs: top up with more questions from the same machines
        for mid in ids:
            for q in viva_questions(BY_ID[mid], seed + 1):
                key = (q["q"], q["options"][q["answer"]])
                if key not in {(x["q"], x["options"][x["answer"]]) for x in out}:
                    out.append(q)
                    break
            if len(out) >= want:
                break
    rng.shuffle(out)
    return out[:want]


def issue(user, full_name, course, score):
    from core.billing import service_client
    cert_id = "ORN-" + secrets.token_hex(4).upper()
    row = {"id": cert_id, "user_id": user["id"], "full_name": full_name.strip()[:80], "course_id": course["id"],
           "course_title": course["title"], "score": int(score)}
    from core.college_brand import college_stamp
    row.update(college_stamp(user["id"]))
    service_client().table("certificates").insert(row).execute()
    return cert_id
