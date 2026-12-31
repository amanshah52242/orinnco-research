// ORINNCO offline helper. The internet copy is always used first, so nobody gets an old page;
// the copy kept on the phone is only used when there is no internet.
const CACHE = "orinnco-4", LIBS = "orinnco-libs-1";
const CORE = ["/practice/", "/practice/practice.js", "/practice/practice.css", "/practice/data.json", "/pwa.js", "/manifest.webmanifest",
  "/icons/icon-192.png", "/icons/icon-512.png", "/favicon.svg", "/lab/sim/microscope.html", "/lab/sim/pcr.html",
  "/lab/extra.js", "/lab/parts.js", "/lab/lang.js", "/lab/hi.js"];
const THREE = "https://cdn.jsdelivr.net/npm/three@0.170.0/";   // the 3D library of the microscope and the PCR
const CORE_LIBS = [THREE + "build/three.module.min.js", THREE + "examples/jsm/controls/OrbitControls.js"];
// Kept when they are opened. Everything else (login, payment, the app itself) needs the internet and is never touched.
const KEEP = /^\/(practice|body|icons|lab\/sim|machines)\/|^\/lab\/(extra|parts|lang|hi)\.js$|^\/(pwa\.js|manifest\.webmanifest|favicon\.svg|site\.css)$/;
const LIB_HOSTS = ["cdn.jsdelivr.net", "cdnjs.cloudflare.com", "unpkg.com"];

self.addEventListener("install", e => {
  const keep = (name, list, how) => caches.open(name).then(c => Promise.all(list.map(u => c.add(new Request(u, how)).catch(() => {}))));
  e.waitUntil(Promise.all([keep(CACHE, CORE, { cache: "reload" }), keep(LIBS, CORE_LIBS, { mode: "cors" })]).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("orinnco-") && k !== CACHE && k !== LIBS).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

async function netFirst(req) {
  const c = await caches.open(CACHE), key = new URL(req.url).origin + new URL(req.url).pathname;
  try {
    const r = await fetch(req, { cache: "no-cache" });   // ask the website if it changed: an old page with new code would break
    if (r.status === 200) c.put(key, r.clone()).catch(() => {});
    return r;
  } catch (err) {
    const old = await c.match(key);
    if (old) return old;
    if (req.mode === "navigate") return (await c.match("/practice/")) || Response.error();
    throw err;
  }
}
async function libFirst(req) {           // the addresses carry a version number, so a kept copy never gets old
  const c = await caches.open(LIBS), old = await c.match(req.url);
  if (old) return old;
  const r = await fetch(req);
  if (r.ok && r.type !== "opaque") c.put(req.url, r.clone()).catch(() => {});
  return r;
}
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || e.request.headers.has("range")) return;
  if (u.origin === location.origin && KEEP.test(u.pathname)) e.respondWith(netFirst(e.request));
  else if (LIB_HOSTS.includes(u.hostname) && /@?\d+\.\d+/.test(u.pathname)) e.respondWith(libFirst(e.request));
});
