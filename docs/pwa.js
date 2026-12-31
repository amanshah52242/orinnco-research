// Makes orinnco.com installable. Buttons with data-install appear only where installing is possible.
(function () {
  if ("serviceWorker" in navigator && location.protocol === "https:" || location.hostname === "localhost")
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
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready); else ready();
})();
