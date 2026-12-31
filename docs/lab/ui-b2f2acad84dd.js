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
  P.__orinncoSoundOn = window.__ornSound;
  if (window.__ornSound && !wasOn && P.__orinncoBlip) P.__orinncoBlip(880);
})();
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
