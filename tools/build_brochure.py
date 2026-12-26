"""Build the institutional brochure: docs/brochure/index.html (orinnco.com/brochure/) and the same pages as a PDF.

Prices come from the app, so run this again after changing them:  python tools/build_brochure.py
The PDF needs Playwright with Chromium; without it only the web page is written.
"""
import base64
import io
import sys
from pathlib import Path

import qrcode

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import billing, institution as I  # noqa: E402
from core.courses import COURSES  # noqa: E402
from core.labdata import MACHINES  # noqa: E402

OUT = ROOT / "docs" / "brochure"
PDF = "ORINNCO-Institutional-Brochure.pdf"
RATE = billing.PLANS[billing.COLLEGE_SEAT_PLAN]["price"]
MAIL = "orinnco@zohomail.in"


def rs(x):
    return I.money(x, "INR")


def price_rows():
    out = ""
    for seats in (100, 250, 500, 1000):
        year = I.quote(seats, 1, "annual", RATE)["total"]
        two, three = (I.quote(seats, y, "advance", RATE)["total"] for y in (2, 3))
        out += f"<tr><td>{seats:,}</td><td>{rs(year)}</td><td>{rs(two)}</td><td>{rs(three)}</td></tr>"
    return out


def qr():
    code = qrcode.QRCode(box_size=8, border=1)
    code.add_data("https://orinnco.com/institutional/")
    code.make(fit=True)
    buf = io.BytesIO()
    code.make_image(fill_color="#0b1022", back_color="#ffffff").save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


CSS = """
:root{--ink:#10192f;--muted:#53607a;--navy:#0b1022;--blue:#1769aa;--sky:#7dd3fc;--line:#d8e0ee;--soft:#f1f6fc}
*{box-sizing:border-box}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0;background:#dfe6f1;color:var(--ink);font:16px/1.55 Inter,system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif}
a{color:var(--blue)}
.bar{position:sticky;top:0;z-index:2;display:flex;gap:12px;align-items:center;padding:10px 20px;background:var(--navy);color:#fff}
.bar b{letter-spacing:.2em;flex:1}.bar b a{color:#fff;text-decoration:none}
.btn{display:inline-block;padding:9px 16px;border-radius:8px;background:#38bdf8;color:#06213a;font-weight:700;text-decoration:none;font-size:14px}
.btn.line{background:none;color:#fff;border:1px solid #51607f}
.page{width:min(210mm,100%);margin:22px auto;background:#fff;padding:16mm 16mm 14mm;box-shadow:0 6px 24px #0b102230;position:relative}
h1,h2,h3{line-height:1.18;margin:0;text-wrap:balance}
h1{font-size:46px;letter-spacing:-.02em;font-weight:800}
h2{font-size:30px;letter-spacing:-.015em;font-weight:800;margin-bottom:8px}
h3{font-size:18px;margin-bottom:4px}
p{margin:0 0 10px}.lead{font-size:18px;color:var(--muted);max-width:60ch;margin-bottom:22px}
.cover{background:var(--navy);color:#fff;display:flex;flex-direction:column;gap:34px}
.cover .lead{color:#c9d5ee;margin:14px 0 0}
.brand{display:flex;align-items:center;gap:14px;font-weight:800;font-size:24px;letter-spacing:.16em}.brand img{width:54px}
.shots{display:grid;grid-template-columns:2fr 1fr;grid-template-rows:1fr 1fr;gap:10px}
.shots img{width:100%;height:100%;object-fit:cover;border-radius:10px;display:block;min-height:0}
.shots img:first-child{grid-row:1/3}
.nums{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;border-top:1px solid #33415f;padding-top:20px}
.nums b{display:block;font-size:34px;line-height:1.1;color:var(--sky)}.nums span{color:#c9d5ee;font-size:15px}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;margin-bottom:26px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:26px}
ul{margin:6px 0 0;padding-left:18px}li{margin-bottom:6px}
table{width:100%;border-collapse:collapse;margin:0 0 8px;font-variant-numeric:tabular-nums}
th{background:var(--navy);color:#fff;text-align:left;font-size:14px}th,td{padding:10px 12px}
td{border-bottom:1px solid var(--line)}.price td:not(:first-child),.price th:not(:first-child){text-align:right}
.price td:first-child{font-weight:700}
.note{color:var(--muted);font-size:14px}
.panel{background:var(--soft);padding:18px 20px;border-radius:10px}
.shot{width:100%;border-radius:10px;display:block}
ol.steps{list-style:none;padding:0;margin:0;counter-reset:s}
ol.steps li{counter-increment:s;padding-left:46px;position:relative;margin-bottom:16px}
ol.steps li:before{content:counter(s);position:absolute;left:0;top:0;width:32px;height:32px;border-radius:50%;background:var(--blue);color:#fff;font-weight:800;display:grid;place-items:center}
ol.steps b{display:block}
.fields td{padding:7px 12px;font-size:15px;vertical-align:top}.fields td:first-child{font-weight:700;width:36%}
.end{background:var(--navy);color:#fff;border-radius:12px;padding:22px 24px;display:flex;gap:22px;align-items:center;margin-top:24px}
.end img{width:118px;border-radius:8px}.end a{color:var(--sky)}.end p{margin:4px 0 0}
@media (max-width:700px){
 .page{padding:26px 18px;margin:0 0 10px}h1{font-size:34px}h2{font-size:25px}
 .three,.two{grid-template-columns:1fr}.bar{flex-wrap:wrap}.bar b{flex-basis:100%}
 .nums b{font-size:25px}.nums{gap:10px}.price th,.price td{padding:8px 6px;font-size:13px}.end{flex-direction:column;align-items:flex-start}
}
@page{size:A4;margin:0}
@media print{body{background:#fff}.bar{display:none}.page{width:210mm;height:297mm;margin:0;box-shadow:none;break-after:page;overflow:hidden}
 .page:last-of-type{break-after:auto}.shots{flex:1;min-height:0}}
"""


def html():
    n = f"{len(MACHINES)}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ORINNCO brochure for colleges and universities</title>
<meta name="description" content="What ORINNCO gives a college, what it costs ({rs(RATE)} per student per year) and how to fill in the partnership form, step by step.">
<link rel="canonical" href="https://orinnco.com/brochure/">
<meta property="og:title" content="ORINNCO for colleges and universities">
<meta property="og:description" content="Virtual labs for your whole institution: features, prices and how to apply.">
<meta property="og:image" content="https://orinnco.com/img/og-image.jpg">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<style>{CSS}</style>
</head>
<body>
<div class="bar"><b><a href="/">ORINNCO</a></b><a class="btn line" href="{PDF}" download>Download PDF</a><a class="btn" href="/institutional/">Apply now</a></div>

<section class="page cover">
  <div class="brand"><img src="../img/orinnco-globe.png" alt="">ORINNCO</div>
  <div><h1>A virtual laboratory for your whole institution</h1>
  <p class="lead">Lab practice, research tools and a teaching dashboard for colleges, universities, medical colleges and research institutes.</p></div>
  <div class="shots"><img src="../img/microscope.webp" alt="ORINNCO 3D microscope"><img src="../img/gel.webp" alt="ORINNCO gel electrophoresis lab"><img src="../img/pcr.webp" alt="ORINNCO PCR machine"></div>
  <div class="nums"><div><b>{n}</b><span>virtual lab machines and instruments</span></div><div><b>{len(COURSES)}</b><span>certificate courses</span></div><div><b>{rs(RATE)}</b><span>per student per year</span></div></div>
</section>

<section class="page">
  <h2>What your institution gets</h2>
  <p class="lead">Students practise before they touch the real machine. It opens in a browser on a phone or laptop, with nothing to install.</p>
  <div class="three">
    <div><h3>For students</h3><ul><li>{n} machines with tests and hands-on practicals</li><li>A tutor that checks each step</li><li>Certificates with an ID anyone can verify</li><li>Viva and exam practice</li></ul></div>
    <div><h3>For teachers</h3><ul><li>Homework and classwork on any machine</li><li>Submissions, grades and feedback</li><li>Activity of every student</li><li>Class leaderboard</li></ul></div>
    <div><h3>For researchers</h3><ul><li>Literature search</li><li>DNA, RNA and protein analysis</li><li>BLAST and 3D protein structures</li><li>Research project workspace</li></ul></div>
  </div>
  <div class="panel"><h3>For the management</h3>
  <div class="two"><ul><li>A Dean and an HOD or lab instructor manage each dashboard</li><li>A separate dashboard for every campus</li><li>Licence for the whole institution or only some departments</li></ul>
  <ul><li>Agreement and payment receipts as PDF</li><li>Reminders by email before a payment or the end date</li><li>Partner certificate with a public check on orinnco.com</li></ul></div></div>
  <div style="margin-top:26px"><h3>Which departments is it for?</h3><p>Biochemistry, biotechnology, microbiology, molecular biology, medical laboratory science, pharmacy and other life-science courses.</p>
  <p class="note">ORINNCO is simulation-based practice. It supports your real laboratory and does not replace the practical hours your university or council requires.</p></div>
</section>

<section class="page">
  <h2>Price</h2>
  <p class="lead">{rs(RATE)} per student per year. You choose the number of students, and 1, 2 or 3 years.</p>
  <table class="price"><tr><th>Students</th><th>1 year</th><th>2 years in advance ({I.ADVANCE_DISCOUNT[2]}% off)</th><th>3 years in advance ({I.ADVANCE_DISCOUNT[3]}% off)</th></tr>{price_rows()}</table>
  <p class="note">Total amounts. ORINNCO confirms the final price in your agreement. Outside India, the page shows your local price.</p>
  <div class="two" style="margin:26px 0">
    <div><h3>Pay every year</h3><p>For a 2 or 3 year agreement you can also pay {rs(RATE)} per student each year, without the advance discount. The price stays the same for the whole period, and you may stop after any paid year.</p></div>
    <div><h3>Pay in advance</h3><p>Pay once for all the years and save {I.ADVANCE_DISCOUNT[2]}% or {I.ADVANCE_DISCOUNT[3]}%. Pay online by UPI, card or net banking, or by bank transfer or cheque.</p></div>
  </div>
  <div class="panel two"><div><h3>Try it free first</h3><p style="margin:0">Ask for a pilot with up to {I.PILOT_SEATS} students for 2 to 4 weeks. If you continue, your students and their work stay in the same dashboard.</p></div>
  <div><h3>Add students later</h3><p style="margin:0">New admissions? Add seats at any time. You pay only for the days left in your paid year.</p></div></div>
  <div class="two" style="margin-top:26px"><div><h3>No surprises</h3><ul><li>Nothing is deducted automatically</li><li>Full refund if you write within 7 days of the first payment</li></ul></div>
  <div><h3>Your data</h3><ul><li>Used only to run the service</li><li>Never sold</li></ul></div></div>
</section>

<section class="page">
  <h2>How to fill in the form</h2>
  <p class="lead" style="margin-bottom:14px">Open <a href="/institutional/">orinnco.com/institutional</a>, or press Institutions at the top of ORINNCO. You do not need an account.</p>
  <h3>1. Set your numbers in the calculator</h3>
  <p>Enter the number of students, choose the years and how you want to pay. The total changes at once.</p>
  <img class="shot" src="calc.webp" alt="Price calculator with 500 students and 3 years" style="margin-bottom:18px">
  <h3>2. Press Apply for Partnership and fill in the details</h3>
  <table class="fields" style="margin-top:8px">
  <tr><td>Institution name and type</td><td>The full official name, and government, private or other</td></tr>
  <tr><td>Contact person, designation</td><td>For example the Principal, Director or HOD</td></tr>
  <tr><td>Official email</td><td>The agreement link comes to this address, so please check the spelling</td></tr>
  <tr><td>This licence is for</td><td>The whole institution, or selected departments with their names</td></tr>
  <tr><td>More than one campus?</td><td>One line for each other campus: name, students, admin name, admin email</td></tr>
  <tr><td>Dean / admin name, email</td><td>The person who will manage the dashboard. Leave empty if it is the contact person</td></tr></table>
  <h3 style="margin-top:16px">3. Press Send application</h3>
  <p>You get a number such as ORN-INST-2027-0001. Sending the form is free and does not sign anything.</p>
</section>

<section class="page">
  <h2>What happens after you apply</h2>
  <p class="lead">Four steps from the form to the first practical.</p>
  <div class="two"><ol class="steps">
    <li><b>ORINNCO checks the application</b>We may write to you if something is not clear.</li>
    <li><b>You receive a private link by email</b>Read the agreement there and download it as a PDF for your office.</li>
    <li><b>Your authorised person accepts and pays</b>Type the name and designation, tick the box and continue to payment.</li>
    <li><b>The dashboard switches on</b>The admin signs in with the email from the form, adds students, or shares the college join code.</li>
  </ol><img class="shot" src="form.webp" alt="The partnership application form"></div>
  <div class="two" style="margin-top:22px"><div><h3>Keep these ready</h3><ul><li>Number of students and departments</li><li>Official email of the institution</li><li>Name and email of the dashboard admin</li></ul></div>
  <div><h3>Only want a pilot?</h3><p>Press "Try a free pilot first" instead, and fill in the same short form. No payment is asked.</p></div></div>
  <div class="end"><img src="{qr()}" alt="QR code for orinnco.com/institutional"><div><h3>Apply or ask a question</h3>
  <p><a href="/institutional/">orinnco.com/institutional</a><br><a href="mailto:{MAIL}">{MAIL}</a><br>ORINNCO Research, Gorakhpur, Uttar Pradesh, India</p></div></div>
</section>
</body>
</html>
"""


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(html(), encoding="utf-8")


def build_pdf():
    import functools
    import glob
    import http.server
    import threading

    from playwright.sync_api import sync_playwright

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_a):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "docs")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    own = glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome")
    with sync_playwright() as p:
        browser = p.chromium.launch(**({"executable_path": own[0]} if own else {}))
        page = browser.new_page()
        page.goto(f"http://127.0.0.1:{server.server_port}/brochure/", wait_until="load")
        # links in the PDF must open the website, not this temporary server
        page.evaluate("document.querySelectorAll('a[href^=\"/\"]').forEach(a => a.href = 'https://orinnco.com' + a.getAttribute('href'))")
        page.emulate_media(media="print")
        for i, over in enumerate(page.eval_on_selector_all(".page", "x => x.map(e => e.scrollHeight - e.clientHeight)"), 1):
            if over > 1:
                raise SystemExit(f"Page {i} is too long by {over}px: shorten its text.")
        page.pdf(path=str(OUT / PDF), prefer_css_page_size=True, print_background=True)
        browser.close()
    server.shutdown()


if __name__ == "__main__":
    build()
    build_pdf()
    print("wrote docs/brochure/")
