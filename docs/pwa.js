// Makes orinnco.com installable. Buttons with data-install appear only where installing is possible.
(function () {
  var member = false; try { member = !!localStorage.getItem("orinnco-pass"); } catch (e) {}   // the app is for premium members
  if (member && "serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost"))
    addEventListener("load", function () { navigator.serviceWorker && navigator.serviceWorker.register("/sw.js").catch(function () {}); });
  var ask = null, ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  var installed = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
  function show(on) { document.querySelectorAll("[data-install]").forEach(function (b) { b.hidden = !on; }); }
  function ready() {
    show(!installed && (ios || !!ask));
    document.querySelectorAll("[data-install-tip]").forEach(function (p) { p.hidden = true; });
  }
  addEventListener("beforeinstallprompt", function (e) { e.preventDefault(); ask = e; show(!installed); });
  addEventListener("appinstalled", function () { installed = true; show(false); });
  document.addEventListener("click", function (e) {
    if (!e.target.closest || !e.target.closest("[data-install]")) return;
    if (ask) { ask.prompt(); ask = null; return; }
    document.querySelectorAll("[data-install-tip]").forEach(function (p) { p.hidden = false; });   // iPhone has no install popup
  });
  // In the installed app there is no address bar: every other page gets a way back to the app's home.
  function wayBack() {
    var app = installed; try { app = app || sessionStorage.getItem("orn-app-mode") === "1"; } catch (e) {}
    if (!app || window.top !== window || location.pathname.indexOf("/practice/") === 0) return;
    var own = document.querySelector("#top a[href='/']");     // Body Lens has its own header
    if (own) { own.href = "/practice/?from=app"; own.insertAdjacentText("afterbegin", "\u2190 "); own.setAttribute("aria-label", "Back to the ORINNCO app"); return; }
    var a = document.createElement("a");
    a.href = "/practice/?from=app"; a.textContent = "\u2190 App home";
    a.style.cssText = "position:fixed;z-index:99;left:12px;bottom:calc(14px + env(safe-area-inset-bottom));padding:13px 18px;border-radius:999px;background:#38bdf8;color:#0b1022;font:700 16px system-ui,sans-serif;text-decoration:none;box-shadow:0 6px 24px rgba(0,0,0,.5)";
    document.body.appendChild(a);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", wayBack); else wayBack();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready); else ready();
})();
