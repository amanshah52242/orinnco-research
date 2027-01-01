"""3D virtual lab machines (three.js) for the Education Hub.

Every machine runs in the student's browser: drag to rotate, scroll to zoom and
use the on-screen controls to operate it. A built-in tutor gives step-by-step
instructions (as text, and spoken aloud if voice is on), says when a step is
wrong, gives hints, and plays machine sounds while it runs.
These are learning SIMULATIONS. three.js is loaded from the jsDelivr CDN.
"""
import hashlib
import json
import os

import streamlit as st
import streamlit.components.v1 as components

THREE_VERSION = "0.170.0"
HEIGHT = 580
_EXTRA_FILES = ("extra.js", "parts.js", "lang.js", "hi.js")


def _extra_version():
    """Version of the browser-side features in docs/lab (look inside, fault finding, languages ...)."""
    h = hashlib.sha256()
    for name in _EXTRA_FILES:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "lab", name)
        try:
            with open(path, "rb") as f:
                h.update(f.read())
        except OSError:
            pass
    return h.hexdigest()[:10]


EXTRA_VERSION = _extra_version()

HEAD = """
<style>
  html,body{margin:0;background:#0b1022;font-family:system-ui,sans-serif;color:#e2e8ff;overflow:hidden}
  #wrap{position:relative;width:100%;height:__H__px}
  canvas{display:block}
  #ui{position:absolute;left:12px;top:12px;width:236px;max-height:calc(100% - 24px);overflow:auto;background:rgba(15,23,42,.9);
      border:1px solid #2b3550;border-radius:12px;padding:10px 12px;font-size:13px;box-sizing:border-box}
  #ui h4{margin:0 0 6px;color:#7dd3fc;font-size:14px}
  #ui label{display:block;margin-top:8px}
  #ui input[type=range]{width:100%}
  #ui button,#tutor button{margin:4px 4px 0 0;padding:5px 9px;border-radius:8px;border:1px solid #38bdf8;background:#13203d;
      color:#e2e8ff;cursor:pointer;font-size:12px}
  #ui button:hover{background:#1d3461}
  #ui button.on{background:#38bdf8;color:#04111f}
  #ui .row{display:flex;flex-wrap:wrap}
  #msg{margin-top:8px;padding:6px 8px;border-radius:8px;background:#13203d;min-height:18px;font-size:12px}
  #hint{position:absolute;left:50%;transform:translateX(-50%);bottom:8px;font-size:11px;color:#94a3b8;white-space:nowrap}
  #view{position:absolute;right:12px;top:12px;width:150px;height:150px;border-radius:50%;border:6px solid #111;background:#fff}
  #tutor{position:absolute;right:12px;bottom:26px;width:290px;max-height:330px;overflow:auto;background:rgba(15,23,42,.92);
      border:1px solid #2b3550;border-radius:12px;padding:9px 11px;font-size:12.5px;box-sizing:border-box}
  #tutor .th{display:flex;justify-content:space-between;align-items:center;color:#fbbf24}
  #tutor .th button{margin:0 0 0 4px;padding:2px 6px;font-size:11px}
  #tstep{margin-top:6px;font-weight:600;color:#e0f2fe}
  #tfb{margin-top:6px;padding:6px 8px;border-radius:8px;background:#13203d;transition:background .3s}
  #tfb.good{background:#064e3b}#tfb.bad{background:#7f1d1d}#tfb.warn{background:#78350f}#tfb.hint{background:#1e3a5f}
  /* MOBILE_LAYOUT: small screens get a compact control panel on top and the tutor at the bottom */
  @media (max-width: 640px) {
    #ui{left:6px;right:6px;top:6px;width:auto;max-height:36%;font-size:12px;padding:8px 10px}
    #tutor{left:6px;right:6px;bottom:22px;width:auto;max-height:30%;font-size:12px}
    #view{width:84px;height:84px;top:auto;bottom:calc(30% + 30px);right:8px;border-width:4px}
    #hint{display:none}
  }
  #tbar,#rbar{height:6px;border-radius:4px;background:#1e293b;margin-top:7px;overflow:hidden}
  #tbar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#38bdf8,#a78bfa);transition:width .4s}
  #rwrap{display:none;margin-top:7px;font-size:11.5px;color:#a7f3d0}
  #rbar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#22c55e,#facc15)}
  #tutor summary{margin-top:6px;cursor:pointer;color:#94a3b8;font-size:11.5px}
  #tlist{margin:4px 0 0;padding-left:18px;color:#94a3b8;font-size:11.5px}
  #tlist li.done{color:#4ade80;text-decoration:line-through}
  #tlist li.cur{color:#fde68a;font-weight:600}
  .shake{animation:shk .35s}
  @keyframes shk{20%{transform:translateX(-4px)}40%{transform:translateX(4px)}60%{transform:translateX(-3px)}80%{transform:translateX(3px)}}
  #bench{position:absolute;inset:0;z-index:4;overflow:auto;background:rgba(6,10,26,.96);padding:14px 314px 14px 16px;box-sizing:border-box;font-size:13px}
  #bench h3{margin:0 0 6px;color:#7dd3fc}
  #bench .bsub{margin:10px 0 6px;color:#fbbf24;font-weight:600}
  #bench .bexp{display:flex;flex-wrap:wrap;gap:8px}
  #bench .card{flex:1 1 170px;border:1px solid #2b3550;border-radius:10px;padding:8px;cursor:pointer;background:#111a33}
  #bench .card span{display:block;color:#94a3b8;font-size:12px;margin-top:3px}
  #bench .card.sel,#bench .chip.sel{border-color:#22c55e;background:#0f3d2a}
  #bench .bcat{margin-top:8px}
  #bench .chip{margin:4px 6px 0 0;padding:5px 9px;border:1px solid #2b3550;border-radius:999px;cursor:pointer;background:#111a33;font-size:12.5px}
  #bench .row{display:flex;flex-wrap:wrap}
  #bench button{margin:4px 6px 0 0;padding:6px 11px;border-radius:8px;border:1px solid #38bdf8;background:#13203d;color:#e2e8ff;cursor:pointer}
  #benchbtn{position:absolute;left:50%;transform:translateX(-50%);top:10px;z-index:3;padding:5px 11px;border-radius:8px;border:1px solid #fbbf24;background:#2a1f05;color:#fde68a;cursor:pointer;font-size:12px}
  #tutor{z-index:5}
  #err{position:absolute;inset:0;display:none;align-items:center;justify-content:center;text-align:center;padding:30px;color:#fca5a5}
  /* exam mode: no hints, no step list, every mistake is recorded */
  #tmodes{display:flex;gap:4px;margin-top:6px}
  #tmodes button{flex:1;margin:0;padding:4px 6px;font-size:11.5px}
  #tmodes button.on{background:#fbbf24;color:#1a1204;border-color:#fbbf24;font-weight:700}
  #texam{display:none;margin-top:6px;font-size:12px;color:#fde68a;align-items:center;justify-content:space-between}
  #texam button{margin:0;padding:3px 8px;font-size:11.5px;border-color:#fbbf24}
  body.exam #texam{display:flex} body.exam #tutor details{display:none} body.exam #why{display:none}
  body.exam #tutor{border-color:#fbbf24}
  body.exam #auto, body.exam #next, body.exam #reset, body.exam #benchbtn, body.exam #tpractice{display:none!important}
  body.exam #xbar button{display:none!important}
  #xexam{position:absolute;inset:0;z-index:9;display:none;overflow:auto;background:rgba(6,10,26,.97);padding:16px 18px;box-sizing:border-box;font-size:13px}
  #xexam h3{margin:0 0 4px;color:#fbbf24}
  #xexam .mx{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:10px 0}
  #xexam .mx div{background:#111a33;border:1px solid #2b3550;border-radius:10px;padding:8px;text-align:center}
  #xexam .mx b{display:block;font-size:22px;color:#e0f2fe}
  #xexam .mx span{font-size:11.5px;color:#94a3b8}
  #xexam .vd{padding:8px 10px;border-radius:8px;margin:6px 0}
  #xexam .vd.good{background:#064e3b;color:#a7f3d0} #xexam .vd.bad{background:#7f1d1d;color:#fecaca}
  #xexam table{width:100%;border-collapse:collapse;margin:6px 0;font-size:12px}
  #xexam td,#xexam th{padding:4px 6px;border-bottom:1px solid #1e293b;text-align:left;vertical-align:top}
  #xexam th{color:#94a3b8;font-weight:600}
  #xexam .t-safety_violation{color:#fca5a5;font-weight:700} #xexam .t-wrong_setting{color:#fde68a} #xexam .t-wrong_order{color:#93c5fd}
  #xexam ol{margin:4px 0;padding-left:20px} #xexam li.ok{color:#4ade80} #xexam li.no{color:#fca5a5}
  #xexam button{margin:8px 8px 0 0;padding:6px 12px;border-radius:8px;border:1px solid #38bdf8;background:#13203d;color:#e2e8ff;cursor:pointer}
  @media (max-width: 640px) { #xexam .mx{grid-template-columns:repeat(2,1fr)} }
</style>
<script type="importmap">
{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@__V__/build/three.module.min.js",
            "three/addons/":"https://cdn.jsdelivr.net/npm/three@__V__/examples/jsm/"}}
</script>
"""

COMMON_JS = r"""
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
const wrap = document.getElementById('wrap');
const renderer = new THREE.WebGLRenderer({antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
renderer.setSize(wrap.clientWidth, wrap.clientHeight);
wrap.prepend(renderer.domElement);
window.__lab3d_ok = true;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0b1022);
const camera = new THREE.PerspectiveCamera(40, wrap.clientWidth / wrap.clientHeight, 0.1, 100);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
scene.add(new THREE.HemisphereLight(0xdbeafe, 0x1e293b, 1.2));
const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(4, 6, 5); scene.add(sun);
const floor = new THREE.Mesh(new THREE.CircleGeometry(6, 48), new THREE.MeshStandardMaterial({color:0x111827}));
floor.rotation.x = -Math.PI/2; scene.add(floor);
const grid = new THREE.PolarGridHelper(6, 12, 6, 48, 0x1e3a5f, 0x1e3a5f); grid.position.y = 0.002; scene.add(grid);
const mat = (c, m=0.3, r=0.5) => new THREE.MeshStandardMaterial({color:c, metalness:m, roughness:r});
const glassMat = (c=0xe0f2fe, o=0.45) => new THREE.MeshStandardMaterial({color:c, transparent:true, opacity:o, roughness:0.1});
const at = (m, x, y, z, rx=0, ry=0, rz=0) => { m.position.set(x, y, z); m.rotation.set(rx, ry, rz); return m; };
const $ = id => document.getElementById(id);
const XT = window.__X = {busy: false};   // switches used by docs/lab/extra.js
const msg = t => { const m = $('msg'); if (m) m.innerHTML = t; };
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
let _lt = 0;
const frameDt = t => { const d = _lt ? Math.min((t - _lt) / 1000, 0.1) : 1 / 60; _lt = t; return d; };
window.addEventListener('resize', () => {
  renderer.setSize(wrap.clientWidth, wrap.clientHeight);
  camera.aspect = wrap.clientWidth / wrap.clientHeight; camera.updateProjectionMatrix();
});

// ---------- sound (Web Audio, starts after the first click) ----------
const Sound = (() => {
  let ctx = null, armed = false, on = true, motor = null, motorGain = null, noiseGain = null, noiseFilter = null, motor2 = null, motorLp = null;
  addEventListener('pointerdown', () => { armed = true; ac(); ctx.resume(); }, {capture: true});
  function ac() { return ctx || (ctx = new (window.AudioContext || window.webkitAudioContext)()); }
  function tone(f, d=0.12, type='sine', vol=0.07, when=0) {
    if (!armed || !on) return; const c = ac(), o = c.createOscillator(), g = c.createGain(), t = c.currentTime + when;
    o.type = type; o.frequency.setValueAtTime(f, t); g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + d);
    o.connect(g).connect(c.destination); o.start(t); o.stop(t + d + 0.03);
  }
  function sweep(f1, f2, d=0.3, vol=0.06) {
    if (!armed || !on) return; const c = ac(), o = c.createOscillator(), g = c.createGain(), t = c.currentTime;
    o.frequency.setValueAtTime(f1, t); o.frequency.exponentialRampToValueAtTime(f2, t + d);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + d);
    o.connect(g).connect(c.destination); o.start(t); o.stop(t + d + 0.03);
  }
  function ensureLoops() {
    const c = ac(); if (motor) return;
    motor = c.createOscillator(); motor.type = 'sawtooth'; motorGain = c.createGain(); motorGain.gain.value = 0;
    const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 700;
    motor.connect(lp).connect(motorGain).connect(c.destination); motor.start();
    // a motor also whines at a higher harmonic that rises with speed, like a real rotor
    motor2 = c.createOscillator(); motor2.type = 'sine'; const m2g = c.createGain(); m2g.gain.value = 0.35; motor2.connect(m2g).connect(lp); motor2.start(); motorLp = lp;
    const buf = c.createBuffer(1, c.sampleRate * 2, c.sampleRate), data = buf.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    const src = c.createBufferSource(); src.buffer = buf; src.loop = true;
    noiseFilter = c.createBiquadFilter(); noiseFilter.type = 'bandpass'; noiseFilter.frequency.value = 3000; noiseFilter.Q.value = 0.7;
    noiseGain = c.createGain(); noiseGain.gain.value = 0; src.connect(noiseFilter).connect(noiseGain).connect(c.destination); src.start();
  }
  let lastM = -1, lastH = -1;
  return {
    get on() { return on; }, set on(v) { on = v; if (!v) { this.motor(0); this.hiss(0); } },
    click: () => tone(1500, 0.035, 'square', 0.025),
    ok: () => { tone(660, 0.12); tone(990, 0.2, 'sine', 0.07, 0.12); },
    err: () => { tone(190, 0.22, 'sawtooth', 0.05); tone(150, 0.3, 'sawtooth', 0.05, 0.2); },
    done: () => [523, 659, 784, 1046].forEach((f, i) => tone(f, 0.2, 'triangle', 0.07, i * 0.13)),
    alarm: () => { for (let i = 0; i < 4; i++) tone(i % 2 ? 700 : 950, 0.15, 'square', 0.04, i * 0.17); },
    up: () => sweep(300, 900, 0.35), down: () => sweep(900, 300, 0.3), pop: () => sweep(900, 120, 0.12, 0.08),
    beep: (f=880) => tone(f, 0.12, 'sine', 0.06),
    motor(level) {   // continuous hum, level 0..1
      if (!armed) return; level = on ? level : 0; if (Math.abs(level - lastM) < 0.01) return; lastM = level;
      ensureLoops(); const t = ac().currentTime;
      motor.frequency.setTargetAtTime(45 + level * 300, t, 0.15); motorGain.gain.setTargetAtTime(level > 0.005 ? 0.02 + level * 0.05 : 0, t, 0.15);
      motor2.frequency.setTargetAtTime((45 + level * 300) * 6, t, 0.15); motorLp.frequency.setTargetAtTime(600 + level * 2600, t, 0.2);
    },
    hiss(level, freq=3000) {   // steam / fan / bubbling noise, level 0..1
      if (!armed) return; level = on ? level : 0; if (Math.abs(level - lastH) < 0.01) return; lastH = level;
      ensureLoops(); const t = ac().currentTime; noiseFilter.frequency.setTargetAtTime(freq, t, 0.1);
      noiseGain.gain.setTargetAtTime(level * 0.08, t, 0.15);
    },
  };
})();

// ---------- tutor: step-by-step guidance with text, voice and feedback ----------
const Tutor = (() => {
  const el = document.createElement('div'); el.id = 'tutor';
  el.innerHTML = '<div class="th"><b>🧑‍🏫 Lab tutor</b><span><button id="tvoice">🔊 Voice</button><button id="tsound">🎵 Sound</button></span></div>'
    + '<div id="tmodes"><button id="tpractice">📘 Practice</button><button id="texambtn">📝 Exam</button></div>'
    + '<div id="texam"><span id="tclock">⏱ 0:00</span><button id="tsubmit">🏁 Submit exam</button></div>'
    + '<div id="tstep"></div><div id="tfb"></div><div id="tbar"><i></i></div>'
    + '<div id="rwrap"><span id="rlabel"></span><div id="rbar"><i></i></div></div><details><summary>All steps</summary><ol id="tlist"></ol></details>';
  wrap.appendChild(el);
  setInterval(() => { if (steps.length) api.check(undefined, true); }, 600);
  let steps = [], i = 0, voice = true, idle = null, lastSaid = '', lastFb = ['', ''];
  // ---------- exam mode: ?exam=1 (or window.name for pages without an address). No hints, mistakes are recorded ----------
  const web = /^https?:/.test(location.protocol);
  const EXAM = (() => { try { return window.__ASSESSMENT === true || (web ? new URLSearchParams(location.search).get('exam') === '1' : /orn_exam/.test(window.name || '')); } catch (e) { return false; } })();
  window.__EXAMON = EXAM; window.__EXAMFINISHED = false; if (EXAM) document.body.classList.add('exam');
  const ex = {t0: 0, log: [], miss: {}, over: false};
  const secs = () => ex.t0 ? Math.round((performance.now() - ex.t0) / 1000) : 0;
  const mmss = s => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
  const kindOf = t => /protocol says/i.test(t) ? 'wrong_setting'
    : /^Not yet\. First: /.test(t) ? (/safety gear|\bPPE\b|lab coat|(?<!heat )gloves|goggles/i.test(t) ? 'safety_violation' : 'wrong_order')
    : /never|danger|unsafe|dangerous|scalding|high voltage|crash|unbalanced|imbalance|safety|lid stays locked|touch the rotor|touch(ing)? wires|stop the run before|while (it|the [\w -]+) (is )?(running|spinning|moving|on)|without (gloves|goggles|a lab coat|ppe)|hot\b/i.test(t) ? 'safety_violation'
    : /protocol says|setting|\bspeed\b|\brpm\b|wavelength|temperature|°c|\bpsi\b|volume|µl|too (long|short|high|low|fast|slow)|ran too long|\bzero\b|blank|annealing|flow rate|mobile phase/i.test(t) ? 'wrong_setting' : 'wrong_order';
  const escH = t => String(t ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
  const KIND = {safety_violation: 'Safety mistake', wrong_setting: 'Wrong setting', wrong_order: 'Wrong order'};
  function setMode(on) {
    if (on === EXAM) return;
    if (web) { const u = new URL(location.href); if (on) u.searchParams.set('exam', '1'); else u.searchParams.delete('exam'); location.replace(u.href); }
    else { window.name = on ? (window.name || '') + ' orn_exam' : (window.name || '').replace(/\s*orn_exam/g, ''); location.reload(); }
  }
  $('tpractice').onclick = () => setMode(false); $('texambtn').onclick = () => setMode(true);
  $(EXAM ? 'texambtn' : 'tpractice').classList.add('on');
  addEventListener('pointerdown', () => { if (EXAM && !ex.t0 && !ex.over) ex.t0 = performance.now(); }, {capture: true});
  if (EXAM) setInterval(() => { if (!ex.over) $('tclock').textContent = '⏱ ' + mmss(secs()); }, 500);
  function examEnd() {
    if (!EXAM || ex.over || !steps.length) return; ex.over = true; window.__EXAMFINISHED = true; clearTimeout(idle);
    const total = steps.length, missed = total - i, time = secs();
    let pts = 0; for (let k = 0; k < i; k++) if (!ex.miss[k]) pts++;
    const n = t => ex.log.filter(e => e.type === t).length, safety = n('safety_violation');
    const acc = Math.round(100 * pts / total), pass = acc >= 80 && safety === 0 && missed === 0;
    const h4 = document.querySelector('#ui h4'), name = (typeof CFG !== 'undefined' && CFG && CFG.name) || (h4 && h4.textContent.trim()) || 'Practical';
    let box = $('xexam'); if (!box) { box = document.createElement('div'); box.id = 'xexam'; wrap.appendChild(box); }
    box.innerHTML = `<h3>📝 Exam result: ${escH(name)}</h3><div class="mx"><div><b>${acc}%</b><span>Accuracy</span></div><div><b>${mmss(time)}</b><span>Total time</span></div>`
      + `<div><b>${safety}</b><span>Safety mistakes</span></div><div><b>${missed}</b><span>Missed steps</span></div></div>`
      + `<div class="u">Steps right the first time: ${pts} of ${total} · Wrong order: ${n('wrong_order')} · Wrong settings: ${n('wrong_setting')}</div>`
      + `<div class="vd ${pass ? 'good' : 'bad'}">${pass ? '✅ Passed: 80% or more, no safety mistakes and no missed steps.' : '🔁 Not passed yet. You need 80% or more, no safety mistakes and no missed steps.'}</div>`
      + (ex.log.length ? '<b>Error log</b><table><tr><th>Time</th><th>Step</th><th>Type</th><th>What happened</th></tr>'
        + ex.log.map(e => `<tr><td>${mmss(e.s)}</td><td>${e.step + 1}</td><td class="t-${e.type}">${KIND[e.type]}</td><td>${escH(e.d)}</td></tr>`).join('') + '</table>' : '<div class="u">No mistakes recorded.</div>')
      + '<b>Correct order of steps</b><ol>' + steps.map((s, k) => `<li class="${k < i ? 'ok' : 'no'}">${escH(s.text)}${k < i ? '' : ' (missed)'}</li>`).join('') + '</ol>'
      + (window.__ASSESSMENT ? `<div class="vd ${pass ? 'good' : 'bad'}">${pass ? '⬇️ Now press 📤 Submit to my college, right under this window.' : '⬆️ Press ↻ Restart assessment, above this window, and try again.'}</div>`
        : '<button id="xagain">🔁 Take the exam again</button><button id="xprac">📘 Back to practice</button>');
    box.style.display = 'block'; if ($('xagain')) { $('xagain').onclick = () => location.reload(); $('xprac').onclick = () => setMode(false); }
    $('tclock').textContent = '⏱ ' + mmss(time); Sound.done();
    const res = {orinnco: 'exam-result', machine: name, accuracy: acc, seconds: time, safety, missed, steps: total,
                 wrong_order: n('wrong_order'), wrong_setting: n('wrong_setting'), log: ex.log.map(e => ({s: e.s, step: e.step + 1, type: e.type}))};
    window.__examResult = res; try { if (window.parent !== window) window.parent.postMessage(res, '*'); } catch (e) {}
  }
  $('tsubmit').onclick = () => examEnd();
  const TR = t => window.__tr ? window.__tr(t) : t;   // the student's language (docs/lab/extra.js)
  const vbtn = $('tvoice'), sbtn = $('tsound');
  vbtn.onclick = () => { voice = !voice; vbtn.textContent = voice ? '🔊 Voice' : '🔇 Voice'; if (!voice && window.speechSynthesis) speechSynthesis.cancel(); else speak(lastSaid); };
  sbtn.onclick = () => { Sound.on = !Sound.on; sbtn.textContent = Sound.on ? '🎵 Sound' : '🔕 Sound'; };
  function speak(t, lang) {
    if (!lang) lastSaid = t; if (!voice || !window.speechSynthesis || !t) return;
    if (!lang && window.__say) { const s = window.__say(t); t = s.t; lang = s.lang; }
    try { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(t.replace(/[^\p{L}\p{M}\p{N}\s.,!?।:;%°µ()\/+-]/gu, ' '));
          u.lang = lang || 'en-IN'; u.rate = 1.0; speechSynthesis.speak(u); } catch (e) {}
  }
  function render() {
    $('tlist').innerHTML = EXAM ? '' : steps.map((s, k) => `<li class="${k < i ? 'done' : k === i ? 'cur' : ''}">${TR(s.text)}</li>`).join('');
    $('tstep').textContent = EXAM ? (i < steps.length ? `📝 Exam · step ${i + 1} of ${steps.length}` : '📝 Exam · all steps done')
      : TR(i < steps.length ? `Step ${i + 1} of ${steps.length}: ${steps[i].text}` : '🎉 All steps done! You can repeat or explore freely.');
    el.querySelector('#tbar i').style.width = (steps.length ? i / steps.length * 100 : 0) + '%';
  }
  function fb(t, kind) { const f = $('tfb'); lastFb = [t, kind]; f.textContent = TR(t); f.className = kind; if (kind === 'bad') { el.classList.remove('shake'); void el.offsetWidth; el.classList.add('shake'); } }
  function resetIdle() {
    clearTimeout(idle); if (EXAM) return;
    if (i < steps.length) idle = setTimeout(() => { const h = steps[i].hint || steps[i].text; fb('💡 Hint: ' + h, 'hint'); speak('Hint. ' + h); }, 25000);
  }
  const api = {
    // steps: [{text, hint, ok: () => bool}]
    set(list, intro) {
      steps = list; i = 0; render();
      if (EXAM) { Object.assign(ex, {t0: 0, log: [], miss: {}, over: false}); const b = $('xexam'); if (b) b.style.display = 'none';
        if (window.__ASSESSMENT) { fb('📝 Do the steps written above this window, in order. After the last one, 📤 Submit to my college appears under this window.', 'hint'); lastSaid = 'Do the steps in order.'; return; }
        fb('📝 Exam mode: no hints and no step list. Every mistake is recorded. Press 🏁 Submit exam when you finish.', 'hint'); lastSaid = 'Exam mode. No hints. Every mistake is recorded.'; return; }
      fb('👋 ' + intro, 'hint'); lastSaid = intro + ' Step 1. ' + steps[0].text; resetIdle();
    },
    // call after every action: moves forward through every step that is now complete
    check(praise, auto) {
      const start = i;
      while (i < steps.length && steps[i].ok()) i++;
      if (i === start) { if (!auto) resetIdle(); return false; }
      render(); const nxt = steps[i];
      if (EXAM) { fb(nxt ? '✅ Step done.' : '✅ All steps done. Your result is ready.', 'good'); nxt ? Sound.ok() : examEnd(); return true; }
      const t = (praise || ['Correct!', 'Well done!', 'Good job!', 'Perfect!'][start % 4]) + (nxt ? ' Next: ' + nxt.text : ' You completed every step. Excellent work!');
      fb('✅ ' + t, 'good'); speak(t); nxt ? Sound.ok() : Sound.done(); resetIdle(); return true;
    },
    wrong(t) {
      if (EXAM) { if (ex.over) return; const type = kindOf(t); ex.log.push({s: secs(), step: i, type, d: t}); ex.miss[i] = (ex.miss[i] || 0) + 1;
        const m = {safety_violation: '⚠️ Unsafe action. It is recorded as a safety mistake.', wrong_setting: '❌ A setting is not right. It is recorded.', wrong_order: '❌ Not the right step now. It is recorded.'}[type];
        fb(m, 'bad'); speak(type === 'safety_violation' ? 'Unsafe action.' : 'Mistake recorded.'); Sound.err(); return; }
      fb('❌ ' + t, 'bad'); speak(t); Sound.err(); resetIdle();
    },
    warn(t) { if (EXAM) { fb('⚠️ Not now. Wait, or check the machine.', 'warn'); Sound.beep(520); return; } fb('⚠️ ' + t, 'warn'); speak(t); Sound.beep(520); resetIdle(); },
    tip(t, quiet) { if (EXAM) return; fb('💡 ' + t, 'hint'); if (!quiet) speak(t); resetIdle(); },
    get exam() { return EXAM; },
    end() { examEnd(); },
    run(frac, label) {   // running progress bar; frac null hides it
      $('rwrap').style.display = frac == null ? 'none' : 'block';
      if (frac != null) { $('rlabel').textContent = label || ''; el.querySelector('#rbar i').style.width = clamp(frac, 0, 1) * 100 + '%'; }
    },
    get step() { return i; },
    get finished() { return steps.length > 1 && i >= steps.length; },
    say(t, lang) { speak(t, lang); },
    refresh() { render(); if (lastFb[0]) $('tfb').textContent = TR(lastFb[0]); },
  };
  return api;
})();

// ---------- extra features (docs/lab/extra.js, runs in the browser; without it the machine works as before) ----------
window.__LAB = {THREE, scene, camera, renderer, controls, wrap, Tutor, Sound, X: XT, ground: [floor, grid], ready: () => typeof Bench === 'undefined' || Bench.ready};
setTimeout(() => {
  const m = /^\/lab\/(sim\/)?([\w-]+)\.html$/.exec(location.pathname);
  if (m && m[1]) window.__LAB.sim = m[2]; else if (window.__SIM) window.__LAB.sim = window.__SIM;
  import((m ? location.origin + '/lab/' : 'https://orinnco.com/lab/') + 'extra.js?v=__XV__').then(x => x.start(window.__LAB)).catch(e => console.warn('extras not loaded', e));
}, 60);

// a small LCD screen drawn on a canvas texture
function makeScreen(w, h, color=0x4ade80) {
  const cv = document.createElement('canvas'); cv.width = 256; cv.height = 128;
  const g = cv.getContext('2d'), tex = new THREE.CanvasTexture(cv);
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({map: tex}));
  const col = '#' + color.toString(16).padStart(6, '0');
  mesh.userData.draw = (big, small='', small2='') => {
    g.fillStyle = '#04150c'; g.fillRect(0, 0, 256, 128); g.fillStyle = col;
    g.font = 'bold 40px monospace'; g.fillText(big, 12, 52); g.font = '20px monospace'; g.fillText(small, 12, 86); g.fillText(small2, 12, 114);
    tex.needsUpdate = true;
  };
  return mesh;
}

// simple rising particles (steam, bubbles)
function makeParticles(n, color, size=0.05) {
  const grp = new THREE.Group(); const m = new THREE.MeshBasicMaterial({color, transparent:true, opacity:0.6});
  for (let k = 0; k < n; k++) { const p = new THREE.Mesh(new THREE.SphereGeometry(size, 8, 6), m); p.userData.t = Math.random(); grp.add(p); }
  grp.visible = false; return grp;
}

// ---------- lab bench: choose the experiment, materials, reagents and safety gear ----------
const PPE = {
  coat: ['coat', '🥼 Lab coat', 'Protects your skin and clothes from spills.'],
  gloves: ['gloves', '🧤 Nitrile gloves', 'Protect your hands from samples and chemicals.'],
  goggles: ['goggles', '🥽 Safety goggles', 'Protect your eyes from splashes.'],
  mask: ['mask', '😷 Face mask', 'Protects you from aerosols and the sample from you.'],
  sandals: ['sandals', '🩴 Open sandals', 'Footwear.'],
};
const NO_SANDALS = 'Never wear open footwear in a lab. Spills and broken glass can hurt your feet. Wear closed shoes.';
const Bench = (() => {
  let cfg = null, exp = null, ready = false, cb = null, helpN = 0;
  const picked = new Set();
  const el = document.createElement('div'); el.id = 'bench'; wrap.appendChild(el);
  const btn = document.createElement('button'); btn.id = 'benchbtn'; btn.textContent = '🧪 Lab bench'; btn.onclick = () => { el.style.display = 'block'; render(); }; wrap.appendChild(btn);
  const all = () => cfg.cats.flatMap(c => c.items);
  const find = id => all().find(x => x[0] === id) || [id, id, ''];
  function render() {
    el.innerHTML = `<h3>🧪 Lab bench: ${cfg.title}</h3><div class="bsub">1. Choose your experiment</div><div class="bexp">`
      + cfg.exps.map(e => `<div class="card ${exp === e ? 'sel' : ''}" data-e="${e.id}"><b>${e.name}</b><span>${e.aim}</span></div>`).join('')
      + `</div><div class="bsub">2. Take everything you need from the shelves (tap again to put it back)</div>`
      + cfg.cats.map(c => `<div class="bcat"><b>${c.name}</b><div class="row">${c.items.map(([id, l]) => `<div class="chip ${picked.has(id) ? 'sel' : ''}" data-i="${id}">${l}</div>`).join('')}</div></div>`).join('')
      + `<div class="row" style="margin-top:10px"><button id="bgo">✅ Start experiment</button><button id="bhelp">💡 What do I still need?</button>${ready ? '<button id="bclose">Close</button>' : ''}</div>`;
    el.querySelectorAll('[data-e]').forEach(c => c.onclick = () => {
      exp = cfg.exps.find(e => e.id === c.dataset.e); helpN = 0; Sound.click(); render();
      Tutor.tip(`${exp.name}. ${exp.aim} Now pick the materials for it.`);
    });
    el.querySelectorAll('[data-i]').forEach(c => c.onclick = () => {
      const id = c.dataset.i; Sound.click();
      if (picked.has(id)) picked.delete(id); else { picked.add(id); Tutor.tip(`${find(id)[1]}: ${find(id)[2]}`, true); }
      c.classList.toggle('sel', picked.has(id));
    });
    $('bgo').onclick = start; $('bhelp').onclick = help;
    if (ready) $('bclose').onclick = () => { el.style.display = 'none'; };
  }
  function check() {
    if (!exp) return {msg: 'First choose an experiment at the top.'};
    const need = new Set(exp.need), ok = new Set(exp.ok || []);
    const extra = [...picked].filter(x => !need.has(x) && !ok.has(x));
    if (extra.length) { const x = extra[0]; return {msg: `Put back ${find(x)[1]}. ${(cfg.no || {})[x] || 'It is not used in this experiment.'}`}; }
    const missing = [...need].filter(x => !picked.has(x));
    if (missing.length) return {msg: `Not ready yet: ${missing.length} needed item${missing.length > 1 ? 's are' : ' is'} missing. ` + (missing.length <= 2 ? 'You still need ' + missing.map(m => find(m)[1]).join(' and ') + '.' : 'Tap "What do I still need?" for a hint.'), missing};
    return null;
  }
  function help() {
    if (!exp) return Tutor.tip('First choose an experiment at the top.');
    const r = check();
    if (!r) return Tutor.tip('You have everything. Press Start experiment!');
    if (!r.missing) return Tutor.warn(r.msg);
    const m = find(r.missing[helpN++ % r.missing.length]); Tutor.tip(`You need ${m[1]}. ${m[2]}`);
  }
  function start() {
    const r = check(); if (r) return Tutor.wrong(r.msg);
    ready = true; el.style.display = 'none'; Sound.done(); cb(exp);
  }
  return {
    setup(c, onReady) {
      cfg = c; cb = onReady; render();
      Tutor.set([{text: 'Prepare your lab bench: choose the experiment, then take the right specimen, instruments, reagents and safety gear.', hint: 'Use "What do I still need?" if you are stuck.', ok: () => ready}],
        `Welcome to the virtual ${c.title} lab! First, set up your bench.`);
    },
    get ready() { return ready; }, get exp() { return exp; },
  };
})();
"""

# ---------------------------------------------------------------------------
MICROSCOPE = r"""
<div id="wrap"><div id="ui"><h4>🔬 3D Microscope</h4>
 Objective lens:<div class="row">
 <button data-o="4">4x</button><button data-o="10">10x</button><button data-o="40">40x</button><button data-o="100">100x</button></div>
 <label><input type="checkbox" id="oil"> Immersion oil on slide</label>
 <label>Light <input type="range" id="light" min="0" max="100" value="0"></label>
 <label>Coarse focus <input type="range" id="coarse" min="0" max="100" value="15"></label>
 <label>Fine focus <input type="range" id="fine" min="-10" max="10" value="0"></label>
 <div id="msg"></div></div>
 <canvas id="view" width="150" height="150"></canvas>
 <div id="hint">Drag to rotate · Scroll to zoom</div><div id="err"></div></div>
<script type="module">
__COMMON__
camera.position.set(3.4, 3.0, 4.4); controls.target.set(0, 1.4, 0);
const body = new THREE.Group(); scene.add(body);
const metal = mat(0xe5e7eb, 0.6, 0.35), dark = mat(0x1f2937, 0.4, 0.6);
const base = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.25, 2.0), metal); base.position.y = 0.125; body.add(base);
const lamp = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.06, 32), new THREE.MeshStandardMaterial({color:0xfff7cc, emissive:0xfff2a8, emissiveIntensity:0}));
lamp.position.set(0, 0.28, 0.25); body.add(lamp);
const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.12, 0.7, 16, 1, true), new THREE.MeshBasicMaterial({color:0xfff7cc, transparent:true, opacity:0}));
beam.position.set(0, 0.65, 0.25); body.add(beam);
const arm = new THREE.Mesh(new THREE.BoxGeometry(0.35, 2.3, 0.35), metal); arm.position.set(0, 1.35, -0.75); body.add(arm);
const armTop = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.35, 1.1), metal); armTop.position.set(0, 2.45, -0.3); body.add(armTop);
const stage = new THREE.Group(); body.add(stage);
stage.add(new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.08, 1.1), dark));
const slide = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.02, 0.3), glassMat(0xbae6fd, 0.7)); slide.position.y = 0.05; stage.add(slide);
const drop = new THREE.Mesh(new THREE.SphereGeometry(0.06, 16, 8, 0, Math.PI*2, 0, Math.PI/2), glassMat(0xfde68a, 0.85));
drop.position.y = 0.06; drop.visible = false; stage.add(drop);
stage.position.set(0, 1.0, 0.25);
const turret = new THREE.Group(); turret.position.set(0, 2.15, 0.25); body.add(turret);
turret.add(new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.38, 0.15, 32), metal));
const OBJ = [4, 10, 40, 100], COL = [0xef4444, 0xfacc15, 0x3b82f6, 0xf8fafc];
OBJ.forEach((o, k) => {
  const len = 0.25 + k * 0.07, a = k * Math.PI / 2;
  const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.09, len, 20), metal);
  const ring = new THREE.Mesh(new THREE.CylinderGeometry(0.095, 0.095, 0.03, 20), mat(COL[k], 0.2, 0.4));
  lens.position.set(Math.sin(a) * 0.22, -len/2 - 0.05, Math.cos(a) * 0.22); ring.position.set(lens.position.x, -0.12, lens.position.z);
  turret.add(lens, ring);
});
const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.9, 24), metal); tube.position.set(0, 2.75, -0.05); tube.rotation.x = -0.5; body.add(tube);
const eye = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.25, 24), dark); eye.position.set(0, 3.2, -0.3); eye.rotation.x = -0.5; body.add(eye);
const knobC = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.1, 24), dark); knobC.rotation.z = Math.PI/2; knobC.position.set(0.25, 1.0, -0.75); body.add(knobC);
const knobF = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.08, 24), mat(0x64748b)); knobF.rotation.z = Math.PI/2; knobF.position.set(0.34, 1.0, -0.75); body.add(knobF);

let objective = 40, turretTarget = -2 * Math.PI / 2, inFocus = false, blur = 12;
const S = id => $(id);
const btns = [...document.querySelectorAll('[data-o]')];
btns.forEach(b => b.onclick = () => {
  const o = +b.dataset.o, before = objective; objective = o; turretTarget = -OBJ.indexOf(o) * Math.PI/2; Sound.click(); setTimeout(Sound.click, 120);
  update();
  if (o === 100 && !S('oil').checked) Tutor.wrong('100x needs immersion oil. Without oil the image stays blurry. Tick "Immersion oil" first.');
  else if (Tutor.step < 2 && o > 4) Tutor.warn('Always start with the lowest power, 4x. It is the easiest to focus.');
  else if (o > before && Tutor.step >= 2 && !inFocusAt(before)) Tutor.warn('Focus at the lower power first, then switch up.');
  else Tutor.check();
});
const focusOf = () => +S('coarse').value + +S('fine').value * 0.5;
const targetOf = o => 55 + {4: 0, 10: 1, 40: 2, 100: 3}[o];
const inFocusAt = o => Math.abs(focusOf() - targetOf(o)) < (o >= 40 ? 1.2 : 2.5);
S('coarse').addEventListener('change', () => {
  if (objective >= 40) Tutor.wrong('Never use the COARSE knob at 40x or 100x. The lens can crash into the slide. Use the FINE knob.');
  else Tutor.check();
});
S('coarse').addEventListener('input', () => { update(); Sound.click(); });
S('fine').addEventListener('input', () => { update(); Sound.click(); });
S('fine').addEventListener('change', () => Tutor.check());
S('light').addEventListener('input', update);
S('light').addEventListener('change', () => Tutor.check());
S('oil').addEventListener('change', () => {
  update(); Sound.pop();
  if (S('oil').checked && objective < 40) Tutor.tip('Oil is only needed for the 100x lens. It is fine to add it now, before turning to 100x.');
  else Tutor.check();
});
function update() {
  btns.forEach(b => b.classList.toggle('on', +b.dataset.o === objective));
  const oil = S('oil').checked, light = +S('light').value;
  drop.visible = oil;
  stage.position.y = 0.7 + +S('coarse').value / 100 * 0.9 + +S('fine').value * 0.004;
  knobC.rotation.x = +S('coarse').value / 10; knobF.rotation.x = +S('fine').value / 3;
  lamp.material.emissiveIntensity = light / 50; beam.material.opacity = light / 400;
  blur = Math.min(Math.abs(focusOf() - targetOf(objective)) * (objective >= 40 ? 2.2 : 1.1), 12);
  if (objective === 100 && !oil) blur = Math.max(blur, 6);
  inFocus = blur < 2.7 && light > 10;
  msg(light < 10 ? 'It is dark. Switch on the light.' : `Total magnification: <b>${objective * 10}x</b> (eyepiece 10x × objective ${objective}x). ${inFocus ? '✅ Sharp! ' + (EXP && objective >= 10 ? EXP.see : '') : 'Not sharp yet.'}`);
}
const view = S('view').getContext('2d');
const cells = Array.from({length: 40}, () => [Math.random() * 150, Math.random() * 150, Math.random() * 6.28]);
function drawView(t) {
  const light = +S('light').value, zoom = {4: 0.45, 10: 0.85, 40: 1.5, 100: 2.4}[objective];
  view.filter = `blur(${blur.toFixed(1)}px) brightness(${(0.05 + light / 100 * 1.1).toFixed(2)})`;
  view.fillStyle = '#fff'; view.fillRect(0, 0, 150, 150);
  const kind = EXP ? EXP.id : 'none', z = zoom / 1.2;
  const P = (x, y, ph) => [75 + (x - 75 + Math.sin(t / 900 + ph) * 2) * z, 75 + (y - 75 + Math.cos(t / 1100 + ph) * 2) * z];
  const dot = (x, y, r, c, a=0.8) => { view.globalAlpha = a; view.fillStyle = c; view.beginPath(); view.arc(x, y, r, 0, 6.28); view.fill(); };
  if (kind === 'blood') cells.forEach(([x, y, ph], k) => { const [cx, cy] = P(x, y, ph);
    if (k % 13 === 0) { dot(cx, cy, 9 * zoom, '#e9d5ff'); [[-3, -2], [3, -1], [0, 3]].forEach(([dx, dy]) => dot(cx + dx * zoom, cy + dy * zoom, 3.4 * zoom, '#6b21a8', 0.95)); }
    else { dot(cx, cy, 6 * zoom, '#e11d48', 0.7); dot(cx, cy, 2.4 * zoom, '#fecdd3', 0.9); } });
  else if (kind === 'onion') { view.globalAlpha = 1; view.fillStyle = '#fef3c7'; view.fillRect(0, 0, 150, 150); view.strokeStyle = '#92400e'; view.lineWidth = Math.max(1, 1.6 * zoom);
    const w = 46 * z, h = 18 * z;
    for (let r = -6; r < 12; r++) for (let c = -4; c < 8; c++) { const x = 75 + (c * 46 + (r % 2) * 23 - 75) * z, y = 75 + (r * 18 - 60) * z;
      if (x > 160 || y > 160 || x + w < -10 || y + h < -10) continue; view.strokeRect(x, y, w, h); dot(x + w * 0.6, y + h / 2, 2.6 * zoom, '#78350f', 0.9); } }
  else if (kind === 'cheek') cells.slice(0, 12).forEach(([x, y, ph]) => { const [cx, cy] = P(x, y, ph);
    view.globalAlpha = 0.45; view.fillStyle = '#bfdbfe'; view.beginPath();
    for (let a = 0; a < 6.28; a += 0.9) { const rr = (13 + Math.sin(a * 3 + ph) * 4) * zoom; view.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr); }
    view.closePath(); view.fill(); dot(cx, cy, 3.2 * zoom, '#1d4ed8', 0.9); });
  else if (kind === 'gram') cells.forEach(([x, y, ph], k) => { const [cx, cy] = P(x, y, ph);
    if (k % 2) [[0, 0], [2.2, 0.5], [1, 2], [-1.2, 1.6], [2.8, 2.4]].forEach(([dx, dy]) => dot(cx + dx * 1.7 * zoom, cy + dy * 1.7 * zoom, 1.5 * zoom, '#6d28d9', 0.95));
    else { view.globalAlpha = 0.9; view.fillStyle = '#ec4899'; view.save(); view.translate(cx, cy); view.rotate(ph); view.fillRect(-4 * zoom, -1.2 * zoom, 8 * zoom, 2.4 * zoom); view.restore(); } });
  view.globalAlpha = 1;
}
const BENCH = {title: 'microscope',
 no: {sandals: NO_SANDALS, etbr: 'Ethidium bromide is a DNA gel stain, and it is toxic. It is not used on slides.',
      tissue: 'Paper tissue scratches lenses. Use lens paper.', bunsen: 'No flame is needed: the smear is already fixed on the slide.'},
 exps: [
  {id: 'blood', name: '🩸 Blood smear', aim: 'See red and white blood cells.', oil: true, need: ['s_blood', 'leishman', 'oil', 'lenspaper', 'coat', 'gloves', 'p_two', 'p_low'], ok: ['goggles', 'mask', 'coverslip'],
   see: 'Pink discs with pale centres are red blood cells. Larger cells with purple, lobed nuclei are white blood cells.'},
  {id: 'onion', name: '🧅 Onion peel cells', aim: 'See plant cells and their cell walls.', oil: false, need: ['s_onion', 'iodine', 'coverslip', 'lenspaper', 'coat', 'p_two', 'p_low'], ok: ['gloves', 'goggles'],
   see: 'Brick-shaped cells with thick cell walls, each with a dark nucleus stained by iodine.'},
  {id: 'cheek', name: '👄 Cheek cells', aim: 'See human epithelial cells.', oil: false, need: ['s_cheek', 'mblue', 'coverslip', 'lenspaper', 'coat', 'gloves', 'p_two', 'p_low'], ok: ['goggles', 'mask'],
   see: 'Flat, irregular cells with a blue nucleus and no cell wall: animal cells.'},
  {id: 'gram', name: '🦠 Gram stain bacteria', aim: 'Tell Gram-positive from Gram-negative bacteria.', oil: true,
   need: ['s_gram', 'cviolet', 'giodine', 'alcohol', 'safranin', 'oil', 'lenspaper', 'coat', 'gloves', 'goggles', 'p_two', 'p_low'], ok: ['mask'],
   see: 'Purple round cocci in clusters are Gram-positive. Pink rods are Gram-negative.'},
 ],
 cats: [
  {name: '🧫 Specimen slides', items: [['s_blood', '🩸 Blood smear slide', 'A thin film of blood spread on a slide.'], ['s_onion', '🧅 Onion peel slide', 'One thin layer of onion skin cells.'],
    ['s_cheek', '👄 Cheek cell slide', 'Cells gently scraped from inside the cheek.'], ['s_gram', '🦠 Bacterial smear slide', 'Bacteria from a culture, heat-fixed on a slide.']]},
  {name: '🧪 Stains and reagents', items: [['leishman', 'Leishman stain', 'Stains blood: red cells pink, white cell nuclei purple.'], ['iodine', 'Iodine solution', 'Stains plant cell nuclei and starch.'],
    ['mblue', 'Methylene blue', 'A blue stain for animal cell nuclei.'], ['cviolet', 'Crystal violet', 'Gram stain step 1: the purple primary stain.'],
    ['giodine', "Gram's iodine", 'Gram stain step 2: the mordant that locks crystal violet in.'], ['alcohol', 'Alcohol decolorizer', 'Gram stain step 3: washes purple out of Gram-negative cells.'],
    ['safranin', 'Safranin', 'Gram stain step 4: the pink counterstain.'], ['etbr', 'Ethidium bromide', 'A DNA stain for gels.']]},
  {name: '🔧 Instruments', items: [['coverslip', 'Coverslip', 'Thin glass square placed over a wet mount.'], ['oil', 'Immersion oil', 'Needed for the 100x oil-immersion lens.'],
    ['lenspaper', 'Lens paper', 'Cleans lenses without scratching them.'], ['tissue', 'Paper tissue', 'Ordinary tissue.'], ['bunsen', 'Bunsen burner', 'A gas flame.']]},
  {name: '🛡️ Safety gear', items: [PPE.coat, PPE.gloves, PPE.goggles, PPE.mask, PPE.sandals]},
  {name: '⚠️ Precautions', items: [['p_two', 'Carry the microscope with two hands', 'One hand on the arm, one under the base.'], ['p_low', 'Start with the lowest power lens', '4x is easiest to focus and safest for the slide.']]},
 ]};
let EXP = null;
Bench.setup(BENCH, exp => {
  EXP = exp;
  const steps = [
  {text: 'Switch on the light: move the Light slider above 30.', hint: 'The Light slider is in the left panel.', ok: () => +S('light').value > 30},
  {text: 'Start with the lowest power: click 4x.', hint: 'The 4x lens has the red ring.', ok: () => objective === 4},
  {text: 'Focus with the COARSE knob until the cells look sharp.', hint: 'Watch the round eyepiece view while you move Coarse focus. Sharp is around the middle.', ok: () => objective === 4 && inFocus},
  {text: 'Click 10x, then sharpen with the FINE knob.', hint: 'Microscopes are parfocal: after switching, only a small fine adjustment is needed.', ok: () => objective === 10 && inFocus},
  {text: 'Click 40x and sharpen with the FINE knob only.', hint: 'Move Fine focus a little to the right.', ok: () => objective === 40 && inFocus},
  {text: 'Tick Immersion oil, click 100x, and fine-focus.', hint: 'Oil bends light less than air, so 100x needs it.', ok: () => objective === 100 && S('oil').checked && inFocus},
  ];
  Tutor.set(exp.oil ? steps : steps.slice(0, 5), 'Bench ready: ' + exp.name + '. Now use the machine.');
});
update();
renderer.setAnimationLoop(t => {
  turret.rotation.y += (turretTarget - turret.rotation.y) * 0.12;
  drawView(t); controls.update(); renderer.render(scene, camera);
});
</script>
"""

# ---------------------------------------------------------------------------
CENTRIFUGE = r"""
<div id="wrap"><div id="ui"><h4>🌀 3D Centrifuge</h4>
 Click the holes in the rotor to load or remove sample tubes.
 <label>Speed: <b id="rpmv">1000</b> RPM <input type="range" id="rpm" min="500" max="6000" step="100" value="1000"></label>
 <div class="row"><button id="lid">Close lid</button><button id="start">▶ Start</button><button id="stop">■ Stop</button></div>
 <div id="msg"></div></div>
 <div id="hint">Drag to rotate · Scroll to zoom · Click holes to load tubes</div><div id="err"></div></div>
<script type="module">
__COMMON__
camera.position.set(0, 4.4, 4.4); controls.target.set(0, 0.7, 0);
const shell = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 1.7, 1.1, 48, 1, true), mat(0xe2e8f0, 0.2, 0.4));
shell.material.side = THREE.DoubleSide; shell.position.y = 0.55; scene.add(shell);
scene.add(at(new THREE.Mesh(new THREE.CylinderGeometry(1.7, 1.7, 0.08, 48), mat(0x94a3b8)), 0, 0.04, 0));
const panel = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.6, 0.3), mat(0x1e293b)); panel.position.set(0, 0.45, 1.78); scene.add(panel);
const screen = makeScreen(1.1, 0.42); screen.position.set(0, 0.48, 1.94); scene.add(screen);
const ledG = new THREE.MeshBasicMaterial({color:0x334155});
const led = new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 8), ledG); led.position.set(0.6, 0.65, 1.94); scene.add(led);
const rotor = new THREE.Group(); rotor.position.y = 0.95; scene.add(rotor);
rotor.add(new THREE.Mesh(new THREE.CylinderGeometry(1.1, 0.8, 0.35, 40), mat(0x9ca3af, 0.8, 0.25)));
const stripe = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.36, 0.08), mat(0xf59e0b)); stripe.position.x = 0.45; rotor.add(stripe);
const holes = [], tubes = [];
for (let k = 0; k < 8; k++) {
  const a = k / 8 * Math.PI * 2;
  const h = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.37, 20), mat(0x111827, 0.2, 0.8));
  h.position.set(Math.cos(a) * 0.8, 0.01, Math.sin(a) * 0.8); h.userData.i = k; rotor.add(h); holes.push(h);
  const t = new THREE.Group();
  const glass = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.7, 16), glassMat(0xe0f2fe, 0.5));
  const blood = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.42, 16), mat(0x991b1b, 0, 0.3)); blood.position.y = -0.1;
  const plasma = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.22, 16), mat(0xfacc15, 0, 0.3)); plasma.userData.hi = true; plasma.position.y = 0.0; plasma.visible = false;
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.08, 16), mat(0x7c3aed)); cap.position.y = 0.38;
  t.add(glass, blood, plasma, cap); t.position.set(h.position.x, 0.25, h.position.z); t.visible = false; t.userData = {i: k, blood, plasma};
  rotor.add(t); tubes.push(t);
}
const lid = new THREE.Group(); lid.position.set(0, 1.12, -1.6); scene.add(lid);
const lidMesh = new THREE.Mesh(new THREE.CylinderGeometry(1.65, 1.65, 0.1, 48), glassMat(0x60a5fa, 0.4)); lidMesh.position.z = 1.6; lid.add(lidMesh);
window.__lab3d = {camera, holes};
let lidClosed = false, speed = 0, target = 0, unbalancedRun = false, rpmTouched = false, running = false, runT = 0, runDone = false, separated = false;
const RUN_SECONDS = 12;   // a 5-minute spin shown in 12 seconds
lid.rotation.x = -1.9;
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
renderer.domElement.addEventListener('click', e => { if (XT.busy) return;
  const r = renderer.domElement.getBoundingClientRect();
  mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(mouse, camera);
  const hit = ray.intersectObjects([...holes, ...tubes.flatMap(t => t.children)])[0];
  if (!hit) return;
  if (speed > 0.01) return Tutor.wrong('Never touch the rotor while it is moving!');
  if (lidClosed) return Tutor.tip('Open the lid first to load or remove tubes.');
  const k = hit.object.userData.i ?? hit.object.parent.userData.i;
  tubes[k].visible = !tubes[k].visible; Sound.click();
  if (!tubes[k].visible && separated) { tubes[k].userData.plasma.visible = false; tubes[k].userData.blood.scale.y = 1; }
  status();
  if (loaded().length && !balanced()) Tutor.tip(`${loaded().length} tube(s) loaded but NOT balanced yet. Each tube needs a partner exactly opposite.`, loaded().length > 1);
  else Tutor.check(loaded().length ? 'Balanced! Opposite tubes cancel each other out.' : undefined);
});
const loaded = () => tubes.filter(t => t.visible).map(t => t.userData.i);
function balanced() {
  const s = loaded(); if (!s.length) return false;
  let x = 0, z = 0; s.forEach(k => { x += Math.cos(k / 8 * Math.PI * 2); z += Math.sin(k / 8 * Math.PI * 2); });
  return Math.abs(x) < 1e-6 && Math.abs(z) < 1e-6;
}
function status() {
  const s = loaded();
  msg(!s.length ? 'Rotor empty.' : balanced() ? `✅ ${s.length} tubes, balanced.` : `⚠️ ${s.length} tubes, NOT balanced.`);
}
const rpm = $('rpm');
rpm.oninput = () => { $('rpmv').textContent = rpm.value; if (running) target = +rpm.value; Sound.click(); };
rpm.onchange = () => { rpmTouched = true; if (Math.abs(+rpm.value - TARGET) > 500) Tutor.tip(`For this experiment about ${TARGET} RPM is typical.`); else Tutor.check(); };
$('lid').onclick = () => {
  if (speed > 0.01) return Tutor.wrong('The lid stays locked while the rotor spins. Never open a running centrifuge!');
  lidClosed = !lidClosed; $('lid').textContent = lidClosed ? 'Open lid' : 'Close lid'; Sound.pop();
  if (lidClosed && !balanced()) Tutor.warn('You closed the lid, but the tubes are not balanced yet. Open it and balance them first.');
  else Tutor.check();
};
$('start').onclick = () => {
  if (!lidClosed) return Tutor.wrong('Close the lid before starting. An open centrifuge is dangerous.');
  if (!loaded().length) return Tutor.wrong('The rotor is empty. Load your tubes first.');
  if (running) return;
  unbalancedRun = !balanced(); target = +rpm.value; running = true; runT = 0; runDone = false; ledG.color.set(0x22c55e);
  if (unbalancedRun) { Tutor.wrong('UNBALANCED! Hear that noise? The machine is shaking. It will stop itself. Rebalance the tubes.'); Sound.alarm(); }
  else Tutor.check('The motor is speeding up.');
};
$('stop').onclick = () => {
  if (!running) return;
  stopRun(); if (!runDone) Tutor.warn('You stopped early, so the blood may not be fully separated.');
};
function stopRun() { target = 0; running = false; ledG.color.set(0xf59e0b); }
const BENCH = {title: 'centrifuge',
 no: {sandals: NO_SANDALS},
 exps: [
  {id: 'plasma', name: '🩸 Separate plasma from blood', aim: 'Spin blood so cells sink and plasma rises.', rpm: 3000, mix: 0x991b1b, lo: 0x991b1b, hi: 0xfacc15,
   need: ['blood', 'rack', 'coat', 'gloves', 'p_cap', 'p_rotor'], ok: ['goggles', 'mask', 'balance'], result: 'Red cells went to the bottom and yellow plasma is on top.'},
  {id: 'urine', name: '🧪 Urine sediment test', aim: 'Collect crystals, cells and casts from urine for microscopy.', rpm: 1500, mix: 0xfacc15, lo: 0xb45309, hi: 0xfde047,
   need: ['urine', 'conical', 'rack', 'coat', 'gloves', 'p_cap', 'p_rotor'], ok: ['goggles', 'balance', 'dropper'], result: 'A small sediment collected at the bottom. Pour off the top and look at the sediment under a microscope.'},
  {id: 'pellet', name: '🦠 Pellet bacteria', aim: 'Collect bacterial cells from a liquid culture.', rpm: 5000, mix: 0xe7e5e4, lo: 0xd6d3d1, hi: 0xf1f5f9,
   need: ['culture', 'microtube', 'dropper', 'rack', 'coat', 'gloves', 'p_cap', 'p_rotor'], ok: ['goggles', 'balance', 'mask'], result: 'The bacteria formed a pale pellet at the bottom, with clear medium on top.'},
 ],
 cats: [
  {name: '🧫 Samples', items: [['blood', '🩸 EDTA blood tubes', 'Blood with EDTA so it does not clot.'], ['urine', '🧪 Urine sample', 'Fresh midstream urine.'], ['culture', '🦠 Bacterial culture', 'Bacteria grown in liquid broth.']]},
  {name: '🔧 Tubes and instruments', items: [['conical', 'Conical tubes (15 mL)', 'Pointed bottom collects sediment.'], ['microtube', 'Microcentrifuge tubes (1.5 mL)', 'Small tubes for small volumes.'],
    ['rack', 'Tube rack', 'Keeps tubes upright.'], ['dropper', 'Pipette / dropper', 'Transfers liquid into tubes.'], ['balance', 'Balance tube with water', 'A tube of water to pair with an odd tube.']]},
  {name: '🛡️ Safety gear', items: [PPE.coat, PPE.gloves, PPE.goggles, PPE.mask, PPE.sandals]},
  {name: '⚠️ Precautions', items: [['p_cap', 'Cap every tube', 'Open tubes spray aerosols that can carry infection.'], ['p_rotor', 'Check the rotor for cracks', 'A cracked rotor can break apart at high speed.']]},
 ]};
let EXP = null, TARGET = 3000;
Bench.setup(BENCH, exp => {
  EXP = exp; TARGET = exp.rpm; tubes.forEach(tb => tb.userData.blood.material.color.set(exp.mix));
  const steps = [
  {text: 'Load two sample tubes in OPPOSITE holes (click the holes).', hint: 'Count 4 holes around from your first tube, so the second sits directly across.', ok: () => loaded().length >= 2 && balanced()},
  {text: 'Close the lid.', ok: () => lidClosed},
  {text: `Set the speed to about ${exp.rpm} RPM with the slider.`, hint: 'Drag the Speed slider in the left panel.', ok: () => rpmTouched && Math.abs(+rpm.value - TARGET) <= 500},
  {text: 'Press Start.', ok: () => running && !unbalancedRun},
  {text: 'Wait while it spins. Watch the timer on the screen.', ok: () => runDone},
  {text: 'Wait for the rotor to stop completely, then open the lid.', hint: 'The green light turns off when the rotor has stopped.', ok: () => runDone && !lidClosed},
  ];
  Tutor.set(steps, 'Bench ready: ' + exp.name + '. Now use the machine.');
});
status(); screen.userData.draw('0 RPM', 'READY');
let lastDraw = 0;
renderer.setAnimationLoop(t => {
  const dt = frameDt(t);
  lid.rotation.x += ((lidClosed ? 0 : -1.9) - lid.rotation.x) * 0.1;
  speed += ((target / 6000) - speed) * 0.012;
  if (speed < 0.002 && target === 0) { if (speed > 0) { speed = 0; ledG.color.set(0x334155); Sound.beep(); if (runDone) Tutor.tip('Rotor stopped. Now you can open the lid.', true); } }
  rotor.rotation.y += speed * 0.9;
  Sound.motor(speed);
  const shake = unbalancedRun && speed > 0.02 ? speed * 0.12 : 0;
  rotor.position.x = (Math.random() - 0.5) * shake; shell.position.x = rotor.position.x * 0.6; panel.position.z = 1.78 + (Math.random() - 0.5) * shake;
  if (running) {
    if (unbalancedRun && speed > 0.15) { stopRun(); Sound.alarm(); screen.userData.draw('ERROR', 'IMBALANCE'); Tutor.wrong('The machine stopped itself: imbalance detected. Open the lid when it stops, and place tubes opposite each other.'); }
    else if (!unbalancedRun) {
      runT += dt;
      const left = Math.max(0, RUN_SECONDS - runT), mm = Math.floor(left / RUN_SECONDS * 5), ss = Math.floor((left / RUN_SECONDS * 300) % 60);
      Tutor.run(runT / RUN_SECONDS, `Spinning… ${Math.round(speed * 6000)} RPM, ${mm}:${String(ss).padStart(2, '0')} left`);
      const sep = clamp(runT / RUN_SECONDS, 0, 1);
      tubes.forEach(tb => { if (tb.visible) { tb.userData.plasma.visible = sep > 0.05; tb.userData.plasma.scale.y = sep; tb.userData.plasma.position.y = 0.11 - 0.11 * (1 - sep) + 0.0;
        tb.userData.blood.scale.y = 1 - 0.5 * sep; if (EXP) { tb.userData.blood.material.color.set(sep > 0.3 ? EXP.lo : EXP.mix); tb.userData.plasma.material.color.set(EXP.hi); } tb.userData.blood.position.y = -0.31 + 0.21 * (1 - 0.5 * sep); } });
      if (runT >= RUN_SECONDS) { runDone = true; separated = true; stopRun(); Sound.done(); Tutor.run(1, 'Run complete'); Tutor.check('Run complete! ' + (EXP ? EXP.result : '')); }
    }
  } else if (speed === 0) Tutor.run(null);
  if (t - lastDraw > 150) { lastDraw = t;
    if (!(running === false && unbalancedRun && speed > 0)) screen.userData.draw(`${Math.round(speed * 6000)} RPM`, running ? 'RUNNING' : speed > 0 ? 'SLOWING' : runDone ? 'DONE' : 'READY',
      'RCF ' + Math.round(1.118e-5 * 10 * (speed * 6000) ** 2) + ' x g'); }
  controls.update(); renderer.render(scene, camera);
});
</script>
"""

# ---------------------------------------------------------------------------
SPECTRO = r"""
<div id="wrap"><div id="ui"><h4>🌈 3D Spectrophotometer</h4>
 <div class="row"><button id="power">⏻ Power</button></div>
 <label>Wavelength: <b id="wlv">400</b> nm <input type="range" id="wl" min="340" max="700" value="400"></label>
 <div class="row"><button id="blank">Insert BLANK</button><button id="sample">Insert SAMPLE</button></div>
 <label>Sample concentration: <b id="cv">40</b> µmol/L <input type="range" id="c" min="0" max="200" value="40"></label>
 <div class="row"><button id="zero">Set zero</button><button id="read">Read</button></div>
 <div id="msg"></div></div>
 <div id="hint">Drag to rotate · Scroll to zoom</div><div id="err"></div></div>
<script type="module">
__COMMON__
camera.position.set(3.4, 3.0, 4.2); controls.target.set(0, 0.7, 0);
scene.add(at(new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.1, 1.8), mat(0xf1f5f9, 0.1, 0.5)), 0, 0.55, 0));
const lidm = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.08, 0.7), mat(0x334155)); lidm.position.set(0.6, 1.15, 0); scene.add(lidm);
const screen = makeScreen(1.1, 0.5); screen.position.set(-0.6, 0.72, 0.905); scene.add(screen);
const pled = new THREE.MeshBasicMaterial({color:0x334155});
scene.add(at(new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 8), pled), 0.9, 0.4, 0.91));
const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 2.4, 8), new THREE.MeshBasicMaterial({color:0x22c55e, transparent:true, opacity:0}));
beam.rotation.z = Math.PI / 2; beam.position.set(0, 1.25, 0); scene.add(beam);
const cuv = new THREE.Group(); scene.add(cuv);
const liq = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.4, 0.18), new THREE.MeshStandardMaterial({color:0xffffff, transparent:true, opacity:0.85}));
liq.position.y = -0.08; cuv.add(new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.6, 0.2), glassMat()), liq); cuv.position.set(0.6, 2.4, 0); cuv.visible = false;
let power = false, warm = 0, inserted = null, zeroed = false, reads = 0, cuvTarget = 2.4, beamT = 0;
const WARM_SECONDS = 5;
const wl = $('wl'), c = $('c');
function wlColor(w) { const col = new THREE.Color(); col.setHSL(clamp((700 - w) / 360 * 0.8, 0, 0.8), 1, 0.5); return col; }
const ready = () => power && warm >= WARM_SECONDS;
function needReady() {
  if (!power) { Tutor.wrong('Switch on the Power first.'); return false; }
  if (warm < WARM_SECONDS) { Tutor.warn('Wait. The lamp is still warming up. Readings now would drift.'); return false; }
  return true;
}
$('power').onclick = () => {
  power = !power; $('power').classList.toggle('on', power); pled.color.set(power ? 0x22c55e : 0x334155); Sound.beep(power ? 900 : 400);
  if (power) { warm = 0; screen.userData.draw('WARM UP', 'lamp heating'); Tutor.tip('Lamp warming up. A stable lamp gives stable readings.'); }
  else { screen.userData.draw('', ''); Sound.hiss(0); Tutor.run(null); }
};
wl.oninput = () => { $('wlv').textContent = wl.value; beam.material.color = wlColor(+wl.value); Sound.click(); };
wl.onchange = () => {
  if (zeroed) { zeroed = false; Tutor.warn('You changed the wavelength, so the zero is lost. Insert the blank and Set zero again.'); }
  else if (Math.abs(+wl.value - LAMBDA) > 10 && Tutor.step === 1) Tutor.tip(`Not quite. This sample absorbs most near ${LAMBDA} nm. Try within 10 nm of it.`);
  else Tutor.check(`Good choice. ${LAMBDA} nm is where this sample absorbs most, called lambda max.`);
  if (ready()) screen.userData.draw('A ---', wl.value + ' nm');
};
c.oninput = () => { $('cv').textContent = c.value; if (inserted === 'sample') tint(); };
function tint() { const k = clamp(+c.value / 120, 0, 1), col = EXP ? EXP.col : [1, 0.3, 0.6]; liq.material.color.setRGB(1 - (1 - col[0]) * k, 1 - (1 - col[1]) * k, 1 - (1 - col[2]) * k); }
function insert(kind) {
  if (!needReady()) return;
  inserted = kind; cuv.visible = true; cuv.position.y = 2.4; cuvTarget = 1.25; Sound.down();
  if (kind === 'blank') liq.material.color.set(0xffffff); else tint();
  if (kind === 'sample' && !zeroed) Tutor.warn('Wait! You have not set zero with the blank yet. Insert the BLANK first.');
  else Tutor.check(kind === 'blank' ? 'Blank inserted. It has everything except the coloured substance.' : 'Sample inserted.');
}
$('blank').onclick = () => insert('blank');
$('sample').onclick = () => insert('sample');
$('zero').onclick = () => {
  if (!needReady()) return;
  if (inserted !== 'blank') return Tutor.wrong('Set zero only with the BLANK inside. Zeroing on the sample would make its absorbance zero.');
  zeroed = true; Sound.beep(); screen.userData.draw('A 0.000', wl.value + ' nm', 'T 100.0%'); Tutor.check('Zero set. Now the machine ignores the cuvette and solvent.');
};
$('read').onclick = () => {
  if (!needReady()) return;
  if (!inserted) return Tutor.wrong('Insert a cuvette first.');
  beamT = 1; Sound.up();
  if (inserted === 'blank') { screen.userData.draw(zeroed ? 'A 0.000' : 'A 0.120', wl.value + ' nm'); return Tutor.tip('That is the blank. Insert the sample to measure it.'); }
  const peak = Math.exp(-((((+wl.value) - LAMBDA) / 60) ** 2));
  const A = 15000 * (+c.value) / 1e6 * peak + (zeroed ? 0 : 0.12);
  screen.userData.draw('A ' + A.toFixed(3), wl.value + ' nm', 'T ' + (Math.pow(10, -A) * 100).toFixed(1) + '%');
  msg(`Beer-Lambert law: A = ε × l × c. Absorbance <b>${A.toFixed(3)}</b>.`);
  if (!zeroed) return Tutor.wrong('Your reading includes a +0.120 error because you did not zero with a blank.');
  reads++;
  if (A > 2) Tutor.warn('Absorbance above 2 is not reliable. Dilute the sample and read again.');
  else if (!Tutor.check(`Reading done: absorbance ${A.toFixed(2)}. Try a higher concentration and read again; absorbance rises in proportion.`))
    Tutor.tip(`Absorbance ${A.toFixed(2)}. Double the concentration and the absorbance doubles.`, true);
};
const BENCH = {title: 'spectrophotometer',
 no: {sandals: NO_SANDALS, tissue: 'Paper tissue scratches cuvettes. Use lint-free wipes.'},
 exps: [
  {id: 'glucose', name: '🍬 Blood glucose (GOD-POD)', aim: 'The enzyme reagent turns pink in proportion to glucose.', lambda: 505, col: [1, 0.55, 0.7],
   need: ['serum', 'godpod', 'dwater', 'cuvette', 'pipette', 'coat', 'gloves', 'p_frost'], ok: ['goggles', 'wipe', 'standard', 'tubes']},
  {id: 'protein', name: '🥚 Total protein (Biuret)', aim: 'Biuret reagent turns violet with protein.', lambda: 540, col: [0.7, 0.5, 1],
   need: ['serum', 'biuret', 'dwater', 'cuvette', 'pipette', 'coat', 'gloves', 'goggles', 'p_frost'], ok: ['wipe', 'standard', 'tubes']},
  {id: 'od600', name: '🦠 Bacterial growth (OD600)', aim: 'Cloudiness at 600 nm shows how many bacteria have grown.', lambda: 600, col: [0.92, 0.88, 0.72],
   need: ['culture', 'lb', 'cuvette', 'pipette', 'coat', 'gloves', 'p_frost'], ok: ['goggles', 'wipe', 'tubes']},
 ],
 cats: [
  {name: '🧫 Samples', items: [['serum', '🩸 Serum sample', 'The clear liquid part of clotted blood.'], ['culture', '🦠 Bacterial culture', 'Bacteria growing in broth.']]},
  {name: '🧪 Reagents and blanks', items: [['godpod', 'GOD-POD glucose reagent', 'Enzymes that make a pink colour with glucose.'], ['biuret', 'Biuret reagent', 'Copper in alkali: violet with protein. Corrosive.'],
    ['dwater', 'Distilled water', 'Used to make the reagent blank.'], ['lb', 'Sterile LB broth', 'The blank for OD600: the same broth without bacteria.'], ['standard', 'Standard solution', 'A known concentration to compare with.']]},
  {name: '🔧 Instruments', items: [['cuvette', 'Cuvettes', 'Clear cells that hold the liquid in the light beam.'], ['pipette', 'Micropipette and tips', 'Measures exact volumes.'],
    ['tubes', 'Test tubes', 'For mixing sample and reagent.'], ['wipe', 'Lint-free wipes', 'Clean the cuvette without scratching.'], ['tissue', 'Paper tissue', 'Ordinary tissue.']]},
  {name: '🛡️ Safety gear', items: [PPE.coat, PPE.gloves, PPE.goggles, PPE.sandals]},
  {name: '⚠️ Precautions', items: [['p_frost', 'Hold cuvettes by the frosted sides', 'Fingerprints on the clear sides block light and change the reading.']]},
 ]};
let EXP = null, LAMBDA = 540;
Bench.setup(BENCH, exp => {
  EXP = exp; LAMBDA = exp.lambda;
  const steps = [
  {text: 'Press Power and wait for the lamp to warm up.', hint: 'The Power button is at the top of the left panel.', ok: ready},
  {text: `Set the wavelength to about ${exp.lambda} nm.`, hint: `${exp.aim} Its absorbance peak is near ${exp.lambda} nm.`, ok: () => ready() && Math.abs(+wl.value - LAMBDA) <= 10},
  {text: 'Insert the BLANK cuvette.', ok: () => inserted === 'blank'},
  {text: 'Press Set zero.', ok: () => zeroed},
  {text: 'Insert the SAMPLE cuvette.', ok: () => zeroed && inserted === 'sample'},
  {text: 'Press Read.', ok: () => reads > 0},
  ];
  Tutor.set(steps, 'Bench ready: ' + exp.name + '. Now use the machine.');
});
screen.userData.draw('', ''); beam.material.color = wlColor(400);
renderer.setAnimationLoop(t => {
  const dt = frameDt(t);
  if (power && warm < WARM_SECONDS) {
    warm += dt; Sound.hiss(0.25, 1200); Tutor.run(warm / WARM_SECONDS, 'Lamp warming up…');
    if (warm >= WARM_SECONDS) { Sound.hiss(0.08, 1200); Tutor.run(null); screen.userData.draw('READY', wl.value + ' nm'); Tutor.check('The lamp is stable now.'); }
  }
  if (beamT > 0) { beamT -= 1 / 50; beam.material.opacity = 0.8 * Math.max(beamT, 0); }
  cuv.position.y += (cuvTarget - cuv.position.y) * 0.08;
  controls.update(); renderer.render(scene, camera);
});
</script>
"""

# ---------------------------------------------------------------------------
PIPETTE = r"""
<div id="wrap"><div id="ui"><h4>💧 3D Micropipette (20–200 µL)</h4>
 <label>Volume: <b id="volv">20</b> µL <input type="range" id="vol" min="20" max="200" step="5" value="20"></label>
 Move pipette to:<div class="row"><button data-p="tips">Tip box</button><button data-p="sample">Sample tube</button>
 <button data-p="dest">Empty tube</button><button data-p="waste">Waste bin</button></div>
 Plunger:<div class="row"><button id="s1">Press to 1st stop</button><button id="s2">Press to 2nd stop</button><button id="rel">Release slowly</button></div>
 <div class="row"><button id="tipon">Attach tip</button><button id="eject">Eject tip</button></div>
 <div id="msg"></div></div>
 <div id="hint">Drag to rotate · Scroll to zoom</div><div id="err"></div></div>
<script type="module">
__COMMON__
camera.position.set(0.5, 3.2, 5.2); controls.target.set(0, 0.9, 0);
const POS = {home: [0, 2.6, 0], tips: [-1.8, 1.65, 0], sample: [-0.6, 1.35, 0], dest: [0.6, 1.35, 0], waste: [1.8, 1.55, 0]};
const above = p => [p[0], p[1] + 0.7, p[2]];
// bench items
const box = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.5, 0.7), mat(0x1d4ed8)); box.position.set(-1.8, 0.25, 0); scene.add(box);
for (let x = 0; x < 4; x++) for (let z = 0; z < 3; z++) {
  const tp = new THREE.Mesh(new THREE.ConeGeometry(0.05, 0.3, 12), glassMat(0xfde047, 0.8)); tp.rotation.x = Math.PI; tp.position.set(-2.07 + x * 0.18, 0.62, -0.2 + z * 0.2); scene.add(tp);
}
function tubeAt(x, color, level) {
  const g = new THREE.Group(); g.position.set(x, 0, 0); scene.add(g);
  g.add(at(new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.12, 1.0, 24, 1, true), glassMat(0xe0f2fe, 0.35)), 0, 0.5, 0));
  const l = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.12, 1, 24), glassMat(color, 0.85)); l.userData.base = 0.02; g.add(l);
  g.userData.set = v => { l.scale.y = Math.max(v, 0.001); l.position.y = 0.02 + v / 2; l.visible = v > 0.005; };
  g.userData.set(level); return g;
}
const rack = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.12, 0.6), mat(0xe5e7eb)); rack.position.set(0, 0.06, 0); scene.add(rack);
const src = tubeAt(-0.6, 0x2563eb, 0.6), dst = tubeAt(0.6, 0x2563eb, 0);
const bin = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.32, 0.8, 24, 1, true), mat(0xdc2626, 0.1, 0.6)); bin.material.side = THREE.DoubleSide; bin.position.set(1.8, 0.4, 0); scene.add(bin);
// pipette
const pip = new THREE.Group(); scene.add(pip);
const bodyM = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.1, 1.5, 24), mat(0xf8fafc, 0.2, 0.4)); bodyM.position.y = 1.1; pip.add(bodyM);
const grip = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.35, 0.18), mat(0x94a3b8)); grip.position.set(0, 1.55, -0.2); pip.add(grip);
const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.03, 0.4, 16), mat(0xe2e8f0)); shaft.position.y = 0.2 + 0.0; pip.add(shaft); shaft.position.y = 0.17;
const plunger = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.25, 16), mat(0x2563eb)); pip.add(plunger);
const disp = makeScreen(0.26, 0.13); disp.position.set(0, 1.3, 0.17); pip.add(disp);
const tip = new THREE.Group(); tip.visible = false; pip.add(tip);
tip.add(at(new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.5, 16, 1, true), glassMat(0xfde047, 0.55)), 0, -0.2, 0, Math.PI));
const tipLiq = new THREE.Mesh(new THREE.ConeGeometry(0.045, 0.4, 16), glassMat(0x2563eb, 0.9)); tipLiq.rotation.x = Math.PI; tipLiq.position.y = -0.25; tip.add(tipLiq);
const flyTip = tip.clone(); flyTip.visible = false; scene.add(flyTip);
let pos = 'home', goal = above(POS.home), plungerState = 0, liquid = 0, vol = 20, volTouched = false, armed = false, dispensed = 0,
    stage1 = false, blown = false, ejected = false, flyV = 0;
pip.position.set(...goal);
function setPlunger(s) { plungerState = s; }
function refresh() {
  disp.userData.draw(String(vol).padStart(3, '0'), 'µL');
  tipLiq.visible = liquid > 0; tipLiq.scale.setScalar(clamp(0.35 + liquid / 200 * 0.65, 0.35, 1.1));
  msg(`Pipette at: <b>${({home:'start',tips:'tip box',sample:'sample tube',dest:'empty tube',waste:'waste bin'})[pos]}</b> · Tip: ${tip.visible ? 'yes' : 'no'} · In tip: ${liquid.toFixed(0)} µL · Delivered: ${dispensed.toFixed(0)} µL`);
}
$('vol').oninput = () => { if (liquid > 0) { $('vol').value = vol; return Tutor.wrong('Never change the volume while there is liquid in the tip.'); } vol = +$('vol').value; $('volv').textContent = vol; Sound.click(); refresh(); };
$('vol').onchange = () => { volTouched = true; if (vol !== TARGET && Tutor.step === 0) Tutor.tip(`For this exercise, set ${TARGET} µL.`); else Tutor.check('Volume set. Always set volume before taking liquid.'); };
document.querySelectorAll('[data-p]').forEach(b => b.onclick = () => {
  const p = b.dataset.p; pos = p; goal = [...POS[p]]; Sound.click();
  if ((p === 'sample' || p === 'dest') && !tip.visible) { goal = above(POS[p]); pos = 'home'; return Tutor.wrong('Attach a clean tip first. The pipette itself must never touch liquid.'); }
  if (p === 'sample' && tip.visible && plungerState === 0 && liquid === 0 && !armed) Tutor.warn('Careful: press the plunger to the 1st stop BEFORE dipping into the liquid. Move back out and press first.');
  if (p === 'sample' && plungerState > 0) { /* entering with plunger pressed: correct technique */ }
  refresh(); Tutor.check();
});
$('tipon').onclick = () => {
  if (pos !== 'tips') return Tutor.wrong('Move the pipette to the Tip box first.');
  if (tip.visible) return Tutor.tip('A tip is already attached.');
  tip.visible = true; Sound.pop(); refresh(); Tutor.check('Tip attached firmly.');
};
$('s1').onclick = () => {
  if (!tip.visible) return Tutor.wrong('Attach a tip first.');
  Sound.click();
  if (pos === 'sample' && plungerState === 0) { setPlunger(1); return Tutor.wrong('You pressed inside the liquid. That blows air bubbles into the sample! Press BEFORE dipping in.'); }
  if (pos === 'dest' && liquid > 0) { setPlunger(1); dispensed += liquid * 0.95; liquid *= 0.05; stage1 = true; Sound.down(); refresh(); return Tutor.check('Most of the liquid went out. A small drop is still in the tip.'); }
  setPlunger(1); if (pos !== 'sample' && liquid === 0) armed = true; refresh(); Tutor.check('Plunger at the 1st stop. This stop measures your set volume.');
};
$('s2').onclick = () => {
  if (!tip.visible) return Tutor.wrong('Attach a tip first.');
  Sound.click();
  if (pos === 'dest' && (liquid > 0 || stage1)) {
    if (!stage1) { dispensed += liquid; liquid = 0; setPlunger(2); refresh(); return Tutor.warn('Better: press to the 1st stop first to dispense, THEN the 2nd stop to blow out the last drop.'); }
    dispensed += liquid; liquid = 0; blown = true; setPlunger(2); Sound.pop(); refresh(); return Tutor.check('Blow-out done. The last drop is delivered.');
  }
  if (pos !== 'sample' && liquid === 0) { setPlunger(2); armed = 'over'; refresh(); return Tutor.warn('The 2nd stop is only for blowing out. If you take liquid from here you will take too much. Release and press to the 1st stop.'); }
  setPlunger(2); refresh();
};
$('rel').onclick = () => {
  Sound.click();
  if (pos === 'sample' && tip.visible && plungerState > 0 && liquid === 0) {
    liquid = armed === 'over' ? vol * 1.12 : vol; setPlunger(0); Sound.up(); refresh();
    if (armed === 'over') return Tutor.wrong(`You aspirated from the 2nd stop, so you took about ${liquid.toFixed(0)} µL instead of ${vol}. Empty it back and repeat from the 1st stop.`);
    armed = false; return Tutor.check(`Liquid drawn up: ${vol} µL. Releasing slowly avoids bubbles.`);
  }
  if (pos === 'dest' && plungerState > 0) { setPlunger(0); refresh(); return Tutor.tip('Tip: take the tip out of the liquid BEFORE releasing, or it sucks liquid back up.', true); }
  if (plungerState > 0 && armed === 'over') armed = false;
  setPlunger(0); refresh(); Tutor.check();
};
$('eject').onclick = () => {
  if (!tip.visible) return Tutor.tip('There is no tip to eject.');
  if (pos !== 'waste') return Tutor.wrong('Eject used tips only into the waste bin.');
  tip.visible = false; flyTip.visible = true; flyTip.position.copy(pip.position); flyV = 0; ejected = true; Sound.pop(); refresh(); Tutor.check('Tip discarded safely. Use a new tip for every sample.');
};
const BENCH = {title: 'micropipette',
 no: {sandals: NO_SANDALS, p20: 'The P20 holds at most 20 µL. Use the P200 for this volume.', p1000: 'The P1000 is not accurate at this volume. Use the P200.',
      btips: 'Blue tips fit the P1000, not the P200.', wtips: 'White tips are for the P20.'},
 exps: [
  {id: 'v100', name: '💧 Transfer 100 µL', aim: 'Move exactly 100 µL of protein standard to a new tube.', vol: 100, need: ['p200', 'ytips', 'bsa', 'empty', 'waste', 'coat', 'gloves', 'pr_side', 'pr_range'], ok: ['goggles']},
  {id: 'v50', name: '💧 Transfer 50 µL', aim: 'Move exactly 50 µL of protein standard.', vol: 50, need: ['p200', 'ytips', 'bsa', 'empty', 'waste', 'coat', 'gloves', 'pr_side', 'pr_range'], ok: ['goggles']},
  {id: 'v150', name: '💧 Transfer 150 µL', aim: 'Move exactly 150 µL of protein standard.', vol: 150, need: ['p200', 'ytips', 'bsa', 'empty', 'waste', 'coat', 'gloves', 'pr_side', 'pr_range'], ok: ['goggles']},
 ],
 cats: [
  {name: '🔧 Pipettes', items: [['p20', 'P20 (2–20 µL)', 'For tiny volumes.'], ['p200', 'P200 (20–200 µL)', 'For 20 to 200 µL.'], ['p1000', 'P1000 (100–1000 µL)', 'For large volumes.']]},
  {name: '🔺 Tips', items: [['wtips', 'White tips', 'Fit the P20.'], ['ytips', 'Yellow tips', 'Fit the P200.'], ['btips', 'Blue tips', 'Fit the P1000.']]},
  {name: '🧫 Tubes', items: [['bsa', 'BSA standard tube', 'Protein solution to transfer.'], ['empty', 'Empty microtube', 'Where the liquid goes.'], ['waste', 'Tip waste bin', 'For used tips.']]},
  {name: '🛡️ Safety gear', items: [PPE.coat, PPE.gloves, PPE.goggles, PPE.sandals]},
  {name: '⚠️ Precautions', items: [['pr_side', 'Never lay a pipette down with liquid in the tip', 'Liquid runs into the pipette and damages it.'],
    ['pr_range', 'Never turn the dial beyond its range', 'Turning past the limit breaks the mechanism.']]},
 ]};
let TARGET = 100;
Bench.setup(BENCH, exp => {
  TARGET = exp.vol;
  const steps = [
  {text: `Set the volume to ${exp.vol} µL with the slider.`, hint: 'The Volume slider is at the top of the left panel.', ok: () => volTouched && vol === TARGET},
  {text: 'Move to the Tip box and Attach a tip.', ok: () => tip.visible},
  {text: 'Press the plunger to the 1st stop, outside the liquid.', hint: 'Press first, THEN dip in. Pressing inside the liquid makes bubbles.', ok: () => armed === true || liquid > 0},
  {text: 'Move into the Sample tube and Release slowly.', ok: () => liquid > 0 && liquid <= vol + 0.1},
  {text: 'Move to the Empty tube and press to the 1st stop.', ok: () => stage1},
  {text: 'Press to the 2nd stop to blow out the last drop.', ok: () => blown},
  {text: 'Move to the Waste bin and Eject the tip.', ok: () => ejected},
  ];
  Tutor.set(steps, 'Bench ready: ' + exp.name + '. Now use the machine.');
});
refresh();
renderer.setAnimationLoop(() => {
  const dip = (pos === 'sample' || pos === 'dest' || pos === 'tips') ? 0 : 0;
  pip.position.x += (goal[0] - pip.position.x) * 0.1; pip.position.y += (goal[1] + dip - pip.position.y) * 0.1; pip.position.z += (goal[2] - pip.position.z) * 0.1;
  plunger.position.y += ((1.95 - plungerState * 0.12) - plunger.position.y) * 0.25;
  src.userData.set(0.6 - (dispensed + liquid) / 1000);
  dst.userData.set(dispensed / 500);
  if (flyTip.visible) { flyV += 0.004; flyTip.position.y -= flyV; if (flyTip.position.y < 0.3) flyTip.visible = false; }
  controls.update(); renderer.render(scene, camera);
});
</script>
"""

# ---------------------------------------------------------------------------
AUTOCLAVE = r"""
<div id="wrap"><div id="ui"><h4>♨️ 3D Autoclave</h4>
 <div class="row"><button id="water">Add water</button><button id="load">Load items</button></div>
 <div class="row"><button id="lock">Close &amp; lock lid</button><button id="heat">🔥 Heater ON</button></div>
 <div class="row"><button id="valve">Steam valve: OPEN</button></div>
 <div id="msg"></div></div>
 <div id="hint">Drag to rotate · Scroll to zoom</div><div id="err"></div></div>
<script type="module">
__COMMON__
camera.position.set(3.2, 3.4, 4.4); controls.target.set(0, 1.1, 0);
const vessel = new THREE.Mesh(new THREE.CylinderGeometry(1.0, 1.0, 1.8, 40, 1, true), mat(0xcbd5e1, 0.8, 0.25)); vessel.material.side = THREE.DoubleSide; vessel.position.y = 0.9; scene.add(vessel);
scene.add(at(new THREE.Mesh(new THREE.CylinderGeometry(1.0, 1.0, 0.05, 40), mat(0x64748b, 0.6, 0.4)), 0, 0.03, 0));
const water = new THREE.Mesh(new THREE.CylinderGeometry(0.96, 0.96, 0.3, 40), glassMat(0x38bdf8, 0.6)); water.position.y = 0.2; water.visible = false; scene.add(water);
const basket = new THREE.Group(); basket.position.y = 3.2; basket.visible = false; scene.add(basket);
basket.add(new THREE.Mesh(new THREE.CylinderGeometry(0.8, 0.8, 0.7, 24, 1, true), new THREE.MeshStandardMaterial({color:0x94a3b8, wireframe:true})));
[[0.3, 0x22c55e], [-0.3, 0xf59e0b], [0, 0xe0f2fe]].forEach(([x, col], k) => {
  const f = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.2, 0.5, 16), glassMat(col, 0.7)); f.position.set(x, 0, k === 2 ? 0.35 : -0.1); basket.add(f);
});
const lidG = new THREE.Group(); lidG.position.set(0, 1.82, -1.0); scene.add(lidG);
const lidM = new THREE.Mesh(new THREE.CylinderGeometry(1.08, 1.08, 0.18, 40), mat(0x94a3b8, 0.8, 0.3)); lidM.position.z = 1.0; lidG.add(lidM);
const gauge = new THREE.Group(); gauge.position.set(-0.4, 0.35, 1.0); lidG.add(gauge);
gauge.add(at(new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 0.08, 32), mat(0xf8fafc)), 0, 0, 0, Math.PI / 2.6));
const needle = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.22, 0.02), mat(0xdc2626)); const nPivot = new THREE.Group(); nPivot.rotation.x = Math.PI / 2.6 - Math.PI / 2; nPivot.position.set(0, 0.03, 0.02); gauge.add(nPivot);
const nHold = new THREE.Group(); nPivot.add(nHold); needle.position.y = 0.1; nHold.add(needle); nHold.rotation.z = 2.2;
const valveM = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.3, 16), mat(0xfbbf24, 0.6)); valveM.position.set(0.45, 0.22, 1.0); lidG.add(valveM);
const steam = makeParticles(30, 0xffffff, 0.07); scene.add(steam);
const panel = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.7, 0.2), mat(0x1e293b)); panel.position.set(0, 0.7, 1.1); scene.add(panel);
const screen = makeScreen(1.0, 0.5, 0xfbbf24); screen.position.set(0, 0.72, 1.21); scene.add(screen);
const glow = new THREE.Mesh(new THREE.RingGeometry(0.4, 0.9, 32), new THREE.MeshBasicMaterial({color:0xf97316, transparent:true, opacity:0, side:THREE.DoubleSide}));
glow.rotation.x = -Math.PI / 2; glow.position.y = 0.06; scene.add(glow);
let airWarned = false, hasWater = false, loaded = false, locked = false, heating = false, ventOpen = true, temp = 25, psi = 0, purged = 0, hold = 0, holdDone = false, opened = false;
const HOLD_SECONDS = 15; // 15 minutes shown in 15 seconds
function btns() {
  $('lock').textContent = locked ? 'Unlock & open lid' : 'Close & lock lid';
  $('heat').textContent = heating ? '🔥 Heater OFF' : '🔥 Heater ON'; $('heat').classList.toggle('on', heating);
  $('valve').textContent = 'Steam valve: ' + (ventOpen ? 'OPEN' : 'CLOSED'); $('valve').classList.toggle('on', !ventOpen);
}
$('water').onclick = () => {
  if (locked) return Tutor.wrong('Open the lid to add water.');
  hasWater = true; water.visible = true; Sound.down(); Tutor.check('Water added. It becomes the steam that sterilizes.');
};
$('load').onclick = () => {
  if (locked) return Tutor.wrong('Open the lid to load items.');
  if (!hasWater) Tutor.warn('Add water before loading, otherwise you will have to unload again.');
  loaded = true; basket.visible = true; Sound.click(); Tutor.check('Items loaded loosely so steam can reach every surface.');
};
$('lock').onclick = () => {
  if (locked) {
    if (psi > 0.3) return Tutor.wrong(`DANGER! Pressure is ${psi.toFixed(1)} psi. Opening now would release scalding steam. Wait for 0 psi.`);
    if (temp > 80 && holdDone) Tutor.tip('Open slowly and let it cool a bit before touching items.');
    locked = false; opened = holdDone; Sound.pop(); btns(); return Tutor.check(holdDone ? 'Lid opened safely.' : undefined);
  }
  locked = true; Sound.click(); setTimeout(Sound.click, 150); btns(); Tutor.check('Lid locked tight. Now it can hold pressure.');
};
$('heat').onclick = () => {
  if (!heating) {
    if (!hasWater) return Tutor.wrong('No water! Heating an empty autoclave damages it. Add water first.');
    if (!locked) return Tutor.wrong('Close and lock the lid before heating.');
    heating = true; btns(); Sound.beep(); Tutor.check(ventOpen ? 'Heating. Keep the valve open so air can escape.' : undefined);
    if (!ventOpen) Tutor.warn('The valve is closed. Air will be trapped, and air-steam mix is cooler than pure steam. Open the valve until steam flows.');
  } else { heating = false; btns(); Sound.beep(400); if (!holdDone) Tutor.warn('You switched off before the 15-minute hold finished. Items are not sterile yet.'); else Tutor.check('Heater off. Now wait for the pressure to fall to 0.'); }
};
$('valve').onclick = () => {
  ventOpen = !ventOpen; btns(); Sound.click();
  if (!ventOpen && temp < 99) Tutor.warn('You closed the valve too early. Air is still inside, so it will not reach 121 °C properly. Open it until steam comes out steadily.');
  else if (!ventOpen && purged < 3) Tutor.warn('Let the steam flow a few seconds more to push all the air out.');
  else if (ventOpen && psi > 2) Tutor.wrong('Opening the valve under pressure releases dangerous steam and drops the temperature.');
  else Tutor.check(!ventOpen ? 'Valve closed. Now pressure and temperature will rise.' : undefined);
};
const BENCH = {title: 'autoclave',
 no: {sandals: NO_SANDALS, tight: 'Tightly closed containers can burst under pressure. Loosen the caps.', nitrile: 'Thin nitrile gloves do not protect from heat. Use heat-resistant gloves.'},
 exps: [
  {id: 'media', name: '🧫 Sterilize culture media', aim: 'Make agar media sterile before pouring plates.', need: ['media', 'dwater', 'tape', 'plugs', 'heat', 'coat', 'p_loosen', 'p_fill'], ok: ['goggles']},
  {id: 'glass', name: '🧪 Sterilize glassware', aim: 'Sterilize flasks and pipettes for clean work.', need: ['glass', 'dwater', 'tape', 'plugs', 'heat', 'coat', 'p_loosen'], ok: ['goggles', 'p_fill']},
  {id: 'waste', name: '☣️ Decontaminate used cultures', aim: 'Kill microbes on used plates before disposal.', need: ['plates', 'dwater', 'tape', 'biobag', 'heat', 'coat', 'p_loosen'], ok: ['goggles', 'p_fill']},
 ],
 cats: [
  {name: '📦 Load', items: [['media', 'Flasks of agar media', 'Nutrient agar, not yet sterile.'], ['glass', 'Empty glassware', 'Flasks, beakers and glass pipettes.'], ['plates', 'Used culture plates', 'Plates with grown microbes.']]},
  {name: '🧪 Supplies', items: [['dwater', 'Distilled water', 'Makes the steam. Tap water leaves scale.'], ['tape', 'Autoclave indicator tape', 'Stripes turn dark when 121 °C was reached.'],
    ['plugs', 'Cotton plugs / foil', 'Cover openings but let steam in.'], ['biobag', 'Autoclavable biohazard bag', 'Holds infectious waste during sterilization.'], ['tight', 'Tight screw caps', 'Caps closed fully.']]},
  {name: '🛡️ Safety gear', items: [['heat', '🧤 Heat-resistant gloves', 'Protect hands from hot glass and steam.'], ['nitrile', '🧤 Thin nitrile gloves', 'Disposable gloves.'], PPE.coat, PPE.goggles, PPE.sandals]},
  {name: '⚠️ Precautions', items: [['p_loosen', 'Loosen caps so steam can enter', 'Steam must touch every surface to sterilize it.'], ['p_fill', 'Fill containers only 2/3 full', 'Liquids boil up and can overflow.']]},
 ]};
Bench.setup(BENCH, exp => {
  
  const steps = [
  {text: 'Add water to the bottom of the autoclave.', ok: () => hasWater},
  {text: 'Load the items (flasks, media) into the basket.', ok: () => loaded},
  {text: 'Close and lock the lid.', ok: () => locked},
  {text: 'Switch the heater ON with the steam valve OPEN.', ok: () => heating && ventOpen},
  {text: 'Wait until steam flows out steadily (100 °C), then CLOSE the valve.', hint: 'Watch the white steam. Let it flow 3 to 4 seconds, then close.', ok: () => !ventOpen && purged >= 3},
  {text: 'Wait at 121 °C and 15 psi for the 15-minute hold.', ok: () => holdDone},
  {text: 'Switch the heater OFF and wait until pressure is 0.', hint: 'The needle on the gauge must go back to zero.', ok: () => holdDone && !heating && psi <= 0.3},
  {text: 'Unlock and open the lid. Your items are sterile!', ok: () => opened},
  ];
  Tutor.set(steps, 'Bench ready: ' + exp.name + '. Now use the machine.');
});
btns(); msg('Sterilization needs moist heat: 121 °C at 15 psi for 15 minutes.');
let lastDraw = 0;
renderer.setAnimationLoop(t => {
  const dt = frameDt(t);
  basket.position.y += ((loaded ? 0.75 : 3.2) - basket.position.y) * 0.08;
  lidG.rotation.x += ((locked ? 0 : -1.7) - lidG.rotation.x) * 0.1;
  // physics (simplified)
  const airLeft = clamp(1 - purged / 3, 0, 1);
  if (heating && hasWater) {
    if (temp < 100) temp += 9 * dt;
    else if (ventOpen) { temp = 100; purged += dt; psi = Math.max(0, psi - 2 * dt); }
    else { psi = Math.min(psi + 2.2 * dt, 15.2); }
  } else { psi = Math.max(0, psi - 1.6 * dt); if (psi <= 0) temp = Math.max(25, temp - 4 * dt); }
  if (psi > 0) temp = 100 + psi * 1.4 - airLeft * psi * 0.6;
  if (!heating && psi <= 0 && temp > 99) temp -= 4 * dt;
  if (heating && psi >= 15 && !holdDone) {
    if (temp < 120.5 && hold === 0 && !airWarned) { airWarned = true; Tutor.wrong(`Only ${temp.toFixed(0)} °C at 15 psi because air is trapped. Sterilization may fail. Next time, vent longer.`); }
    hold += dt; Tutor.run(hold / HOLD_SECONDS, `Holding at ${temp.toFixed(0)} °C… ${Math.ceil((1 - hold / HOLD_SECONDS) * 15)} min left`);
    if (hold >= HOLD_SECONDS) { holdDone = true; Sound.done(); Tutor.run(1, 'Sterilization time complete'); Tutor.check('15 minutes at 121 °C done. All microbes and spores are killed.'); }
  } else if (!heating && psi <= 0) Tutor.run(null);
  nHold.rotation.z = 2.2 - psi / 30 * 4.4;
  glow.material.opacity = heating ? 0.35 + Math.sin(t / 200) * 0.1 : 0;
  const venting = locked && ventOpen && (temp >= 99.5 || psi > 0.5);
  steam.visible = venting;
  if (venting) steam.children.forEach(p => { p.userData.t = (p.userData.t + dt * 0.9) % 1; const s = p.userData.t;
    p.position.set(0.45 + Math.sin(s * 9 + p.id) * 0.1 * s, 2.15 + s * 1.4, Math.cos(s * 7 + p.id) * 0.1 * s); p.scale.setScalar(0.5 + s * 1.8); });
  Sound.hiss(venting ? 0.6 : psi > 10 ? 0.1 : 0, 2500); Sound.motor(heating ? 0.08 : 0);
  if (t - lastDraw > 200) { lastDraw = t; screen.userData.draw(`${temp.toFixed(0)}°C`, `${psi.toFixed(1)} psi`, holdDone ? 'CYCLE DONE' : heating ? (psi >= 15 ? 'STERILIZING' : 'HEATING') : 'STANDBY'); }
  controls.update(); renderer.render(scene, camera);
});
</script>
"""

# ---------------------------------------------------------------------------
GEL = r"""
<div id="wrap"><div id="ui"><h4>🧬 3D Gel Electrophoresis</h4>
 <div class="row"><button id="buffer">Pour buffer</button><button id="lid">Close lid</button></div>
 Click the wells (front of the gel) to load: well 1 = ladder, others = samples.
 <div class="row"><button id="swap">Swap wires</button><button id="connect">Connect wires</button></div>
 <label>Voltage: <b id="vv">60</b> V <input type="range" id="volt" min="50" max="150" step="5" value="60"></label>
 <div class="row"><button id="start">▶ Run</button><button id="stop">■ Stop</button><button id="uv">💡 UV view</button></div>
 <div id="msg"></div></div>
 <div id="hint">Drag to rotate · Scroll to zoom · Click wells to load</div><div id="err"></div></div>
<script type="module">
__COMMON__
camera.position.set(-0.2, 4.8, 4.6); controls.target.set(-0.8, 0.2, 0.4);
const L = 3.0, W = 1.6; // gel length (along x) and width
const tank = new THREE.Mesh(new THREE.BoxGeometry(L + 1.2, 0.7, W + 0.5), glassMat(0xe0f2fe, 0.25)); tank.position.y = 0.35; scene.add(tank);
const buffer = new THREE.Mesh(new THREE.BoxGeometry(L + 1.1, 0.5, W + 0.4), glassMat(0x7dd3fc, 0.35)); buffer.position.y = 0.0; buffer.scale.y = 0.01; scene.add(buffer);
const gel = new THREE.Mesh(new THREE.BoxGeometry(L, 0.15, W), new THREE.MeshStandardMaterial({color:0xf1f5f9, transparent:true, opacity:0.8, roughness:0.2})); gel.position.y = 0.2; scene.add(gel);
const X0 = -L / 2 + 0.25;  // well position
const NW = 6, wells = [];
for (let k = 0; k < NW; k++) {
  const w = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.1, 0.18), mat(0x334155)); w.position.set(X0, 0.24, -W / 2 + 0.2 + k * (W - 0.4) / (NW - 1)); w.userData.k = k; scene.add(w); wells.push(w);
}
const elBlack = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, W + 0.3, 8), mat(0x111827)); elBlack.rotation.x = Math.PI / 2; elBlack.position.set(-L / 2 - 0.4, 0.15, 0); scene.add(elBlack);
const elRed = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, W + 0.3, 8), mat(0xdc2626)); elRed.rotation.x = Math.PI / 2; elRed.position.set(L / 2 + 0.4, 0.15, 0); scene.add(elRed);
const lid = new THREE.Mesh(new THREE.BoxGeometry(L + 1.25, 0.06, W + 0.55), glassMat(0x93c5fd, 0.3)); lid.position.y = 2.2; lid.visible = false; scene.add(lid);
const psu = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.8, 0.9), mat(0x1e293b)); psu.position.set(0, 0.4, -2.0); scene.add(psu);
const screen = makeScreen(1.0, 0.45, 0x60a5fa); screen.position.set(0, 0.5, -1.54); scene.add(screen);
const wireMat = [mat(0x111827), mat(0xdc2626)];
const wires = [0, 1].map(k => { const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([new THREE.Vector3(k ? 0.3 : -0.3, 0.6, -1.6), new THREE.Vector3(0, 1.6, -1.5), new THREE.Vector3(1, 0.5, 0)]), 20, 0.025, 6), wireMat[k]); m.visible = false; scene.add(m); return m; });
function wireTo(m, x0, x1) { m.geometry.dispose(); m.geometry = new THREE.TubeGeometry(new THREE.CatmullRomCurve3([new THREE.Vector3(x0, 0.6, -1.6), new THREE.Vector3((x0 + x1) / 2, 1.5, -1.3), new THREE.Vector3(x1, 0.4, -W / 2 - 0.25)]), 24, 0.025, 6); }
const bubblesA = makeParticles(14, 0xffffff, 0.025), bubblesB = makeParticles(24, 0xffffff, 0.025); scene.add(bubblesA, bubblesB);
// DNA bands
const LADDER = [3000, 1500, 1000, 700, 500, 300, 100];
const SAMPLES = [[1200, 400], [800], [1500, 600, 250], [500, 300], [1000]];
const mob = s => (Math.log10(4000) - Math.log10(s)) / (Math.log10(4000) - Math.log10(60));
const bandMat = new THREE.MeshStandardMaterial({color:0x1e3a8a, transparent:true, opacity:0, emissive:0xff7a00, emissiveIntensity:0});
const lanes = wells.map((w, k) => { const g = new THREE.Group(); g.visible = false; scene.add(g);
  (k === 0 ? LADDER : SAMPLES[k - 1]).forEach(s => { const b = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.02, 0.16), bandMat); b.userData.m = mob(s); g.add(b); });
  const dye = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.025, 0.17), mat(0x2563eb)); dye.userData.m = 0.95; dye.userData.dye = true; g.add(dye);
  return g; });
window.__lab3d = {camera, wells};
let nearWarned = false, hasBuffer = false, lidOn = false, swapped = true, connected = false, running = false, prog = 0, stopped = false, uv = false, ranOff = false;
const loaded = new Set();
wireTo(wires[0], -0.3, -L / 2 - 0.4); wireTo(wires[1], 0.3, L / 2 + 0.4);
function wiresShow() {
  const blackX = swapped ? L / 2 + 0.4 : -L / 2 - 0.4, redX = swapped ? -L / 2 - 0.4 : L / 2 + 0.4;
  wireTo(wires[0], -0.3, blackX); wireTo(wires[1], 0.3, redX);
  elBlack.material = swapped ? wireMat[1] : wireMat[0]; elRed.material = swapped ? wireMat[0] : wireMat[1];
  wires.forEach(m => m.visible = connected);
}
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
renderer.domElement.addEventListener('click', e => { if (XT.busy) return;
  const r = renderer.domElement.getBoundingClientRect();
  mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); ray.setFromCamera(mouse, camera);
  const hit = ray.intersectObjects(wells)[0]; if (!hit) return;
  const k = hit.object.userData.k;
  if (lidOn) return Tutor.tip('Open the lid to load wells.');
  if (!hasBuffer) return Tutor.wrong('Pour the buffer first. Without buffer the samples will not sink into the wells and the gel dries out.');
  if (loaded.has(k)) return Tutor.tip('This well is already loaded. Use a new well for each sample.');
  if (k !== 0 && !loaded.has(0)) Tutor.warn('Usually you load the DNA ladder (size marker) in well 1 first.');
  loaded.add(k); lanes[k].visible = true; hit.object.material = mat(0x2563eb); Sound.down();
  lanes[k].children.forEach(b => { b.position.set(X0, 0.29, hit.object.position.z); });
  msg(`Loaded wells: ${[...loaded].map(x => x + 1).sort().join(', ')}`);
  Tutor.check(k === 0 ? 'Ladder loaded. Its known sizes let you measure the other bands.' : 'Sample loaded. The blue loading dye makes it sink.');
});
$('buffer').onclick = () => { if (hasBuffer) return; hasBuffer = true; Sound.hiss(0.3, 800); setTimeout(() => Sound.hiss(0), 1200); Tutor.check('Buffer poured. It carries the current and keeps the gel wet.'); };
$('lid').onclick = () => {
  if (running) return Tutor.wrong('Never open the lid while the current is on. It is high voltage!');
  lidOn = !lidOn; lid.visible = lidOn; $('lid').textContent = lidOn ? 'Open lid' : 'Close lid'; Sound.pop();
  if (lidOn && loaded.size < 3) Tutor.warn('Load the ladder and at least two samples before closing the lid.'); else Tutor.check();
};
$('swap').onclick = () => { if (running) return Tutor.wrong('Stop the run before touching wires.'); swapped = !swapped; Sound.click(); wiresShow(); msg(swapped ? 'Red (+) is near the wells now.' : 'Black (−) is near the wells, red (+) at the far end.'); };
$('connect').onclick = () => {
  if (!lidOn) return Tutor.wrong('Close the lid before connecting the power. Safety first.');
  connected = true; Sound.click(); wiresShow();
  if (swapped) Tutor.warn('Check your wires! DNA is negative, so it runs to RED. Red must be at the FAR end, away from the wells. Remember: run to red.');
  else Tutor.check('Wires correct: black near the wells, red at the far end. Run to red!');
};
$('volt').oninput = () => { $('vv').textContent = $('volt').value; Sound.click(); };
$('volt').onchange = () => { if (+$('volt').value > 130) Tutor.warn('Very high voltage heats the gel and makes smiling, smeared bands. 80 to 120 V is best.'); else Tutor.check(); };
$('start').onclick = () => {
  if (!connected) return Tutor.wrong('Connect the wires first.');
  if (!hasBuffer || loaded.size === 0) return Tutor.wrong('Pour buffer and load samples first.');
  if (running) return;
  running = true; stopped = false; Sound.beep(); Tutor.check(swapped ? undefined : 'Current on! See the bubbles at the electrodes? That shows it is running.');
};
$('stop').onclick = () => {
  if (!running) return; running = false; stopped = true; Sound.beep(400); Tutor.run(null);
  if (prog < 0.6 && !ranOff) Tutor.warn('Stopped early. The bands are still close together. You can run more.'); else Tutor.check('Run stopped at the right time.');
};
$('uv').onclick = () => {
  if (running) return Tutor.wrong('Stop the run before viewing the gel.');
  uv = !uv; $('uv').classList.toggle('on', uv); Sound.click();
  scene.background.set(uv ? 0x05020f : 0x0b1022); gel.material.color.set(uv ? 0x1e1b4b : 0xf1f5f9);
  bandMat.color.set(uv ? 0xffb347 : 0x1e3a8a); bandMat.emissiveIntensity = uv ? 2.5 : 0; bandMat.opacity = uv ? 1 : (prog > 0.05 ? 0.15 : 0);
  buffer.material.opacity = uv ? 0.08 : 0.35; lid.material.opacity = uv ? 0.05 : 0.3; tank.material.opacity = uv ? 0.08 : 0.25;
  lanes.forEach(g => g.children.forEach(b => { if (b.userData.dye) b.visible = !uv; }));
  if (uv) Tutor.check('Under UV the DNA glows. Smaller pieces moved further. Compare each band with the ladder to read its size.');
};
const BENCH = {title: 'gel electrophoresis',
 no: {sandals: NO_SANDALS, blood: 'Blood is not DNA. You must extract the DNA first.', saline: 'Use TAE buffer: it keeps the pH stable so DNA stays negative.',
      leishman: 'Leishman stains blood cells, not DNA in a gel.'},
 exps: [
  {id: 'pcr', name: '🧬 Check a PCR product', aim: 'See if your PCR made one band of the right size.', need: ['pcrprod', 'gelx', 'tae', 'ladder', 'dye', 'stain', 'pipette', 'shield', 'gloves', 'coat', 'p_uv', 'p_power'], ok: ['goggles']},
  {id: 'plasmid', name: '🧬 Check a plasmid prep', aim: 'See if your plasmid DNA is clean and intact.', need: ['plasmid', 'gelx', 'tae', 'ladder', 'dye', 'stain', 'pipette', 'shield', 'gloves', 'coat', 'p_uv', 'p_power'], ok: ['goggles']},
 ],
 cats: [
  {name: '🧫 Samples', items: [['pcrprod', 'PCR product', 'DNA copied by PCR.'], ['plasmid', 'Plasmid DNA', 'Small circular DNA from bacteria.'], ['blood', 'Blood sample', 'Whole blood.']]},
  {name: '🧪 Gel and solutions', items: [['gelx', '1% agarose gel', 'A jelly with tiny pores that sieve DNA by size.'], ['tae', 'TAE running buffer', 'Carries the current and keeps pH steady.'],
    ['ladder', 'DNA ladder', 'Pieces of known size to compare with.'], ['dye', '6x loading dye', 'Makes samples heavy and blue so you can see them.'],
    ['stain', 'SYBR Safe DNA stain', 'Makes DNA glow under blue or UV light.'], ['saline', 'Saline', 'Salt water.'], ['leishman', 'Leishman stain', 'A blood stain.']]},
  {name: '🔧 Instruments', items: [['pipette', 'Micropipette and tips', 'Loads tiny volumes into wells.']]},
  {name: '🛡️ Safety gear', items: [['shield', '🛡️ UV face shield', 'UV light burns eyes and skin.'], PPE.gloves, PPE.coat, PPE.goggles, PPE.sandals]},
  {name: '⚠️ Precautions', items: [['p_uv', 'Never look at UV light without a shield', 'UV can burn your eyes within seconds.'], ['p_power', 'Switch off the power before opening the lid', 'The buffer carries high voltage.']]},
 ]};
Bench.setup(BENCH, exp => {
  
  const steps = [
  {text: 'Pour the running buffer to cover the gel.', ok: () => hasBuffer},
  {text: 'Click well 1 to load the DNA ladder.', hint: 'Wells are the small dark slots at the left edge of the gel.', ok: () => loaded.has(0)},
  {text: 'Click two or more other wells to load your samples.', ok: () => loaded.size >= 3},
  {text: 'Close the lid.', ok: () => lidOn},
  {text: 'Connect the wires so DNA runs to RED (red at the far end).', hint: 'Use Swap wires until black is near the wells, then Connect.', ok: () => connected && !swapped},
  {text: 'Set about 100 V and press Run.', ok: () => running && !swapped},
  {text: 'Stop when the blue dye is about 3/4 down the gel.', ok: () => stopped && prog >= 0.6},
  {text: 'Turn on the UV view to see the DNA bands.', ok: () => uv},
  ];
  Tutor.set(steps, 'Bench ready: ' + exp.name + '. Now use the machine.');
});
wiresShow(); msg('Wires start the WRONG way round. Can you fix them?');
let lastDraw = 0;
renderer.setAnimationLoop(t => {
  const dt = frameDt(t);
  buffer.scale.y += ((hasBuffer ? 1 : 0.01) - buffer.scale.y) * 0.04; buffer.position.y = 0.25 * buffer.scale.y;
  lid.position.y += ((lidOn ? 0.72 : 2.2) - lid.position.y) * 0.1;
  const v = +$('volt').value;
  if (running) {
    const dir = swapped ? -1 : 1; prog += dir * v / 100 * dt / 14;
    Tutor.run(Math.abs(prog), `Running at ${v} V… dye front ${Math.round(Math.max(prog, 0) * 100)}% down the gel`);
    if (prog < -0.06 && !ranOff) { ranOff = true; running = false; Sound.alarm(); lanes.forEach(g => g.visible = false); Tutor.run(null);
      Tutor.wrong('Your DNA ran backwards out of the wells into the buffer! DNA is negative and moves toward the red electrode. Swap the wires and reload.'); }
    if (prog > 1.02) { running = false; stopped = true; Sound.alarm(); Tutor.run(null); Tutor.wrong('You ran too long. The dye and the smallest bands ran off the end of the gel!'); }
    if (prog > 0.85 && !nearWarned) { nearWarned = true; Tutor.warn('The dye is near the end. Stop now!'); }
  }
  [bubblesA, bubblesB].forEach((bb, k) => { bb.visible = running; if (running) bb.children.forEach(p => { p.userData.t = (p.userData.t + 0.02 * (k ? 1.6 : 1)) % 1;
      const x = (k ? elRed : elBlack).position.x; p.position.set(x + Math.sin(p.id) * 0.04, 0.15 + p.userData.t * 0.35, -W / 2 + ((p.id * 37) % 100) / 100 * W); }); });
  Sound.hiss(running ? 0.12 : 0, 5000); Sound.motor(running ? 0.03 : 0);
  if (ranOff && loaded.size) { loaded.clear(); wells.forEach(w => w.material = mat(0x334155)); }
  const p = Math.max(prog, 0);
  lanes.forEach(g => g.children.forEach(b => { b.position.x = X0 + p * (L - 0.4) * b.userData.m; }));
  if (!uv) bandMat.opacity = p > 0.05 ? 0.15 : 0;
  if (t - lastDraw > 200) { lastDraw = t; screen.userData.draw(running ? `${v} V` : '0 V', running ? `${(v / 2.2).toFixed(0)} mA` : 'OUTPUT OFF', running ? 'RUN' : 'STOP'); }
  controls.update(); renderer.render(scene, camera);
});
</script>
"""

PCR = r"""
<div id="wrap"><div id="ui"><h4>🧬 3D PCR Thermocycler</h4>
 Add to the master mix:<div class="row">
 <button data-r="buffer">Buffer</button><button data-r="dntp">dNTPs</button><button data-r="primers">Primers</button>
 <button data-r="taq">Taq polymerase</button><button data-r="dna">Template DNA</button></div>
 <div class="row"><button id="loadt">Load tubes</button><button id="lid">Close lid</button></div>
 <label>Annealing: <b id="anv">45</b> °C <input type="range" id="anneal" min="40" max="75" value="45"></label>
 <label>Cycles: <b id="cyv">10</b> <input type="range" id="cycles" min="5" max="40" value="10"></label>
 <div class="row"><button id="run">▶ Run program</button><button id="abort">■ Abort</button></div>
 <div id="msg"></div></div>
 <div id="hint">Drag to rotate · Scroll to zoom</div><div id="err"></div></div>
<script type="module">
__COMMON__
camera.position.set(2.8, 3.4, 4.4); controls.target.set(0.4, 0.7, 0);
const bodyM = at(new THREE.Mesh(new THREE.BoxGeometry(2.4, 1.0, 1.9), mat(0xe2e8f0, 0.2, 0.5)), 0, 0.5, 0); scene.add(bodyM);
const blockMat = new THREE.MeshStandardMaterial({color:0x94a3b8, metalness:0.7, roughness:0.3, emissive:0x000000});
const block = at(new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.12, 0.6), blockMat), -0.3, 1.04, 0); scene.add(block);
const tubes = []; for (let k = 0; k < 8; k++) { const t = new THREE.Group(); t.position.set(-0.82 + k * 0.15, 1.6, 0);
  t.add(new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.03, 0.22, 12), glassMat(0xf0f9ff, 0.7)));
  const liq = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.025, 0.08, 12), glassMat(0xfde68a, 0.9)); liq.position.y = -0.06; t.add(liq);
  t.visible = false; scene.add(t); tubes.push(t); }
const lidG = new THREE.Group(); lidG.position.set(0, 1.0, -0.95); scene.add(lidG);
const lidM = at(new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.25, 1.9), mat(0xcbd5e1, 0.3, 0.4)), 0, 0.12, 0.95); lidG.add(lidM);
const screen = makeScreen(0.8, 0.45, 0x38bdf8); screen.position.set(0.75, 0.6, 0.96); scene.add(screen);
const graph = document.createElement('canvas'); graph.width = 256; graph.height = 128; const gg = graph.getContext('2d');
const gtex = new THREE.CanvasTexture(graph); const gmesh = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 0.5), new THREE.MeshBasicMaterial({map: gtex}));
gmesh.position.set(-0.5, 0.55, 0.96); scene.add(gmesh);
// master-mix tube
const mix = new THREE.Group(); mix.position.set(1.6, 0, 1.2); scene.add(mix);
mix.add(at(new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.1, 0.6, 20), glassMat(0xe0f2fe, 0.4)), 0, 0.3, 0));
const mixLiq = at(new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.1, 0.1, 20), glassMat(0xfde68a, 0.9)), 0, 0.08, 0); mix.add(mixLiq); mixLiq.visible = false;
const added = new Set(); let loaded = false, lidClosed = false, running = false, done = false, t0 = 0, temp = 25, cyc = 0, hist = [], aborted = false;
const NEED = ['buffer', 'dntp', 'primers', 'taq', 'dna'];
const NAMES = {buffer: 'buffer (keeps pH and Mg2+ right)', dntp: 'dNTPs (the A, T, G, C building blocks)', primers: 'primers (short DNA that marks where copying starts)', taq: 'Taq polymerase (the heat-stable copying enzyme)', dna: 'template DNA (the DNA you want to copy)'};
document.querySelectorAll('[data-r]').forEach(b => b.onclick = () => {
  const r = b.dataset.r; if (loaded) return Tutor.wrong('The tubes are already in the machine. Add everything to the mix BEFORE loading.');
  if (added.has(r)) return Tutor.tip('Already added. Adding twice changes the concentrations.');
  added.add(r); b.classList.add('on'); Sound.down(); mixLiq.visible = true; mixLiq.scale.y = 1 + added.size * 0.9; mixLiq.position.y = 0.04 + added.size * 0.045;
  if (r === 'taq' && added.size < 4) Tutor.tip('Good practice: add the enzyme near the end and keep it on ice.', true);
  Tutor.check('Added ' + NAMES[r] + '.') || Tutor.tip('Added ' + NAMES[r] + '.', true);
});
$('loadt').onclick = () => {
  if (added.size < 5) Tutor.warn(`Your mix is missing: ${NEED.filter(x => !added.has(x)).join(', ')}. PCR will fail without every ingredient.`);
  if (lidClosed) return Tutor.wrong('Open the lid first.');
  loaded = true; tubes.forEach(t => t.visible = true); Sound.click(); Tutor.check('Tubes loaded into the heating block.');
};
$('lid').onclick = () => {
  if (running) return Tutor.wrong('Never open the lid during a run. The lid is hot and the run will fail.');
  lidClosed = !lidClosed; $('lid').textContent = lidClosed ? 'Open lid' : 'Close lid'; Sound.pop(); Tutor.check('Lid closed. The heated lid stops water evaporating.');
};
$('anneal').oninput = () => { $('anv').textContent = $('anneal').value; Sound.click(); };
$('anneal').onchange = () => { const a = +$('anneal').value;
  if (a > 68) Tutor.warn('Too hot! Primers cannot stick to the DNA above about 68 °C, so you get no product.');
  else if (a < 50) Tutor.warn('Too cold. Primers stick to wrong places, giving extra wrong bands. Use about 55 to 62 °C.');
  else Tutor.check('Good annealing temperature. Primers bind only to their exact match.'); };
$('cycles').oninput = () => { $('cyv').textContent = $('cycles').value; Sound.click(); };
$('cycles').onchange = () => { const c = +$('cycles').value; if (c < 25) Tutor.tip('Too few cycles gives very little DNA. 25 to 35 is typical.'); else if (c > 35) Tutor.tip('More than 35 cycles mostly adds errors and wrong products.'); else Tutor.check(); };
$('run').onclick = () => {
  if (!loaded) return Tutor.wrong('Load the tubes first.');
  if (!lidClosed) return Tutor.wrong('Close the lid before running.');
  if (running) return;
  running = true; done = false; aborted = false; t0 = 0; cyc = 0; hist = []; Sound.beep(); Tutor.check('Program started. Watch the block heat and cool.');
};
$('abort').onclick = () => { if (!running) return; running = false; aborted = true; Tutor.run(null); Tutor.warn('Run aborted. The samples are incomplete.'); };
const goodAnneal = () => +$('anneal').value >= 50 && +$('anneal').value <= 68;
const goodCycles = () => +$('cycles').value >= 25 && +$('cycles').value <= 35;
const BENCH = {title: 'PCR',
 no: {sandals: NO_SANDALS, blood: 'Blood contains PCR inhibitors such as heme. Use purified DNA.', hot: 'Heat damages the enzymes before the run. Keep them on ice.'},
 exps: [
  {id: 'gene', name: '🧬 Amplify a gene from DNA', aim: 'Copy one gene from purified DNA millions of times.', need: ['dna', 'ice', 'water', 'primers', 'pcrtubes', 'pipette', 'ftips', 'gloves', 'coat', 'p_ice', 'p_tips'], ok: ['goggles', 'spin']},
  {id: 'colony', name: '🦠 Colony PCR', aim: 'Check bacterial colonies for an inserted gene.', need: ['colony', 'ice', 'water', 'primers', 'pcrtubes', 'pipette', 'ftips', 'gloves', 'coat', 'p_ice', 'p_tips'], ok: ['goggles', 'spin']},
 ],
 cats: [
  {name: '🧫 Template', items: [['dna', 'Purified DNA', 'Clean DNA from an extraction kit.'], ['colony', 'Bacterial colony', 'A colony picked from a plate.'], ['blood', 'Whole blood tube', 'Untreated blood.']]},
  {name: '🧪 Reagents', items: [['primers', 'Primer pair (forward + reverse)', 'Mark the start and end of the gene.'], ['water', 'Nuclease-free water', 'Water with no DNA-cutting enzymes.'], ['ice', '🧊 Ice box', 'Keeps enzymes and reagents cold.']]},
  {name: '🔧 Instruments', items: [['pcrtubes', 'PCR tubes (0.2 mL)', 'Thin-walled so heat passes quickly.'], ['pipette', 'Micropipette', 'Measures tiny volumes.'],
    ['ftips', 'Filter tips', 'Stop aerosols contaminating the pipette.'], ['spin', 'Mini centrifuge', 'A quick spin brings drops to the bottom.'], ['hot', 'Hot water bath', 'Keeps tubes warm.']]},
  {name: '🛡️ Safety gear', items: [PPE.gloves, PPE.coat, PPE.goggles, PPE.sandals]},
  {name: '⚠️ Precautions', items: [['p_ice', 'Keep the enzyme and reagents on ice', 'Taq and primers degrade when warm.'], ['p_tips', 'Use a new tip for every reagent and sample', 'Stops contamination, which gives false results.']]},
 ]};
Bench.setup(BENCH, exp => {
  
  const steps = [
  {text: 'Add all 5 ingredients to the master mix: buffer, dNTPs, primers, Taq and template DNA.', hint: 'Click each ingredient button once.', ok: () => added.size === 5},
  {text: 'Load the tubes into the machine.', ok: () => loaded},
  {text: 'Close the heated lid.', ok: () => lidClosed},
  {text: 'Set the annealing temperature to about 55 to 62 °C.', hint: 'Annealing is when primers stick to the DNA. Too hot: they cannot stick. Too cold: they stick anywhere.', ok: () => +$('anneal').value >= 52 && +$('anneal').value <= 65},
  {text: 'Set 25 to 35 cycles.', ok: goodCycles},
  {text: 'Press Run program and watch the cycles.', ok: () => running || done},
  {text: 'Wait for the program to finish.', ok: () => done},
  ];
  Tutor.set(steps, 'Bench ready: ' + exp.name + '. Now use the machine.');
});
// one cycle = 95 (denature) -> anneal -> 72 (extend). Each stage 0.6 s here.
const STAGE = 0.6;
function phase(t) { const k = Math.floor(t / STAGE) % 3; return [95, +$('anneal').value, 72][k]; }
function drawGraph() {
  gg.fillStyle = '#020617'; gg.fillRect(0, 0, 256, 128); gg.strokeStyle = '#f97316'; gg.lineWidth = 2; gg.beginPath();
  hist.slice(-120).forEach((v, k) => { const y = 120 - (v - 20) / 80 * 110; k ? gg.lineTo(k * 2.1, y) : gg.moveTo(0, y); }); gg.stroke();
  gg.fillStyle = '#94a3b8'; gg.font = '13px monospace'; gg.fillText('95', 2, 20); gg.fillText('°C', 2, 120); gtex.needsUpdate = true;
}
let lastDraw = 0, lastStage = -1;
renderer.setAnimationLoop(t => {
  const dt = frameDt(t);
  lidG.rotation.x += ((lidClosed ? 0 : -1.6) - lidG.rotation.x) * 0.1;
  tubes.forEach(tb => tb.position.y += ((loaded ? 1.1 : 1.6) - tb.position.y) * 0.1);
  if (running) {
    t0 += dt; const target = phase(t0); temp += (target - temp) * Math.min(1, dt * 8);
    const st = Math.floor(t0 / STAGE); if (st !== lastStage) { lastStage = st; Sound.beep([880, 520, 680][st % 3]); }
    cyc = Math.floor(t0 / (STAGE * 3)); const N = +$('cycles').value;
    Tutor.run(cyc / N, `Cycle ${Math.min(cyc + 1, N)} of ${N}: ${['Denaturing 95 °C: DNA strands separate', 'Annealing: primers stick', 'Extending 72 °C: Taq copies DNA'][st % 3]}`);
    if (cyc >= N) { running = false; done = true; Sound.done(); Tutor.run(1, 'Program complete, holding at 4 °C');
      const ok = added.size === 5 && goodAnneal();
      if (!ok) Tutor.wrong(added.size < 5 ? 'No product! Something was missing from the master mix. Every ingredient is needed.' : 'No product or wrong products, because the annealing temperature was wrong.');
      else Tutor.check(`Done! Starting from 1 copy you now have about 2^${N} = ${Math.pow(2, N).toExponential(1)} copies. Check them on a gel.`); }
  } else temp += ((done ? 4 : 25) - temp) * Math.min(1, dt * 2);
  const h = clamp((temp - 25) / 70, 0, 1), c = clamp((25 - temp) / 21, 0, 1);
  blockMat.emissive.setRGB(h * 0.8, h * 0.15, c * 0.6);
  hist.push(temp);
  if (t - lastDraw > 120) { lastDraw = t; drawGraph();
    screen.userData.draw(`${temp.toFixed(0)}°C`, running ? `CYCLE ${cyc + 1}/${$('cycles').value}` : done ? 'HOLD 4°C' : 'IDLE', running ? 'COPIES ' + Math.pow(2, cyc).toExponential(0) : ''); }
  controls.update(); renderer.render(scene, camera);
});
</script>
"""

ECG = r"""
<div id="wrap"><div id="ui"><h4>❤️ 3D ECG Machine</h4>
 Place electrode: <b id="cur">RA</b><br><span id="curtxt"></span>
 <div class="row"><button id="clean">Clean skin</button><button id="relax">Ask patient to relax</button></div>
 <label><input type="checkbox" id="moving"> Patient moving / talking</label>
 <div class="row"><button id="rec">▶ Record ECG</button><button id="stop">■ Stop</button></div>
 <div id="msg"></div></div>
 <div id="hint">Drag to rotate · Click the glowing spots on the patient to place electrodes</div><div id="err"></div></div>
<script type="module">
__COMMON__
camera.position.set(0.6, 2.0, 4.2); controls.target.set(0.4, 1.2, 0);
const skin = mat(0xe0ac69, 0, 0.8);
const torso = at(new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.38, 1.1, 24), skin), 0, 1.35, 0); torso.scale.z = 0.7; scene.add(torso);
scene.add(at(new THREE.Mesh(new THREE.SphereGeometry(0.22, 24, 16), skin), 0, 2.15, 0));
scene.add(at(new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.15, 12), skin), 0, 1.95, 0));
[-1, 1].forEach(s => { scene.add(at(new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.07, 1.0, 12), skin), s * 0.6, 1.35, 0, 0, 0, s * 0.35));
  scene.add(at(new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.08, 1.0, 12), mat(0x1e3a8a, 0, 0.8)), s * 0.2, 0.5, 0)); });
const cart = at(new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.7, 0.6), mat(0x334155)), 1.6, 0.9, -0.3); scene.add(cart);
const ecgCv = document.createElement('canvas'); ecgCv.width = 512; ecgCv.height = 200; const eg = ecgCv.getContext('2d');
const etex = new THREE.CanvasTexture(ecgCv); const emesh = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 0.5), new THREE.MeshBasicMaterial({map: etex}));
emesh.position.set(1.6, 1.55, -0.2); scene.add(emesh);
const SPOTS = [
  ['RA', 'Right arm: inner right wrist or forearm (red).', [-0.78, 0.92, 0.12], 0xef4444],
  ['LA', 'Left arm: inner left wrist or forearm (yellow).', [0.78, 0.92, 0.12], 0xfacc15],
  ['RL', 'Right leg: right ankle (black, the ground).', [-0.2, 0.1, 0.13], 0x111827],
  ['LL', 'Left leg: left ankle (green).', [0.2, 0.1, 0.13], 0x22c55e],
  ['V1', 'V1: 4th intercostal space, just RIGHT of the breastbone.', [-0.07, 1.55, 0.31], 0xffffff],
  ['V2', 'V2: 4th intercostal space, just LEFT of the breastbone.', [0.07, 1.55, 0.31], 0xffffff],
  ['V3', 'V3: halfway between V2 and V4.', [0.16, 1.47, 0.3], 0xffffff],
  ['V4', 'V4: 5th intercostal space, mid-clavicular line (below the middle of the left collarbone).', [0.25, 1.39, 0.28], 0xffffff],
  ['V5', 'V5: same level as V4, front of the armpit (anterior axillary line).', [0.36, 1.39, 0.2], 0xffffff],
  ['V6', 'V6: same level as V4, middle of the armpit (mid-axillary line).', [0.43, 1.39, 0.06], 0xffffff],
];
const spots = SPOTS.map(([n, , p, col], k) => { const m = at(new THREE.Mesh(new THREE.SphereGeometry(0.035, 12, 8), new THREE.MeshBasicMaterial({color:0x38bdf8, transparent:true, opacity:0.5})), ...p);
  m.userData = {k, col}; scene.add(m); return m; });
window.__lab3d = {camera, spots};
let order = 0, cleaned = false, relaxed = false, recording = false, recorded = 0, phaseT = 0, x = 0, lastBeat = 0;
function showCur() { $('cur').textContent = order < 10 ? SPOTS[order][0] : 'all placed ✓'; $('curtxt').textContent = order < 10 ? SPOTS[order][1] : ''; }
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
renderer.domElement.addEventListener('click', e => { if (XT.busy) return;
  const r = renderer.domElement.getBoundingClientRect(); mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); ray.setFromCamera(mouse, camera);
  const hit = ray.intersectObjects(spots)[0]; if (!hit || order >= 10) return;
  if (!cleaned) return Tutor.wrong('Clean the skin first. Oil and sweat give a noisy trace.');
  const k = hit.object.userData.k;
  if (hit.object.userData.placed) return Tutor.tip('An electrode is already there.');
  if (k !== order) return Tutor.wrong(`That is the ${SPOTS[k][0]} position, not ${SPOTS[order][0]}. ${SPOTS[order][1]}`);
  hit.object.userData.placed = true; hit.object.material = new THREE.MeshStandardMaterial({color: hit.object.userData.col, emissive: hit.object.userData.col, emissiveIntensity: 0.4}); hit.object.scale.setScalar(1.4);
  Sound.pop(); order++; showCur();
  if (!Tutor.check(order === 10 ? 'All 10 electrodes placed. That gives the 12-lead ECG.' : undefined)) Tutor.tip(`✓ ${SPOTS[order - 1][0]} placed. Next electrode: ${order < 10 ? SPOTS[order][1] : ''}`, true);
});
$('clean').onclick = () => { cleaned = true; Sound.hiss(0.2, 4000); setTimeout(() => Sound.hiss(0), 500); Tutor.check('Skin cleaned with alcohol swab. Good contact means a clean signal.'); };
$('relax').onclick = () => { relaxed = true; $('moving').checked = false; Sound.beep(); Tutor.check('The patient is lying still and breathing normally.'); };
$('moving').onchange = () => { relaxed = !$('moving').checked; if (!relaxed) Tutor.warn('Movement makes a wobbly, noisy trace (artefact). Ask the patient to relax.'); };
$('rec').onclick = () => {
  if (order < 10) return Tutor.wrong(`Place all electrodes first. ${10 - order} still to go.`);
  recording = true; recorded = 0; Sound.beep(); if (!relaxed) Tutor.warn('Recording, but the patient is moving. Look at the noise!'); else Tutor.check('Recording. Watch the waves and listen to the beeps.');
};
$('stop').onclick = () => { recording = false; Tutor.run(null); };
const BENCH = {title: 'ECG',
 no: {apron: 'An ECG uses no radiation, so no lead apron is needed.'},
 exps: [
  {id: 'rest', name: '❤️ Resting 12-lead ECG', aim: 'Record the heart\'s electrical activity at rest.', need: ['electrodes', 'swabs', 'paper', 'p_consent', 'p_privacy', 'p_cal'], ok: ['gloves', 'gel', 'p_metal', 'coat']},
  {id: 'hairy', name: '❤️ ECG on a hairy chest', aim: 'Get good electrode contact when there is chest hair.', need: ['electrodes', 'swabs', 'razor', 'paper', 'p_consent', 'p_privacy', 'p_cal'], ok: ['gloves', 'gel', 'p_metal', 'coat']},
 ],
 cats: [
  {name: '🔧 Supplies', items: [['electrodes', '10 adhesive electrodes', '4 limb + 6 chest electrodes make 12 leads.'], ['swabs', 'Alcohol swabs', 'Remove skin oil for good contact.'],
    ['razor', 'Disposable razor', 'Clears hair from electrode spots.'], ['paper', 'ECG paper', 'Prints the trace: 25 mm per second.'], ['gel', 'Conductive gel', 'Improves contact (many electrodes come pre-gelled).'],
    ['apron', 'Lead apron', 'Radiation shield.']]},
  {name: '🛡️ Safety gear', items: [PPE.gloves, PPE.coat]},
  {name: '⚠️ Precautions', items: [['p_consent', 'Explain the test and get consent', 'The patient must agree and know it is painless.'], ['p_privacy', 'Ensure privacy (screen or drape)', 'The chest must be uncovered.'],
    ['p_cal', 'Check calibration: 10 mm = 1 mV', 'Wrong calibration makes waves look too big or small.'], ['p_metal', 'Remove watches and jewellery', 'Metal can add noise.']]},
 ]};
Bench.setup(BENCH, exp => {
  
  const steps = [
  {text: 'Clean the skin where the electrodes go.', ok: () => cleaned},
  {text: 'Place all 10 electrodes: click the glowing spots in the order shown in the left panel.', hint: 'Start with the limbs (RA, LA, RL, LL), then the chest leads V1 to V6.', ok: () => order === 10},
  {text: 'Ask the patient to relax and lie still.', ok: () => relaxed},
  {text: 'Press Record ECG and record for 10 seconds.', ok: () => recorded >= 10 && relaxed},
  ];
  Tutor.set(steps, 'Bench ready: ' + exp.name + '. Now use the machine.');
});
showCur();
function ecgAt(p) {   // p 0..1 within one beat
  const g = (c, w, a) => a * Math.exp(-(((p - c) / w) ** 2));
  return g(0.18, 0.035, 0.15) - g(0.36, 0.012, 0.15) + g(0.4, 0.014, 1.2) - g(0.43, 0.012, 0.3) + g(0.68, 0.06, 0.3);
}
eg.fillStyle = '#04150c'; eg.fillRect(0, 0, 512, 200);
let prevY = 100;
renderer.setAnimationLoop(t => {
  const dt = frameDt(t);
  spots.forEach(s => { if (!s.userData.placed) s.material.opacity = s.userData.k === order ? 0.5 + Math.sin(t / 200) * 0.4 : 0.15; });
  if (recording) {
    recorded += dt; Tutor.run(Math.min(recorded / 10, 1), `Recording… heart rate 75 bpm · ${Math.min(recorded, 10).toFixed(0)} of 10 s`);
    phaseT += dt / 0.8;   // 75 bpm
    if (Math.floor(phaseT) !== lastBeat) { lastBeat = Math.floor(phaseT); Sound.beep(1000); }
    for (let s = 0; s < 3; s++) {
      const p = (phaseT + s * dt / 3 / 0.8) % 1; const noise = relaxed ? 0 : (Math.sin(t / 90 + s) * 8 + (Math.random() - 0.5) * 14);
      const y = 120 - ecgAt(p) * 80 + noise;
      eg.fillStyle = '#04150c'; eg.fillRect(x, 0, 6, 200); eg.strokeStyle = '#4ade80'; eg.lineWidth = 2; eg.beginPath(); eg.moveTo(x - 1, prevY); eg.lineTo(x, y); eg.stroke();
      prevY = y; x = (x + 1) % 512;
    }
    eg.fillStyle = '#4ade80'; eg.font = '16px monospace'; eg.fillText('HR 75', 440, 20); etex.needsUpdate = true;
    if (recorded >= 10 && recorded - dt < 10) { Sound.done(); if (relaxed) Tutor.check('ECG recorded! Each beat: P wave (atria), QRS complex (ventricles), T wave (recovery). Normal sinus rhythm.'); }
  }
  controls.update(); renderer.render(scene, camera);
});
</script>
"""

XRAY = r"""
<div id="wrap"><div id="ui"><h4>☢️ 3D X-ray Machine</h4>
 <div class="row"><button id="apron">Lead apron on patient</button><button id="pos">Position patient</button></div>
 <label>Collimation (beam size): <b id="colv">40</b> cm <input type="range" id="col" min="10" max="45" value="45"></label>
 <label>kVp (penetration): <b id="kvv">60</b> <input type="range" id="kv" min="40" max="130" value="60"></label>
 <label>mAs (amount): <b id="mav">2</b> <input type="range" id="ma" min="1" max="20" value="2"></label>
 <div class="row"><button id="shield">Go behind the shield</button><button id="hold">"Breathe in and hold"</button></div>
 <div class="row"><button id="expose">☢️ Expose</button></div>
 <div id="msg"></div></div>
 <canvas id="view" width="150" height="150" style="border-radius:8px"></canvas>
 <div id="hint">Drag to rotate · Scroll to zoom</div><div id="err"></div></div>
<script type="module">
__COMMON__
camera.position.set(3.2, 2.6, 4.4); controls.target.set(0.3, 1.2, 0);
const skin = mat(0xe0ac69, 0, 0.8);
const detector = at(new THREE.Mesh(new THREE.BoxGeometry(1.2, 1.5, 0.15), mat(0x475569)), 0, 1.4, -0.6); scene.add(detector);
scene.add(at(new THREE.Mesh(new THREE.BoxGeometry(0.15, 2.5, 0.15), mat(0x94a3b8)), 0, 1.25, -0.8));
const pat = new THREE.Group(); pat.position.set(1.4, 0, 0.6); scene.add(pat);
pat.add(at(new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.28, 0.9, 20), skin), 0, 1.45, 0)); pat.add(at(new THREE.Mesh(new THREE.SphereGeometry(0.17, 20, 14), skin), 0, 2.08, 0));
pat.add(at(new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.09, 1.0, 12), mat(0x1e3a8a)), -0.12, 0.5, 0)); pat.add(at(new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.09, 1.0, 12), mat(0x1e3a8a)), 0.12, 0.5, 0));
const apronM = at(new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.36, 0.5, 20, 1, true), mat(0x1d4ed8, 0.1, 0.6)), 0, 0.85, 0); apronM.visible = false; pat.add(apronM);
const head = new THREE.Group(); head.position.set(0, 1.45, 2.4); scene.add(head);
head.add(at(new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.45, 0.5), mat(0xe2e8f0)), 0, 0, 0));
head.add(at(new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.4, 0.2), mat(0x334155)), 0, 0, -0.32));
scene.add(at(new THREE.Mesh(new THREE.BoxGeometry(0.12, 2.6, 0.12), mat(0x94a3b8)), 0, 1.3, 2.75));
const lightField = at(new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({color:0xfef08a, transparent:true, opacity:0.25, side:THREE.DoubleSide})), 0, 1.45, -0.5); scene.add(lightField);
const shieldM = at(new THREE.Mesh(new THREE.BoxGeometry(0.9, 2.0, 0.1), glassMat(0x93c5fd, 0.4)), 2.6, 1.0, 2.2, 0, -0.6); scene.add(shieldM);
const tech = new THREE.Group(); scene.add(tech); tech.position.set(1.0, 0, 2.0);
tech.add(at(new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.2, 1.0, 16), mat(0x0d9488)), 0, 1.0, 0)); tech.add(at(new THREE.Mesh(new THREE.SphereGeometry(0.15, 16, 12), skin), 0, 1.65, 0));
const flash = new THREE.PointLight(0xc4b5fd, 0, 6); flash.position.set(0, 1.45, 1.6); scene.add(flash);
let apron = false, positioned = false, behind = false, held = false, exposures = 0, good = false, flashT = 0;
const V = id => +$(id).value;
const view = $('view').getContext('2d');
function drawXray() {
  const e = V('kv') / 75 * Math.sqrt(V('ma') / 8);   // exposure index, 1 = ideal
  view.fillStyle = '#000'; view.fillRect(0, 0, 150, 150);
  const lung = clamp(0.95 - e * 0.55, 0, 1), bone = clamp(1.25 - e * 0.45, 0, 1), soft = clamp(1.1 - e * 0.5, 0, 1);
  const c = v => `rgb(${(v * 255) | 0},${(v * 255) | 0},${(v * 255) | 0})`;
  view.fillStyle = c(soft); view.fillRect(15, 10, 120, 140);
  view.fillStyle = c(lung * 0.5); view.beginPath(); view.ellipse(52, 70, 26, 45, 0.08, 0, 6.28); view.ellipse(98, 70, 26, 45, -0.08, 0, 6.28); view.fill();
  view.fillStyle = c(soft * 0.95); view.beginPath(); view.ellipse(82, 95, 22, 20, 0, 0, 6.28); view.fill();
  view.strokeStyle = c(bone); view.lineWidth = 3;
  for (let k = 0; k < 8; k++) { view.beginPath(); view.ellipse(75, 30 + k * 12, 52, 10, 0, 3.4, 6.0); view.stroke(); }
  view.fillStyle = c(bone); view.fillRect(71, 10, 8, 135);
  const col = V('col'); if (col < 25) { view.fillStyle = '#000'; const m = (25 - col) * 3; view.fillRect(0, 0, m, 150); view.fillRect(150 - m, 0, m, 150); }
  if (!held) { view.filter = 'blur(2px)'; view.drawImage(view.canvas, 0, 0); view.filter = 'none'; }
  return e;
}
function upd() {
  const c = V('col'); lightField.scale.set(c / 30, c / 30, 1);
  $('colv').textContent = c; $('kvv').textContent = V('kv'); $('mav').textContent = V('ma');
}
['col', 'kv', 'ma'].forEach(id => { $(id).oninput = () => { upd(); Sound.click(); }; });
$('col').onchange = () => { const c = V('col'); if (c > 38) Tutor.warn('The beam is wider than the chest. That gives extra radiation to the patient. Narrow it to just the chest.'); else if (c < 25) Tutor.warn('Too narrow. Part of the lungs will be cut off.'); else Tutor.check('Collimated to the chest only. Less radiation and a sharper image.'); };
$('kv').onchange = () => Tutor.check(); $('ma').onchange = () => Tutor.check();
$('apron').onclick = () => { apron = true; apronM.visible = true; Sound.pop(); Tutor.check('Lead apron protects the abdomen and reproductive organs.'); };
$('pos').onclick = () => { positioned = true; Sound.click(); Tutor.check('Patient standing with the chest against the detector, shoulders rolled forward.'); };
$('shield').onclick = () => { behind = true; Sound.click(); Tutor.check('You are behind the lead glass shield. Distance and shielding protect you.'); };
$('hold').onclick = () => { held = true; Sound.beep(); Tutor.check('Deep breath in expands the lungs and stops movement blur.'); setTimeout(() => { held = false; }, 12000); };
$('expose').onclick = () => {
  if (!positioned) return Tutor.wrong('Position the patient first.');
  if (!behind) return Tutor.wrong('STOP! You are still in the room. Go behind the shield before exposing. Never expose yourself to radiation.');
  if (!apron) Tutor.warn('Exposed without a lead apron. Always protect the parts of the patient that do not need imaging.');
  exposures++; flashT = 1; Sound.beep(1400); setTimeout(() => Sound.beep(1400), 250);
  const e = drawXray(); good = false;
  if (!held) Tutor.wrong('The image is blurred because the patient was breathing. Say "Breathe in and hold" just before exposing.');
  else if (e < 0.75) Tutor.wrong('Underexposed: the image is too white and the lungs are not visible. Increase kVp or mAs. Try about 75 kVp and 8 mAs.');
  else if (e > 1.35) Tutor.wrong('Overexposed: the image is too dark, and the patient got extra dose. Lower kVp or mAs.');
  else { good = true; Tutor.check('Great chest X-ray! Ribs, spine, heart and dark air-filled lungs are all clear.'); }
  msg(`Exposure #${exposures}. ${good ? '✅ Diagnostic quality.' : 'Repeat needed.'} Remember ALARA: as low as reasonably achievable.`);
};
const BENCH = {title: 'X-ray',
 no: {sandals: NO_SANDALS, phone: 'Keep phones out of the X-ray room. They distract and can show up in the image.'},
 exps: [
  {id: 'chest', name: '🫁 Chest X-ray (PA view)', aim: 'Image the lungs, heart and ribs from back to front.', need: ['detector', 'marker', 'apron', 'badge', 'p_preg', 'p_metal', 'p_id', 'p_door'], ok: ['coat', 'gloves']},
 ],
 cats: [
  {name: '🔧 Equipment', items: [['detector', 'Detector / cassette', 'Captures the X-rays that pass through the body.'], ['marker', 'L / R marker', 'Shows which side is left or right on the image.'],
    ['apron', 'Lead apron (for the patient)', 'Shields parts that do not need imaging.'], ['badge', 'Dosimeter badge (for you)', 'Measures the radiation dose you receive.'], ['phone', '📱 Mobile phone', 'Your phone.']]},
  {name: '🛡️ Safety gear', items: [PPE.coat, PPE.gloves, PPE.sandals]},
  {name: '⚠️ Precautions', items: [['p_preg', 'Ask female patients about pregnancy', 'X-rays can harm an unborn baby.'], ['p_metal', 'Remove necklaces and metal from the chest', 'Metal blocks X-rays and hides the lungs.'],
    ['p_id', 'Check the patient\'s identity', 'X-raying the wrong person gives needless radiation.'], ['p_door', 'Close the door: warning light on', 'Stops others walking into the beam.']]},
 ]};
Bench.setup(BENCH, exp => {
  
  const steps = [
  {text: 'Put the lead apron on the patient.', ok: () => apron},
  {text: 'Position the patient against the detector.', ok: () => positioned},
  {text: 'Narrow the beam (collimation) to just the chest, about 30 to 35 cm.', ok: () => V('col') >= 25 && V('col') <= 38},
  {text: 'Set exposure for a chest: about 75 kVp and 8 mAs.', hint: 'kVp controls penetration, mAs controls the amount of X-rays.', ok: () => Math.abs(V('kv') - 75) <= 15 && V('ma') >= 5 && V('ma') <= 12},
  {text: 'Go behind the shield.', ok: () => behind},
  {text: 'Say "Breathe in and hold", then press Expose.', ok: () => good},
  ];
  Tutor.set(steps, 'Bench ready: ' + exp.name + '. Now use the machine.');
});
upd(); view.fillStyle = '#111'; view.fillRect(0, 0, 150, 150);
renderer.setAnimationLoop(t => {
  const dt = frameDt(t);
  tech.position.x += ((behind ? 2.9 : 1.0) - tech.position.x) * 0.06; tech.position.z += ((behind ? 2.7 : 2.0) - tech.position.z) * 0.06;
  pat.position.x += ((positioned ? 0 : 1.4) - pat.position.x) * 0.06; pat.position.z += ((positioned ? -0.3 : 0.6) - pat.position.z) * 0.06;
  pat.scale.y = 1 + (held ? 0.02 : Math.sin(t / 600) * 0.01);
  if (flashT > 0) { flashT -= dt * 2; flash.intensity = 30 * Math.max(flashT, 0); }
  controls.update(); renderer.render(scene, camera);
});
</script>
"""

MACHINES = {"microscope": MICROSCOPE, "centrifuge": CENTRIFUGE, "spectrophotometer": SPECTRO,
            "micropipette": PIPETTE, "autoclave": AUTOCLAVE, "gel": GEL,
            "pcr": PCR, "ecg": ECG, "xray": XRAY}


def machine_page(name, height=HEIGHT):
    body = MACHINES[name].replace("__COMMON__", COMMON_JS)
    fallback = ("<script>setTimeout(()=>{if(!window.__lab3d_ok){const e=document.getElementById('err');"
                "e.style.display='flex';e.style.background='rgba(11,16,34,.92)';"
                "e.textContent='3D could not load (WebGL or internet blocked). Please check your connection and reload the page.';}},6000);</script>")
    name_js = f"<script>window.__SIM={json.dumps(name)}</script>"
    return (HEAD + name_js + body + fallback).replace("__H__", str(height)).replace("__V__", THREE_VERSION).replace("__XV__", EXTRA_VERSION)


def render_machine(name, height=HEIGHT):
    """Show a 3D machine with its tutor. If WebGL or the CDN is blocked, a message is shown instead."""
    st.caption("🧑‍🏫 The tutor (bottom right) guides you step by step. Click 🔊 Voice to hear it, 🎵 Sound for machine sounds.")
    if height == HEIGHT and hasattr(st, "iframe"):  # COST: the page comes from orinnco.com, not this server
        from core.static_lab import sim_url
        url = sim_url(name)
        if url:
            st.iframe(url, height=height + 4)
            return
    page = machine_page(name, height)
    if hasattr(st, "iframe"):
        st.iframe(page, height=height + 4)
    else:
        components.html(page, height=height + 4)


def microscope_3d(k):
    render_machine("microscope")


def centrifuge_3d(k):
    render_machine("centrifuge")


def spectrophotometer_3d(k):
    render_machine("spectrophotometer")


def micropipette_3d(k):
    render_machine("micropipette")


def autoclave_3d(k):
    render_machine("autoclave")


def gel_3d(k):
    render_machine("gel")


def pcr_3d(k):
    render_machine("pcr")


def ecg_3d(k):
    render_machine("ecg")


def xray_3d(k):
    render_machine("xray")


_M = ("🧊 3D Microscope", microscope_3d)
_C = ("🧊 3D Centrifuge", centrifuge_3d)
_S = ("🧊 3D Spectrophotometer", spectrophotometer_3d)
_P = ("🧊 3D Micropipette", micropipette_3d)
_A = ("🧊 3D Autoclave", autoclave_3d)
_G = ("🧊 3D Gel electrophoresis", gel_3d)
_R = ("🧊 3D PCR thermocycler", pcr_3d)
_E = ("🧊 3D ECG machine", ecg_3d)
_X = ("🧊 3D X-ray machine", xray_3d)
TOOLS_3D = [_M, _C, _S, _P, _A, _G, _R, _E, _X]

# The older 2D tool each 3D machine replaces (by function name).
REPLACES = {"microscope_3d": "virtual_microscope", "centrifuge_3d": "virtual_centrifuge",
            "spectrophotometer_3d": "virtual_spectrophotometer", "autoclave_3d": "virtual_autoclave",
            "micropipette_3d": "micropipette", "gel_3d": "gel_electrophoresis"}

LAB3D_BY_FIELD = {
    "MBBS": [_M, _C, _A], "BDS": [_M, _A], "B.Sc Nursing": [_M, _A], "GNM": [_M, _A], "ANM": [_A],
    "BMLT (Medical Lab Technology)": [_M, _C, _S, _P, _A],
    "B.Tech Biotechnology": [_M, _C, _S, _P, _A, _G], "B.Sc Biotechnology": [_M, _C, _S, _P, _A, _G],
    "B.Sc Microbiology": [_M, _C, _S, _P, _A, _G], "B.Sc Biochemistry": [_M, _C, _S, _P, _G],
    "B.Sc Genetics": [_M, _C, _P, _G], "Bioinformatics": [_G], "B.Sc Forensic Science": [_M, _C, _S, _P, _G],
    "B.Sc Life Sciences (Zoology / Botany)": [_M, _P, _G], "B.Sc Agriculture": [_M, _A],
    "B.V.Sc & AH (Veterinary)": [_M, _C, _A], "B.Pharm": [_M, _C, _S, _P, _A], "D.Pharm": [_M, _A],
    "Pharm.D": [_C, _S, _P], "B.Sc Physics / Chemistry / Maths": [_S], "B.Sc Nutrition & Dietetics": [_S],
    "BAMS (Ayurveda)": [_M], "BHMS (Homoeopathy)": [_M],
}


for _f, _t in [
    ("MBBS", [_E, _X]), ("BDS", [_X]), ("B.Sc Nursing", [_E]), ("GNM", [_E]), ("Pharm.D", [_E]),
    ("BPT (Physiotherapy)", [_E]), ("B.Sc Radiology & Imaging", [_X]), ("BMLT (Medical Lab Technology)", [_R]),
    ("B.Tech Biotechnology", [_R]), ("B.Sc Biotechnology", [_R]), ("B.Sc Microbiology", [_R]), ("B.Sc Biochemistry", [_R]),
    ("B.Sc Genetics", [_R]), ("Bioinformatics", [_R]), ("B.Sc Forensic Science", [_R]), ("B.Sc Life Sciences (Zoology / Botany)", [_R]),
    ("B.V.Sc & AH (Veterinary)", [_X]),
]:
    LAB3D_BY_FIELD[_f] = LAB3D_BY_FIELD.get(_f, []) + _t


def tools_for(field_name, *tool_lists):
    """3D machines first, then the other tools, without the 2D versions that a 3D machine replaces."""
    three_d = LAB3D_BY_FIELD.get(field_name, [])
    gone = {REPLACES[f.__name__] for _, f in three_d if f.__name__ in REPLACES}
    rest = [t for lst in tool_lists for t in lst if t[1].__name__ not in gone]
    return three_d + rest
