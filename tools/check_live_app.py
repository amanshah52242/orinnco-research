"""Opens the live app in a real browser and fails if the page stays empty (a plain request answers even when the app hangs)."""
import sys
import time

from playwright.sync_api import sync_playwright

BASE = "https://orinnco-research.streamlit.app/"
PAGES = {"": "Institution admin", "?auth=admin": "Institution Admin Login", "pricing": "ORINNCO Plans", "institutional": "What your institution receives"}

bad = 0
with sync_playwright() as p:
    browser = p.chromium.launch()
    for path, text in PAGES.items():
        page = browser.new_page()
        page.on("websocket", lambda ws: print("  websocket", ws.url.split("?")[0], flush=True))
        start = time.time()
        try:
            page.goto(BASE + path, timeout=60000)
            app = page.frame_locator("iframe[title='streamlitApp'], iframe[src*='/~/+/']").first
            app.get_by_text(text).first.wait_for(timeout=60000)
            page.wait_for_timeout(5000)
            body = app.locator("body").inner_text()
            print(f"OK   /{path} {time.time() - start:.0f}s, {len(body)} characters, phone app: {'ORINNCO phone app' in body}, "
                  f"monthly report: {'Monthly report (PDF)' in body}")
        except Exception as error:
            bad += 1
            print(f"DOWN /{path} after {time.time() - start:.0f}s: {str(error).splitlines()[0]}")
            for frame in page.frames:
                print("  frame", frame.url[:120], "|", frame.evaluate("document.body ? document.body.innerText : ''")[:900].replace("\n", " "))
        page.close()
sys.exit(bool(bad))
