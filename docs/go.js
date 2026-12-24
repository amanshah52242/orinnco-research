// Every orinnco.com link to the ORINNCO app goes through this file.
//
// APPS lists the servers that run the app, best first. Each visit checks the first
// one's /orinnco-health (answered by deploy/Caddyfile); if it does not say "ok"
// within a moment, the next one is tried. The last one is used without a check.
// So if a free server is stopped or becomes paid, people are sent to the backup
// on their own, and moving to a new server means adding its address here.
(function () {
  var APPS = [
    "https://app.orinnco.com",                 // own server (deploy/setup.sh)
    "https://orinnco-research.streamlit.app"   // Streamlit Community Cloud (always-on backup)
  ];
  var WAIT_MS = 2500;
  var REMEMBER_MS = 5 * 60 * 1000;

  var meta = document.querySelector('meta[name="orn-target"]');
  var target = meta ? meta.getAttribute("content") : "/";
  var params = new URLSearchParams(location.search);

  if (target === "verify") {
    // orinnco.com/verify/?id=ID  ->  certificate check on the Plans page
    var id = (params.get("id") || params.get("verify") || "").trim();
    params.delete("id");
    params.delete("verify");
    target = "/pricing";
    if (id) params.set("verify", id);
    else params.set("tab", "verify");
  }

  function go(base) {
    var url = new URL(base + target);
    params.forEach(function (value, key) { url.searchParams.set(key, value); });
    url.hash = location.hash;
    var link = document.getElementById("go");
    if (link) link.href = url.toString();
    location.replace(url.toString());
  }

  function remembered() {
    try {
      var saved = JSON.parse(sessionStorage.getItem("orn-app") || "null");
      if (saved && Date.now() - saved.t < REMEMBER_MS && APPS.indexOf(saved.base) >= 0) return saved.base;
    } catch (e) { /* storage blocked: just check again */ }
    return null;
  }

  function remember(base) {
    try { sessionStorage.setItem("orn-app", JSON.stringify({ base: base, t: Date.now() })); } catch (e) { /* ignore */ }
  }

  function healthy(base) {
    var ctrl = window.AbortController ? new AbortController() : null;
    var timer = setTimeout(function () { if (ctrl) ctrl.abort(); }, WAIT_MS);
    return fetch(base + "/orinnco-health", { mode: "cors", cache: "no-store", signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) { return r.ok ? r.text() : ""; })
      .then(function (t) { return t.trim() === "ok"; })
      .catch(function () { return false; })
      .then(function (ok) { clearTimeout(timer); return ok; });
  }

  function pick(i) {
    var last = APPS[APPS.length - 1];
    if (i >= APPS.length - 1 || !window.fetch) { remember(last); go(last); return; }
    healthy(APPS[i]).then(function (ok) {
      if (ok) { remember(APPS[i]); go(APPS[i]); } else { pick(i + 1); }
    });
  }

  var known = remembered();
  if (known) go(known); else pick(0);
})();
