"""Write the short orinnco.com links that open the ORINNCO app (docs/<name>/index.html).

Each page forwards to the app through docs/go.js, keeping any ?query. The app's
address lives only in go.js, so moving the app to another server later means
changing that one line; links already printed on certificates or shared on
Instagram keep working.

Run:  python tools/build_link_pages.py
"""
from pathlib import Path

APP = "https://orinnco-research.streamlit.app"
DOCS = Path(__file__).resolve().parent.parent / "docs"

# name -> (path in the app, or "verify"; message shown while forwarding)
PAGES = {
    "app": ("/", "Opening ORINNCO"),
    "login": ("/?auth=login", "Opening ORINNCO log in"),
    "college-login": ("/?auth=admin", "Opening the institution admin login"),
    "signup": ("/?auth=signup", "Opening ORINNCO sign up"),
    "plans": ("/pricing", "Opening ORINNCO plans"),
    "college": ("/institutional", "Opening ORINNCO for colleges"),
    "institutional": ("/institutional", "Opening ORINNCO Institutional Partnership"),
    "verify": ("verify", "Checking the certificate"),
}

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<meta name="orn-target" content="{target}">
<meta http-equiv="refresh" content="4;url={fallback}">
<title>{message} - ORINNCO</title>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<style>
  html,body{{height:100%;margin:0}}
  body{{display:flex;align-items:center;justify-content:center;background:#0b1022;color:#e8edf8;
       font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;text-align:center}}
  img{{width:84px;height:84px;animation:spin 1.6s linear infinite}}
  @keyframes spin{{to{{transform:rotate(360deg)}}}}
  p{{margin:18px 0 6px;font-weight:600}}
  a{{color:#7fb2ff}}
</style>
</head>
<body>
<main>
  <img src="/img/orinnco-globe.png" alt="">
  <p>{message}&hellip;</p>
  <a id="go" href="{fallback}">Tap here if it does not open</a>
</main>
<script src="/go.js"></script>
</body>
</html>
"""


def build():
    for name, (target, message) in PAGES.items():
        fallback = APP + ("/pricing" if target == "verify" else target)
        out = DOCS / name / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(TEMPLATE.format(target=target, message=message,
                                       fallback=fallback.replace("&", "&amp;")), encoding="utf-8")
    return sorted(PAGES)


if __name__ == "__main__":
    print("wrote", ", ".join(build()))
