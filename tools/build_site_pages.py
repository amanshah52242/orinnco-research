"""Build ORINNCO's own-domain pages from the app's data (served free by GitHub Pages):

  docs/legal/            privacy, terms, refund and contact (same text as the app)
  docs/machines/         library of all lab machines, one page each
  docs/courses/          list of all certificate courses
  docs/sitemap.xml       every page above, for Google

Run after changing machines, courses or policies:  python tools/build_site_pages.py
"""
import datetime as dt
import html
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DOCS = ROOT / "docs"
SITE = "https://orinnco.com"

import markdown  # noqa: E402

from core import courses as CO  # noqa: E402
from core import labtools_sim as sim  # noqa: E402
from core import labtools_sim2, labtools_sim3  # noqa: E402,F401  (register test kinds)
from core import legal_text as L  # noqa: E402
from core.labdata import CATEGORIES, MACHINES  # noqa: E402
from core.labtools_practical import practical  # noqa: E402
from core.labtools_tests import tests_for  # noqa: E402

E = html.escape
N_MACHINES = len(MACHINES)


def page(title, description, path, body, canonical=True, jsonld=None, active=""):
    """One full HTML page with the shared header and footer."""
    def nav(href, label):
        cur = ' aria-current="page"' if active == href else ""
        return f'<a href="{href}"{cur}>{label}</a>'
    ld = f'\n<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(description)}">
{'<link rel="canonical" href="' + SITE + path + '">' if canonical else ''}
<meta name="theme-color" content="#0b1022">
<meta property="og:type" content="article">
<meta property="og:site_name" content="ORINNCO">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(description)}">
<meta property="og:url" content="{SITE + path}">
<meta property="og:image" content="{SITE}/img/og-image.jpg">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="manifest" href="/manifest.webmanifest">
<script defer src="/pwa.js"></script>
<link rel="stylesheet" href="/site.css">{ld}
</head>
<body>
<header>
  <div class="wrap nav">
    <a class="logo" href="/" aria-label="ORINNCO home">ORINNCO</a>
    <nav aria-label="Main">{nav("/machines/", "Lab machines")}{nav("/courses/", "Certificate courses")}{nav("/practice/", "Daily challenge")}{nav("/verify/", "Verify a certificate")}{nav("/about/", "About")}</nav>
    <a class="btn sm ghost" href="/login/">Log in</a><a class="btn sm" href="/signup/">Sign up free</a>
  </div>
</header>
<main>
<div class="wrap">
{body}
</div>
</main>
<footer>
  <div class="wrap">
    <div><strong style="color:var(--text);letter-spacing:.2em">ORINNCO</strong><br>Gorakhpur, Uttar Pradesh, India<br>
      <a href="mailto:{L.CONTACT_EMAIL}">{L.CONTACT_EMAIL}</a></div>
    <div><a href="/machines/">All {N_MACHINES} lab machines</a><a href="/courses/">Certificate courses</a><a href="/practice/">Daily challenge</a><br>
      <a href="/about/">About ORINNCO</a><a href="/legal/#privacy">Privacy</a><a href="/legal/#terms">Terms</a><a href="/legal/#refund">Refunds</a><a href="/brochure/">Brochure</a><a href="/legal/#contact">Contact</a></div>
    <div>&copy; {dt.date.today().year} ORINNCO</div>
  </div>
</footer>
</body>
</html>
"""


def write(path, text):
    out = DOCS / path.strip("/") / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")


# ------------------------------------------------------------------ policies
LEGAL_SECTIONS = [
    ("privacy", "Privacy Policy", lambda: L.PRIVACY),
    ("terms", "Terms & Conditions", lambda: L.TERMS),
    ("refund", "Pricing, Refund & Cancellation", lambda: L.refund_text(L.CONTACT_EMAIL)),
    ("disclaimer", "Disclaimer", lambda: L.DISCLAIMER),
    ("cookies", "Cookie Policy", lambda: L.COOKIES),
    ("acceptable-use", "Acceptable Use", lambda: L.ACCEPTABLE),
    ("contact", "Contact & Grievance", lambda: L.CONTACT),
]


def build_legal():
    toc = "".join(f'<li><a href="#{a}">{E(t)}</a></li>' for a, t, _ in LEGAL_SECTIONS)
    parts = [f'<h2 id="{a}">{E(t)}</h2>\n' + markdown.markdown(fn().strip(), extensions=["sane_lists", "tables"])
             for a, t, fn in LEGAL_SECTIONS]
    body = (f'<div class="legal"><h1>Legal &amp; Policies</h1><p class="muted">{E(L.SITE_NAME)} &middot; '
            f'{E(L.SITE_URL)}</p><ol class="toc">{toc}</ol>' + "\n".join(parts) + "</div>")
    write("/legal/", page("Legal & Policies – ORINNCO", "ORINNCO privacy policy, terms and conditions, "
                          "refund and cancellation policy, disclaimer and contact details.", "/legal/", body))


# ------------------------------------------------------------------ machines
def _sentence(text, limit=150):
    text = " ".join(str(text).split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0]
    return cut.rstrip(",;:") + "…"


def _practical_sheet(m):
    try:
        label, vm = tests_for(m)[0]
        setup = sim.setup(vm)
        sample = setup["samples"][0] if setup["samples"] else ""
        return practical(vm, setup, sample)
    except Exception as exc:  # a machine without a test still gets its page
        print("  no practical for", m["id"], "-", exc)
        return None


def _li(items):
    return "<ul>" + "".join(f"<li>{E(str(x))}</li>" for x in items if str(x).strip()) + "</ul>"


def machine_page(m, related, course_ids):
    pr = _practical_sheet(m)
    cat_slug = CATEGORY_SLUG[m["category"]]
    facts = [("Sample amount", m.get("amount")), ("When to use it", m.get("when")),
             ("Why it matters", m.get("why")), ("Approx. price in India", m.get("price")),
             ("Common makers", m.get("makers"))]
    facts_html = "".join(f'<div class="card"><b>{k}</b>{E(str(v))}</div>' for k, v in facts if v)
    parts = [
        f'<p class="crumbs"><a href="/machines/">Lab machines</a> &rsaquo; '
        f'<a href="/machines/#{cat_slug}">{E(m["category"])}</a></p>',
        f'<h1>{E(m["name"])}</h1>',
        "<p>" + "".join(f'<span class="tag">{E(d)}</span>' for d in m.get("domains", [])) + "</p>",
        f'<p><strong>Who uses it:</strong> {E(m.get("who", ""))}</p>',
        '<div class="card cta"><p><strong>Do the hands-on 3D practical of this machine on ORINNCO.</strong> '
        'Wear the safety gear, follow each step with the tutor and run a test, in your browser on a laptop or phone.</p>'
        '<a class="btn" href="/signup/">Create free account</a><a class="btn ghost" href="/login/">Log in</a></div>',
        "<h2>Working principle</h2>", f"<p>{E(m['principle'])}</p>",
        "<h2>What it is used for</h2>", _li(m.get("uses", [])),
        f'<div class="facts">{facts_html}</div>',
    ]
    if m.get("specs"):
        parts += ["<h2>Typical specifications</h2>", _li(m["specs"])]
    if pr:
        steps = [x for x in pr["before"]] + [d["text"] for d in pr["during"]] + list(pr["after"])
        whys = [""] * len(pr["before"]) + [d.get("why", "") for d in pr["during"]] + [""] * len(pr["after"])
        step_html = "".join(f"<li>{E(s)}" + (f'<br><span class="why">Why: {E(w)}</span>' if w else "") + "</li>"
                            for s, w in zip(steps, whys))
        parts += [
            "<h2>Practical: step-by-step procedure</h2>",
            f"<p><strong>Aim:</strong> {E(pr['aim'])}</p>",
            "<h3>Requirements</h3>", _li(pr["need"]),
            "<h3>Safety gear (PPE)</h3>", _li(pr["ppe"]),
            "<h3>Procedure</h3>", f'<ol class="steps">{step_html}</ol>',
            "<h3>Precautions</h3>", _li(pr["precautions"]),
        ]
    if course_ids:
        links = ", ".join(f'<a href="/courses/#{cid}">{E(CO.COURSES[cid]["title"])}</a>' for cid in course_ids[:4])
        parts += ["<h2>Certificate courses with this machine</h2>", f"<p>{links}</p>"]
    if related:
        cards = "".join(f'<a class="card" href="/machines/{r["id"]}/"><strong>{E(r["name"])}</strong>'
                        f'<span>{E(_sentence(r["principle"], 90))}</span></a>' for r in related)
        parts += [f"<h2>More {E(m['category'].lower())}</h2>", f'<div class="grid">{cards}</div>']
    path = f"/machines/{m['id']}/"
    desc = _sentence(f"{m['name']}: working principle, uses, specifications and a step-by-step practical "
                     f"procedure with safety precautions. Practise it in 3D on ORINNCO.", 158)
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Lab machines", "item": SITE + "/machines/"},
        {"@type": "ListItem", "position": 2, "name": m["category"], "item": SITE + "/machines/#" + cat_slug},
        {"@type": "ListItem", "position": 3, "name": m["name"], "item": SITE + path}]}
    write(path, page(f"{m['name']}: Principle, Uses and Practical Procedure – ORINNCO", desc, path,
                     "\n".join(parts), jsonld=ld, active="/machines/"))
    return path


CATEGORY_SLUG = {cat: "".join(ch if ch.isalnum() else "-" for ch in cat.lower()).strip("-").replace("--", "-")
                 for cat, _ in CATEGORIES}


def build_machines():
    by_cat = {cat: [m for m in MACHINES if m["category"] == cat] for cat, _ in CATEGORIES}
    courses_for = {}
    for cid, c in CO.COURSES.items():
        for mid in c.get("machines", []):
            courses_for.setdefault(mid, []).append(cid)
    old = DOCS / "machines"
    if old.exists():
        shutil.rmtree(old)
    paths = []
    for m in MACHINES:
        same = [x for x in by_cat[m["category"]] if x["id"] != m["id"]]
        i = by_cat[m["category"]].index(m)
        related = (same[i:] + same[:i])[:6]
        # machine course first, then programmes and tracks
        cids = sorted(courses_for.get(m["id"], []), key=lambda c: (not c.startswith("mc_"), c))
        paths.append(machine_page(m, related, cids))
    sections = []
    for cat, icon in CATEGORIES:
        cards = "".join(f'<a class="card" href="/machines/{m["id"]}/" data-q="{E((m["name"] + " " + " ".join(m.get("alias", []))).lower())}">'
                        f'<strong>{E(m["name"])}</strong><span>{E(_sentence(m["principle"], 90))}</span></a>'
                        for m in by_cat[cat])
        sections.append(f'<section data-cat><h2 id="{CATEGORY_SLUG[cat]}">{icon} {E(cat)} '
                        f'<span class="muted">({len(by_cat[cat])})</span></h2><div class="grid">{cards}</div></section>')
    body = (f"<h1>Lab machines library: {N_MACHINES} instruments explained</h1>"
            "<p class=\"muted\">Working principle, uses, specifications and a step-by-step practical procedure "
            "for every machine, instrument and piece of glassware in ORINNCO's 3D virtual lab.</p>"
            '<p><input type="search" id="q" placeholder="Search a machine, for example centrifuge or PCR" '
            'aria-label="Search machines"></p>' + "\n".join(sections) +
            """<script>
const q=document.getElementById('q');q.addEventListener('input',()=>{const t=q.value.trim().toLowerCase();
document.querySelectorAll('[data-q]').forEach(a=>{a.style.display=!t||a.dataset.q.includes(t)?'':'none'});
document.querySelectorAll('[data-cat]').forEach(s=>{s.style.display=[...s.querySelectorAll('[data-q]')].some(a=>a.style.display!=='none')?'':'none'})});
</script>""")
    write("/machines/", page(f"Lab Machines Library: {N_MACHINES} Instruments, Principles and Practicals – ORINNCO",
                             f"Learn {N_MACHINES} lab machines and instruments: working principle, uses, specifications "
                             "and step-by-step practical procedures for BMLT, B.Sc, M.Sc, B.Pharm and MBBS students.",
                             "/machines/", body, active="/machines/"))
    return ["/machines/"] + paths


# ------------------------------------------------------------------ courses
def build_courses():
    groups = [("Professional certificates", "program"), ("Career lab skills tracks", "track")]
    names = {m["id"]: m["name"] for m in MACHINES}

    def card(c):
        ms = c.get("machines", [])
        mlinks = ", ".join(f'<a href="/machines/{mid}/">{E(names.get(mid, mid))}</a>' for mid in ms[:8])
        more = f" and {len(ms) - 8} more" if len(ms) > 8 else ""
        return (f'<div class="card" id="{c["id"]}"><strong>{c.get("icon", "")} {E(c["title"])}</strong>'
                f'<p class="muted" style="margin:.3em 0">{c["questions"]}-question final test &middot; '
                f'{len(ms)} machine{"s" if len(ms) != 1 else ""}</p><p style="margin:0;font-size:.9rem">{mlinks}{more}</p></div>')
    blocks = []
    for title, kind in groups:
        items = [c for c in CO.COURSES.values() if c["kind"] == kind]
        blocks.append(f"<h2>{title} <span class=\"muted\">({len(items)})</span></h2>"
                      f'<div class="grid">{"".join(card(c) for c in items)}</div>')
    mc = [c for c in CO.COURSES.values() if c["kind"] == "machine"]
    blocks.append(f"<h2>Machine operation and safety courses <span class=\"muted\">({len(mc)})</span></h2>")
    for cat, icon in CATEGORIES:
        items = [c for c in mc if c["category"] == cat]
        if items:
            blocks.append(f"<h3>{icon} {E(cat)}</h3><div class=\"grid\">{''.join(card(c) for c in items)}</div>")
    total = len(CO.COURSES)
    body = (f"<h1>{total} certificate courses for lab skills</h1>"
            "<p class=\"muted\">Learn each machine with guided modules, practise it in 3D, then pass the final "
            "test inside ORINNCO to earn a certificate with a QR code that anyone can check at "
            '<a href="/verify/">orinnco.com/verify</a>.</p>'
            '<div class="card cta"><p><strong>Start a course in the ORINNCO app.</strong> Open '
            "Exam Prep &amp; Courses after you log in.</p><a class=\"btn\" href=\"/signup/\">Create free account</a>"
            '<a class="btn ghost" href="/login/">Log in</a></div>' + "\n".join(blocks))
    write("/courses/", page(f"{total} Lab Skills Certificate Courses – ORINNCO",
                            f"{total} certificate courses on lab machines: operation and safety courses, professional "
                            "certificates and career lab skills tracks, each with a final test and a verifiable certificate.",
                            "/courses/", body, active="/courses/"))
    return ["/courses/"]


# ------------------------------------------------------------------ about
FOUNDER = "Aman Shah"
FOUNDED = ("2026-12-09", "9 December 2026")
EDUCATION = "B.Sc. (Hons. with Research) in Biochemistry"
UNIVERSITY = ("Mahayogi Gorakhnath University, Gorakhpur", "Mahayogi Gorakhnath University")
FOUNDER_LINKEDIN = "https://www.linkedin.com/in/aman-shah-08315b346/"
FOUNDER_PHOTO = "/img/aman-shah.jpg"
SOCIAL = {"Instagram": "https://www.instagram.com/orinnco.1x/", "YouTube": "https://www.youtube.com/@orinnco.1x",
          "Facebook": "https://www.facebook.com/1542395628949570"}


def build_about():
    n_courses = len(CO.COURSES)
    faq = [
        ("Who is the founder of ORINNCO?",
         f"ORINNCO was founded by {FOUNDER}, from Gorakhpur, Uttar Pradesh, India. His education: {EDUCATION}, "
         f"{UNIVERSITY[0]}. He builds and runs the platform."),
        ("When was ORINNCO started?", f"ORINNCO was started on {FOUNDED[1]}."),
        ("What is ORINNCO?",
         f"ORINNCO (orinnco.com) is an online 3D virtual lab for life-science students: {N_MACHINES} lab machines, a hands-on "
         f"practical with a step-by-step tutor for each one, and {n_courses} certificate courses."),
        ("Where is ORINNCO based?", "Gorakhpur, Uttar Pradesh, India. It works online, in any browser, on a phone or a laptop."),
        ("How can I contact ORINNCO?", f"Email {L.CONTACT_EMAIL}, or message @orinnco.1x on Instagram."),
    ]
    faq_html = "".join(f"<h3>{E(q)}</h3><p>{E(a)}</p>" for q, a in faq)
    social_li = "".join(f'<li>{k}: <a href="{v}" rel="me">{"@orinnco.1x" if k != "Facebook" else "ORINNCO"}</a></li>'
                        for k, v in SOCIAL.items())
    body = f"""<h1>About ORINNCO</h1>
<p>ORINNCO is an online 3D virtual lab for life-science students. It has <a href="/machines/">{N_MACHINES} lab machines,
instruments and glassware</a>, a hands-on practical for every machine with a tutor that checks each step, and
<a href="/courses/">{n_courses} certificate courses</a>, and a free
<a href="/practice/">daily challenge with flashcards</a>. Colleges can use it as a portal for their students. It runs in any
browser, on a phone or a laptop, with no download. ORINNCO was started on {FOUNDED[1]}.</p>
<h2 id="founder">Founder</h2>
<div class="card founder"><img src="{FOUNDER_PHOTO}" alt="{FOUNDER}, founder of ORINNCO" width="160" height="160">
<div><p style="margin:0"><strong style="font-size:1.2rem">{FOUNDER}</strong><br>
<span class="muted">Founder of ORINNCO &middot; Gorakhpur, Uttar Pradesh, India</span></p>
<p style="margin:.6em 0 0"><strong>Education:</strong> {EDUCATION}, {UNIVERSITY[0]}</p>
<p style="margin:.4em 0 0">{FOUNDER} founded ORINNCO on {FOUNDED[1]} and builds and runs it: the 3D lab, the hands-on
practicals, the certificate courses and the college dashboard.</p>
<p style="margin:.6em 0 0"><a class="btn sm ghost" href="{FOUNDER_LINKEDIN}" rel="me">LinkedIn</a></p></div></div>
<h2>Contact</h2>
<ul><li>Email: <a href="mailto:{L.CONTACT_EMAIL}">{L.CONTACT_EMAIL}</a></li>{social_li}
<li>Website: <a href="/">orinnco.com</a></li></ul>
<h2>Questions</h2>{faq_html}"""
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "AboutPage", "@id": SITE + "/about/#page", "url": SITE + "/about/", "name": "About ORINNCO",
         "about": {"@id": SITE + "/#org"}, "mainEntity": {"@id": SITE + "/about/#founder"}},
        {"@type": "Person", "@id": SITE + "/about/#founder", "name": FOUNDER, "jobTitle": "Founder",
         "worksFor": {"@id": SITE + "/#org"}, "url": SITE + "/about/", "image": SITE + FOUNDER_PHOTO,
         "sameAs": [FOUNDER_LINKEDIN],
         "affiliation": {"@type": "CollegeOrUniversity", "name": UNIVERSITY[1], "address": "Gorakhpur, Uttar Pradesh, India"},
         "knowsAbout": ["Biochemistry", "Laboratory instruments", "Virtual labs"],
         "address": {"@type": "PostalAddress", "addressLocality": "Gorakhpur", "addressRegion": "Uttar Pradesh", "addressCountry": "IN"}},
        {"@type": "Organization", "@id": SITE + "/#org", "name": "ORINNCO", "url": SITE + "/", "logo": SITE + "/favicon.svg",
         "email": L.CONTACT_EMAIL, "foundingDate": FOUNDED[0], "founder": {"@id": SITE + "/about/#founder"},
         "sameAs": list(SOCIAL.values())},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                                             for q, a in faq]}]}
    write("/about/", page(f"About ORINNCO and its founder {FOUNDER}", f"ORINNCO is a 3D virtual lab for life-science "
                          f"students, founded by {FOUNDER} in Gorakhpur, Uttar Pradesh, India, on {FOUNDED[1]}.", "/about/",
                          body, jsonld=ld, active="/about/"))
    return ["/about/"]


def build_other_courses():
    """Courses outside the lab sciences (engineering, commerce, law, UPSC ...): kept on their own page so the
    home page can focus on lab courses."""
    from core import edu_data as ED
    cats = [k for k in ED.CATEGORIES if "Engineering" in k or "Commerce" in k]
    secs = []
    for k in cats:
        label = k.split(" ", 1)[1] if " " in k else k
        cards = "".join(f'<div class="card"><h3 style="margin:0 0 .3em">{E(c["name"])}</h3>'
                        f'<p class="muted" style="margin:0 0 .4em">{E(c.get("duration", ""))}</p><p style="margin:0">{E(c.get("about", ""))}</p></div>'
                        for c in ED.CATEGORIES[k])
        secs.append(f'<h2>{E(label)}</h2><div class="grid">{cards}</div>')
    n = sum(len(ED.CATEGORIES[k]) for k in cats)
    body = f"""<h1>Other courses in the Education Hub</h1>
<p>ORINNCO is made for lab courses: <strong>Biotechnology, Biochemistry, Microbiology, B.Pharm and BMLT</strong>, along with
medical, nursing and allied health courses. The Education Hub also covers the {n} courses below, with subjects year by year,
entrance exams, free official resources, practice questions, FAQs and careers.</p>
<p><a class="btn" href="/signup/">Open the Education Hub (free account) &rarr;</a> <a class="btn ghost" href="/#lab-courses">Lab courses</a></p>
{"".join(secs)}"""
    write("/other-courses/", page("Other courses: engineering, commerce, law, UPSC and more – ORINNCO",
                                  "Engineering, BCA, B.Com, BBA, law, design, architecture, UPSC, hotel management and journalism "
                                  "in the ORINNCO Education Hub: subjects, entrance exams, resources and careers.",
                                  "/other-courses/", body))
    return ["/other-courses/"]


# ------------------------------------------------------------------ sitemap
def build_sitemap(paths):
    today = dt.date.today().isoformat()
    rows = [("/", "weekly", "1.0")] + ([("/body/", "monthly", "0.9")] if (DOCS / "body").exists() else []) \
        + ([("/practice/", "daily", "0.9")] if (DOCS / "practice").exists() else []) \
        + [(p, "monthly", "0.8" if p.count("/") <= 2 else "0.6") for p in paths]
    urls = "\n".join(f"  <url>\n    <loc>{SITE}{p}</loc>\n    <lastmod>{today}</lastmod>\n"
                     f"    <changefreq>{f}</changefreq>\n    <priority>{pr}</priority>\n  </url>" for p, f, pr in rows)
    (DOCS / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      f"{urls}\n</urlset>\n", encoding="utf-8")


def build():
    build_legal()
    paths = build_machines() + build_courses() + build_about() + build_other_courses() + ["/legal/", "/brochure/"]
    build_sitemap(paths)
    return paths


if __name__ == "__main__":
    out = build()
    print(f"wrote {len(out)} pages and sitemap.xml")
