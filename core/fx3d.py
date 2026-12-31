"""3D visuals and optional click sounds for ORINNCO Research.

- render_dna_hero(): a rotating 3D DNA double helix (plain HTML canvas, no extra libraries).
- render_sound(): soft click sounds on buttons, only when the user turns sound on (off by default).
- FX_CSS: 3D tilt effect when hovering over cards.
"""
import os

import streamlit as st
import streamlit.components.v1 as components

FX_CSS = """
<style>
/* 3D hover effect on cards */
div[data-testid="stMetric"], .research-card {
    transition: transform 0.25s ease, box-shadow 0.25s ease !important;
    transform-style: preserve-3d;
}
div[data-testid="stMetric"]:hover, .research-card:hover {
    transform: perspective(700px) rotateX(5deg) rotateY(-5deg) translateY(-4px) scale(1.02) !important;
    box-shadow: 0 0 0 1px rgba(56,189,248,0.7), 0 14px 34px rgba(56,189,248,0.35),
                0 0 24px rgba(167,139,250,0.35) !important;
}
/* Neon glow on buttons */
.stButton button:hover, [data-testid="stFormSubmitButton"] button:hover {
    box-shadow: 0 0 14px rgba(56,189,248,0.65) !important;
}
/* Sound on/off button in the dark top bar */
.st-key-topbar_sound button {
    background: transparent !important; color: #ffffff !important;
    border: 1px solid rgba(255,255,255,0.35) !important;
}
/* The hidden sound helper must not take space */
.st-key-orinnco_sound, .st-key-orinnco_dock { display: none !important; }
</style>
"""

DNA_HTML = """
<div id="wrap" style="position:relative;width:100%;height:__H__px;border-radius:18px;overflow:hidden;
     background:radial-gradient(circle at 30% 40%, #1e3a8a 0%, #0b1022 55%, #05070f 100%);">
  <canvas id="dna" style="width:100%;height:100%;display:block"></canvas>
  <div style="position:absolute;left:28px;bottom:18px;font-family:sans-serif;color:#e2e8ff;
       text-shadow:0 0 12px rgba(56,189,248,0.9);">
    <div style="font-size:12px;letter-spacing:4px;color:#7dd3fc">ORINNCO RESEARCH</div>
    <div style="font-size:22px;font-weight:700">Research Beyond Boundaries.</div>
  </div>
  <div style="position:absolute;right:24px;top:16px;font:11px monospace;letter-spacing:2px;color:#34d399;
       text-shadow:0 0 8px #34d399;">&#9679; GENOME SCAN ONLINE</div>
  <div style="position:absolute;inset:10px;pointer-events:none;
       background:
        linear-gradient(#38bdf8,#38bdf8) left top/22px 2px no-repeat, linear-gradient(#38bdf8,#38bdf8) left top/2px 22px no-repeat,
        linear-gradient(#38bdf8,#38bdf8) right top/22px 2px no-repeat, linear-gradient(#38bdf8,#38bdf8) right top/2px 22px no-repeat,
        linear-gradient(#38bdf8,#38bdf8) left bottom/22px 2px no-repeat, linear-gradient(#38bdf8,#38bdf8) left bottom/2px 22px no-repeat,
        linear-gradient(#38bdf8,#38bdf8) right bottom/22px 2px no-repeat, linear-gradient(#38bdf8,#38bdf8) right bottom/2px 22px no-repeat;
       opacity:0.8;"></div>
</div>
<script>
(function () {
  const canvas = document.getElementById("dna");
  const ctx = canvas.getContext("2d");
  const PAIRS = [["#38bdf8", "#f472b6"], ["#a78bfa", "#facc15"], ["#34d399", "#fb7185"], ["#f472b6", "#38bdf8"]];
  const reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let W = 0, H = 0, t = 0, mouseX = 0.5, mouseY = 0.5;
  const stars = Array.from({length: 70}, () => [Math.random(), Math.random(), Math.random() * 1.5 + 0.3]);

  function resize() {
    const r = canvas.getBoundingClientRect(), d = window.devicePixelRatio || 1;
    W = r.width; H = r.height; canvas.width = W * d; canvas.height = H * d;
    ctx.setTransform(d, 0, 0, d, 0, 0);
  }
  window.addEventListener("resize", resize);
  canvas.addEventListener("mousemove", e => {
    const r = canvas.getBoundingClientRect();
    mouseX = (e.clientX - r.left) / r.width; mouseY = (e.clientY - r.top) / r.height;
  });

  function draw() {
    ctx.clearRect(0, 0, W, H);
    ctx.strokeStyle = "rgba(56,189,248,0.18)"; ctx.lineWidth = 1;   // neon perspective grid
    const hz = H * 0.62;
    for (let k = -12; k <= 12; k++) {
      ctx.beginPath(); ctx.moveTo(W / 2 + k * W * 0.02, hz); ctx.lineTo(W / 2 + k * W * 0.12, H); ctx.stroke();
    }
    for (let k = 0; k < 7; k++) {
      const y = hz + (H - hz) * Math.pow(((k + (t * 0.6) % 1) / 7), 1.8);
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
    }
    for (const s of stars) {                       // background particles
      ctx.fillStyle = "rgba(186,230,253," + (0.25 + 0.5 * s[2] / 1.8) + ")";
      const x = ((s[0] * W) + t * 8 * s[2]) % W;
      ctx.beginPath(); ctx.arc(x, s[1] * H, s[2], 0, 6.283); ctx.fill();
    }
    const n = 34, R = Math.min(H * 0.28, 70), cy = H * 0.42;
    const tilt = (mouseY - 0.5) * 0.6;              // mouse tilts the helix
    const spin = t * 1.2 + (mouseX - 0.5) * 2;
    const pts = [];
    for (let i = 0; i < n; i++) {
      const x = W * 0.06 + (W * 0.88) * i / (n - 1);
      const a = i * 0.42 + spin;
      for (let s = 0; s < 2; s++) {
        const ang = a + s * Math.PI;
        const y = Math.cos(ang) * R, z = Math.sin(ang) * R;
        pts.push({i, s, x, y: cy + y * Math.cos(tilt) - z * Math.sin(tilt) * 0.4, z});
      }
    }
    for (let i = 0; i < n; i++) {                  // base-pair rungs
      const a = pts[2 * i], b = pts[2 * i + 1], c = PAIRS[i % 4];
      const g = ctx.createLinearGradient(a.x, a.y, b.x, b.y);
      g.addColorStop(0, c[0]); g.addColorStop(1, c[1]);
      ctx.strokeStyle = g; ctx.globalAlpha = 0.35; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
    }
    pts.sort((p, q) => p.z - q.z);                   // far atoms first (depth)
    for (const p of pts) {
      const depth = (p.z / R + 1) / 2;               // 0 = back, 1 = front
      const r = 3 + depth * 6;
      const col = p.s ? "#f472b6" : "#38bdf8";
      ctx.globalAlpha = 0.35 + depth * 0.65;
      const g = ctx.createRadialGradient(p.x - r / 3, p.y - r / 3, 1, p.x, p.y, r);
      g.addColorStop(0, "#ffffff"); g.addColorStop(1, col);
      ctx.shadowColor = col; ctx.shadowBlur = 6 + depth * 14;
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, 6.283); ctx.fill();
    }
    ctx.shadowBlur = 0; ctx.globalAlpha = 1;
    const sx = ((t * 160) % (W + 200)) - 100;         // holographic scan line
    const sg = ctx.createLinearGradient(sx - 60, 0, sx + 60, 0);
    sg.addColorStop(0, "rgba(52,211,153,0)"); sg.addColorStop(0.5, "rgba(52,211,153,0.22)"); sg.addColorStop(1, "rgba(52,211,153,0)");
    ctx.fillStyle = sg; ctx.fillRect(sx - 60, 0, 120, H);
  }
  function loop() { t += 0.012; draw(); if (!reduce) requestAnimationFrame(loop); }
  resize(); loop();
})();
</script>
"""

SOUND_HTML = """
<script>
(function () {
  const P = window.parent, d = P.document;
  if (!d.getElementById("orinnco-sound-js")) {
    const s = d.createElement("script");
    s.id = "orinnco-sound-js";
    s.textContent = `
      window.__orinncoBlip = function (freq) {
        try {
          const A = window.AudioContext || window.webkitAudioContext;
          const ctx = window.__orinncoCtx || (window.__orinncoCtx = new A());
          const now = ctx.currentTime, f = freq || 660;
          const flt = ctx.createBiquadFilter(); flt.type = "lowpass"; flt.frequency.value = 2400;
          flt.connect(ctx.destination);
          [[0, f * 1.6, f * 0.8, "triangle"], [0.05, f * 2.4, f * 2.4, "sine"]].forEach(function (n) {
            const o = ctx.createOscillator(), g = ctx.createGain(), s0 = now + n[0];
            o.type = n[3]; o.frequency.setValueAtTime(n[1], s0);
            o.frequency.exponentialRampToValueAtTime(n[2], s0 + 0.08);
            g.gain.setValueAtTime(0.0001, s0);
            g.gain.exponentialRampToValueAtTime(0.05, s0 + 0.008);
            g.gain.exponentialRampToValueAtTime(0.0001, s0 + 0.11);
            o.connect(g).connect(flt); o.start(s0); o.stop(s0 + 0.12);
          });
        } catch (e) {}
      };
      document.addEventListener("click", function (e) {
        if (!window.__orinncoSoundOn) return;
        if (e.target.closest("button, a, [role=tab], [role=option], [role=radio], label")) window.__orinncoBlip(660);
      }, true);
    `;
    d.head.appendChild(s);
  }
  const wasOn = !!P.__orinncoSoundOn;
  P.__orinncoSoundOn = __ON__;
  if (__ON__ && !wasOn && P.__orinncoBlip) P.__orinncoBlip(880);
})();
</script>
"""


def apply_fx_css():
    st.markdown(FX_CSS, unsafe_allow_html=True)


def render_dna_hero(height=230):
    """Rotating 3D DNA helix banner. Move the mouse over it to tilt it."""
    components.html(DNA_HTML.replace("__H__", str(int(height))), height=height + 6)


def ui_script():
    """The scripts of render_sound() and render_dock() as one file. tools/build_static_lab.py saves it in docs/lab/."""
    parts = [SOUND_HTML.replace("__ON__", "window.__ornSound"), DOCK_HTML, LOADER_JS, PLACE_JS]
    return "\n".join(x.replace("<script>", "").replace("</script>", "").strip() for x in parts) + "\n"


@st.cache_resource(show_spinner=False)
def _ui_name():
    """Name of the published file, or None when it was not built from this code (then the scripts are sent as before)."""
    from core.static_lab import ROOT, digest
    name = f"ui-{digest(ui_script())}.js"
    return name if os.path.exists(os.path.join(ROOT, "docs", "lab", name)) else None


def _ui_url():
    from core.static_lab import base_url
    base, name = base_url(), _ui_name()
    return f"{base}/{name}" if base and name else None


def render_sound():
    """Hidden helper that plays a soft click sound on buttons when sound is on."""
    if _ui_url():
        return   # render_dock() loads one file for everything
    on = "true" if st.session_state.get("sound_on", False) else "false"
    with st.container(key="orinnco_sound"):
        components.html(SOUND_HTML.replace("__ON__", on), height=0)


def sound_toggle_button():
    """🔊 / 🔇 button for the top bar. Sound is off by default."""
    on = st.session_state.get("sound_on", False)
    if st.button("🔊" if on else "🔇", key="topbar_sound",
                 help="Click sounds: on" if on else "Click sounds: off"):
        st.session_state["sound_on"] = not on
        st.rerun()


DOCK_HTML = r"""
<script>
(function () {
  const d = window.parent.document;
  if (d.getElementById("orinnco-dock-js")) return;          // already running
  const s = d.createElement("script");
  s.id = "orinnco-dock-js";
  s.textContent = `
  (function () {
    // Groups of buttons that magnify like the macOS Dock.
    // axis "x" = a row of buttons, "y" = a column (the Menu drawer).
    const GROUPS = [
      {sel: ".st-key-orinnco_topbar, .st-key-orinnco_menu", axis: "x", origin: "center top", lift: 4, max: 0.28},
      {sel: ".st-key-orinnco_menu_panel", axis: "y", origin: "left center", lift: 0, max: 0.10},
      {sel: ".st-key-orinnco_footer", axis: "x", origin: "center bottom", lift: -4, max: 0.38},
    ];
    const RANGE = 210;                        // max extra size, reach in px
    let active = [], pending = null;

    function buttonsOf(g) {
      return Array.from(document.querySelectorAll(g.sel)).flatMap(c => Array.from(c.querySelectorAll("button")));
    }
    function reset(list) {
      list.forEach(b => { b.style.transform = ""; b.style.zIndex = ""; });
    }
    function update(x, y) {
      pending = null;
      const target = document.elementFromPoint(x, y);
      const g = GROUPS.find(g => target && target.closest(g.sel));
      const now = g ? buttonsOf(g) : [];
      reset(active.filter(b => !now.includes(b)));
      active = now;
      if (!g) return;
      now.forEach(b => {
        const r = b.getBoundingClientRect();
        if (!r.width) return;
        const c = g.axis === "x" ? r.left + r.width / 2 : r.top + r.height / 2;
        const dist = Math.abs((g.axis === "x" ? x : y) - c);
        const k = Math.max(0, 1 - dist / RANGE);
        const ease = k * k * (3 - 2 * k);                  // smooth falloff to the neighbours
        const scale = 1 + g.max * ease;
        b.style.transition = "transform 90ms ease-out";
        b.style.transformOrigin = g.origin;
        b.style.transform = "translateY(" + (g.lift * ease) + "px) scale(" + scale.toFixed(3) + ")";
        b.style.zIndex = ease > 0.5 ? "5" : "";
      });
    }
    document.addEventListener("mousemove", e => {
      if (pending) return;
      const x = e.clientX, y = e.clientY;
      pending = requestAnimationFrame(() => update(x, y));
    }, {passive: true});
    document.addEventListener("mouseleave", () => { reset(active); active = []; });
  })();
  `;
  d.head.appendChild(s);
})();
</script>
"""


# Loading globe: while the app is working after a click, the ORINNCO globe flies to the middle of the screen and
# spins. Added once to the page itself (outside Streamlit's elements), so it never dims or reloads with them.
LOADER_JS = r"""
<script>
(function () {
  const d = window.parent.document;
  if (d.getElementById("orn-loader")) return;
  const css = d.createElement("style");
  css.id = "orn-loader-css";
  css.textContent = `
  #orn-loader { position: fixed; inset: 0; z-index: 1000005; display: flex; align-items: center; justify-content: center;
                pointer-events: none; visibility: hidden; opacity: 0; }
  body:has(.stApp[data-test-script-state="running"]) #orn-loader,
  body:has([data-testid="stStatusWidget"]) #orn-loader { visibility: visible; animation: orn-fade .18s ease-out .8s forwards; }
  body:has(.stApp[data-test-script-state="running"]) #orn-loader .orn-fly,
  body:has([data-testid="stStatusWidget"]) #orn-loader .orn-fly { animation: orn-fly .45s cubic-bezier(.2,.8,.2,1) .8s both; }
  #orn-loader .orn-fly { display: flex; flex-direction: column; align-items: center; gap: 8px; }
  #orn-loader .orn-disc { width: 112px; height: 112px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
                          background: radial-gradient(circle, rgba(15,23,52,.92) 0%, rgba(8,13,32,.78) 70%);
                          border: 1px solid rgba(56,189,248,.45); box-shadow: 0 0 28px rgba(56,189,248,.35), 0 0 60px rgba(244,114,182,.18); }
  #orn-loader .orn-globe { font-size: 66px; line-height: 1; display: inline-block; animation: orn-spin 1.1s linear infinite;
                           filter: drop-shadow(0 0 14px rgba(56,189,248,.75)); }
  #orn-loader .orn-text { font: 700 12px/1 system-ui, sans-serif; letter-spacing: 4px; color: #bfe6ff;
                          text-shadow: 0 0 10px rgba(56,189,248,.6); }
  @keyframes orn-fade { from { opacity: 0; } to { opacity: 1; } }
  @keyframes orn-fly { from { transform: translate(-44vw, -44vh) scale(.25); } to { transform: translate(0, 0) scale(1); } }
  @keyframes orn-spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
  @media (prefers-reduced-motion: reduce) { #orn-loader .orn-globe, #orn-loader .orn-fly { animation-duration: 3s; } }
  `;
  d.head.appendChild(css);
  const el = d.createElement("div");
  el.id = "orn-loader";
  el.setAttribute("aria-hidden", "true");
  el.innerHTML = '<div class="orn-fly"><div class="orn-disc"><span class="orn-globe">\u{1F310}</span></div><div class="orn-text">LOADING</div></div>';
  d.body.appendChild(el);
})();
</script>
"""


# After a browser refresh: the same tabs are opened and the page is scrolled to where it was. Only this browser tab knows it.
PLACE_JS = r"""
<script>
(function () {
  const d = window.parent.document;
  if (d.getElementById("orn-place-js")) return;
  const s = d.createElement("script");
  s.id = "orn-place-js";
  s.textContent = `
  (function () {
    const KEY = "orinnco-place", main = () => document.querySelector('[data-testid="stMain"]');
    const lists = () => [...document.querySelectorAll('[data-testid="stMain"] [role="tablist"]')];
    const here = () => location.pathname + location.search;
    window.addEventListener("pagehide", () => { try {
      sessionStorage.setItem(KEY, JSON.stringify({ at: here(), top: main() ? main().scrollTop : 0,
        tabs: lists().map(l => { const t = l.querySelector('[aria-selected="true"]'); return t ? t.innerText.trim() : ""; }) }));
    } catch (e) {} });
    let saved = null;
    try { saved = JSON.parse(sessionStorage.getItem(KEY)); sessionStorage.removeItem(KEY); } catch (e) {}
    const nav = performance.getEntriesByType("navigation")[0];
    if (!saved || !nav || nav.type !== "reload" || saved.at !== here()) return;
    let left = 50; const done = new Set();
    const stop = () => { left = 0; };
    ["wheel", "touchstart", "keydown", "pointerdown"].forEach(e => window.addEventListener(e, stop, { once: true, passive: true }));
    (function step() {
      if (left-- <= 0 || saved.at !== here()) return;
      lists().forEach((l, i) => {
        if (!saved.tabs[i] || done.has(i)) return;
        const t = [...l.querySelectorAll('[role="tab"]')].find(x => x.innerText.trim() === saved.tabs[i]);
        if (t) { done.add(i); if (t.getAttribute("aria-selected") !== "true") t.click(); }
      });
      const m = main(), tabsReady = saved.tabs.every((t, i) => !t || done.has(i));
      if (m && tabsReady && m.scrollHeight - m.clientHeight >= saved.top - 2) {
        m.scrollTop = saved.top;
        if (left > 6) left = 6;      // a few more times while pictures are still arriving
      }
      setTimeout(step, 200);
    })();
  })();`;
  d.head.appendChild(s);
})();
</script>
"""


def render_dock():
    """macOS Dock-style magnification for the top bar, Menu drawer and footer buttons."""
    url = _ui_url()
    with st.container(key="orinnco_dock"):
        if url:  # COST: the browser takes the scripts from orinnco.com once and keeps them; the server sends one line
            on = "true" if st.session_state.get("sound_on", False) else "false"
            components.html(f'<script>window.__ornSound={on}</script><script src="{url}"></script>', height=0)
            return
        components.html(DOCK_HTML + LOADER_JS + PLACE_JS, height=0)


BG_HTML = r"""
<script>
(function () {
  const d = window.parent.document;
  if (d.getElementById("orinnco-bg-js")) return;          // already running
  const s = d.createElement("script");
  s.id = "orinnco-bg-js";
  s.textContent = `
  (function () {
    const c = document.createElement("canvas");
    c.id = "orinnco-bg";
    c.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;z-index:0;pointer-events:none;";
    document.body.prepend(c);
    const ctx = c.getContext("2d");
    const reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const PAIRS = [["#38bdf8","#f472b6"],["#a78bfa","#facc15"],["#34d399","#fb7185"],["#f472b6","#38bdf8"]];
    let W = 0, H = 0, t = 0, mx = 0.5, my = 0.5, last = 0;
    const stars = Array.from({length: 110}, () => [Math.random(), Math.random(), Math.random() * 1.6 + 0.3]);
    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      W = window.innerWidth; H = window.innerHeight;
      c.width = W * dpr; c.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    window.addEventListener("resize", resize);
    window.addEventListener("mousemove", e => { mx = e.clientX / W; my = e.clientY / H; });

    function helix(cy, R, n, speed, alpha, phase) {
      const tilt = (my - 0.5) * 0.6, spin = t * speed + (mx - 0.5) * 2 + phase, pts = [];
      for (let i = 0; i < n; i++) {
        const x = -W * 0.05 + (W * 1.1) * i / (n - 1);
        const a = i * 0.38 + spin;
        for (let k = 0; k < 2; k++) {
          const ang = a + k * Math.PI, y = Math.cos(ang) * R, z = Math.sin(ang) * R;
          pts.push({k, x, y: cy + y * Math.cos(tilt) - z * Math.sin(tilt) * 0.4, z});
        }
      }
      ctx.lineWidth = 2;
      for (let i = 0; i < n; i++) {
        const a = pts[2*i], b = pts[2*i+1], col = PAIRS[i % 4];
        const g = ctx.createLinearGradient(a.x, a.y, b.x, b.y);
        g.addColorStop(0, col[0]); g.addColorStop(1, col[1]);
        ctx.strokeStyle = g; ctx.globalAlpha = 0.25 * alpha;
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
      }
      pts.sort((p, q) => p.z - q.z);
      for (const p of pts) {
        const dpt = (p.z / R + 1) / 2, r = (3 + dpt * 6) * R / 90, col = p.k ? "#f472b6" : "#38bdf8";
        ctx.globalAlpha = (0.3 + dpt * 0.7) * alpha;
        ctx.shadowColor = col; ctx.shadowBlur = 6 + dpt * 14;
        const g = ctx.createRadialGradient(p.x - r/3, p.y - r/3, 1, p.x, p.y, r);
        g.addColorStop(0, "#ffffff"); g.addColorStop(1, col);
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, 6.283); ctx.fill();
      }
      ctx.shadowBlur = 0; ctx.globalAlpha = 1;
    }

    function draw() {
      const bg = ctx.createRadialGradient(W * 0.3, H * 0.3, 0, W * 0.5, H * 0.5, Math.max(W, H) * 0.8);
      bg.addColorStop(0, "#14275a"); bg.addColorStop(0.5, "#0a1024"); bg.addColorStop(1, "#04060d");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
      ctx.strokeStyle = "rgba(56,189,248,0.13)"; ctx.lineWidth = 1;     // neon perspective grid
      const hz = H * 0.68;
      for (let k = -16; k <= 16; k++) { ctx.beginPath(); ctx.moveTo(W/2 + k*W*0.02, hz); ctx.lineTo(W/2 + k*W*0.12, H); ctx.stroke(); }
      for (let k = 0; k < 8; k++) {
        const y = hz + (H - hz) * Math.pow((k + (t * 0.6) % 1) / 8, 1.8);
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
      }
      for (const s of stars) {                                         // particles
        ctx.fillStyle = "rgba(186,230,253," + (0.2 + 0.4 * s[2] / 1.9) + ")";
        const x = ((s[0] * W) + t * 10 * s[2]) % W;
        ctx.beginPath(); ctx.arc(x, s[1] * H, s[2], 0, 6.283); ctx.fill();
      }
      helix(H * 0.30, Math.min(H * 0.10, 70), 40, 0.7, 0.35, 1.5);   // far, faint helix
      helix(H * 0.58, Math.min(H * 0.17, 120), 30, 1.1, 0.45, 0);    // main helix
      const sx = ((t * 180) % (W + 300)) - 150;                        // holographic scan line
      const sg = ctx.createLinearGradient(sx - 80, 0, sx + 80, 0);
      sg.addColorStop(0, "rgba(52,211,153,0)"); sg.addColorStop(0.5, "rgba(52,211,153,0.10)"); sg.addColorStop(1, "rgba(52,211,153,0)");
      ctx.fillStyle = sg; ctx.fillRect(sx - 80, 0, 160, H);
    }
    function loop(now) {
      if (!document.hidden && now - last > 33) { last = now; t += 0.02; draw(); }   // ~30 fps
      if (!reduce) requestAnimationFrame(loop);
    }
    resize(); draw(); requestAnimationFrame(loop);
  })();
  `;
  d.head.appendChild(s);
})();
</script>
"""

BG_CSS = """
<style>
/* Full-page 3D DNA background: make page backgrounds see-through */
html, body { background: #04060d !important; }
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] {
    background: transparent !important;
}
.stApp { z-index: 1; }
.st-key-orinnco_bg { display: none !important; }
</style>
"""


def render_background():
    """Animated 3D DNA scene behind every page (fixed, does not block clicks)."""
    st.markdown(BG_CSS, unsafe_allow_html=True)
    with st.container(key="orinnco_bg"):
        components.html(BG_HTML, height=0)
