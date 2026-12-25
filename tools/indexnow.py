"""Tell Bing (and the other IndexNow search engines: Yandex, Seznam, Naver...) which orinnco.com pages
changed, so they are crawled within minutes instead of days. ChatGPT search and Copilot draw on Bing's index.

The key is the file docs/<32 hex>.txt, served at https://orinnco.com/<key>.txt (IndexNow keys are public by design).

  python tools/indexnow.py --all                 every page in docs/sitemap.xml
  python tools/indexnow.py BEFORE_SHA AFTER_SHA  pages added, changed or deleted between two commits
  add --dry-run to print the list without sending
"""
import json, re, subprocess, sys, urllib.error, urllib.request
from pathlib import Path

SITE, HOST = "https://orinnco.com", "orinnco.com"
ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SKIP_DIRS = ("lab/", "app/", "login/", "signup/", "plans/", "college/", "verify/")  # noindex pages


def key():
    keys = [p for p in DOCS.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(keys) != 1:
        sys.exit(f"expected one IndexNow key file in docs/, found {len(keys)}")
    return keys[0].stem


def page_url(rel):
    """docs-relative path of an index.html -> its public URL, or None if it is not a page to index."""
    if not rel.endswith("index.html") or rel.startswith(SKIP_DIRS):
        return None
    f = DOCS / rel
    if f.exists() and 'name="robots" content="noindex"' in f.read_text(encoding="utf-8", errors="ignore"):
        return None
    return SITE + "/" + rel[: -len("index.html")]


def all_urls():
    return re.findall(r"<loc>([^<]+)</loc>", (DOCS / "sitemap.xml").read_text(encoding="utf-8"))


def changed_urls(before, after):
    out = subprocess.run(["git", "-C", str(ROOT), "diff", "--name-only", before, after, "--", "docs"],
                         capture_output=True, text=True, check=True).stdout.split()
    urls = {page_url(p[len("docs/"):]) for p in out}
    return sorted(u for u in urls if u)


def submit(urls):
    body = json.dumps({"host": HOST, "key": key(), "keyLocation": f"{SITE}/{key()}.txt", "urlList": urls[:10000]}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    dry = "--dry-run" in sys.argv
    urls = all_urls() if args == ["--all"] or not args else changed_urls(args[0], args[1])
    print(f"{len(urls)} URL(s)")
    for u in urls[:15]:
        print(" ", u)
    if not urls or dry:
        sys.exit(0)
    status = submit(urls)
    print("IndexNow answered", status)   # 200 or 202 = accepted
    sys.exit(0 if status in (200, 202) else 1)
