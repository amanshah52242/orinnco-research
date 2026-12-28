"""3D model + guided procedure for every Laboratory Tools machine (three.js, runs in the browser).

One generic page builds the machine from simple shapes chosen by its "arch" (see core/labdata),
then the tutor walks the student through the procedure. Each step plays an action on the model
(open the door, load the sample, start, read the screen ...). After a test is run in the app,
the page plays the whole procedure and shows the result on the machine's screen.
The 9 hands-on simulations in core/lab3d.py are reused for those machines.
"""
import json

import streamlit as st
import streamlit.components.v1 as components

from core.lab3d import COMMON_JS, EXTRA_VERSION, HEAD, THREE_VERSION
from core.labsound import SOUND_JS, profile_for

BASE_JS = COMMON_JS.split("// ---------- lab bench")[0]

EXTRA_CSS = """
<style>
  #ui{width:250px}
  #ui .set{margin-top:6px;font-size:11.5px;color:#a5b4fc;line-height:1.45}
  #ui .status{margin-top:6px;font-size:12px;color:#fde68a}
  #ui .badge{display:inline-block;margin:2px 4px 0 0;padding:1px 7px;border-radius:999px;background:#13203d;border:1px solid #2b3550;font-size:11px}
  #tutor{max-height:300px}
  #why{margin-top:6px;font-size:11.5px;color:#94a3b8}
</style>
"""

BODY = r"""
<div id="wrap"><div id="ui"><h4 id="mname"></h4><div id="mcat" class="set"></div>
 <div class="row"><button id="next">▶ Do next step</button><button id="auto">⏯ Auto demo</button><button id="reset">↺ Reset</button></div>
 <div id="msg"></div><div id="status" class="status"></div><div id="sets" class="set"></div></div>
 <div id="hint">Drag to rotate · Scroll to zoom · Right-drag to move</div><div id="err"></div></div>
<script type="module">
__COMMON__
const CFG = __CFG__;
const P = {};          // animated parts of the model
const root = new THREE.Group(); scene.add(root);
Object.assign(window.__LAB, {CFG, P, roots: [root]});
const BODYC = CFG.color || 0xe2e8f0;
const dark = mat(0x1f2937, 0.4, 0.5), steel = mat(0xcbd5e1, 0.8, 0.25), blackM = mat(0x0f172a, 0.3, 0.6);
const G = () => new THREE.Group();
function add(p, o, x=0, y=0, z=0) { o.position.set(x, y, z); p.add(o); return o; }
function box(p, w, h, d, m, x, y, z) { return add(p, new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m.isMaterial ? m : mat(m)), x, y, z); }
function cyl(p, rt, rb, h, m, x, y, z, seg=40) { return add(p, new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), m.isMaterial ? m : mat(m)), x, y, z); }
function sph(p, r, m, x, y, z) { return add(p, new THREE.Mesh(new THREE.SphereGeometry(r, 24, 16), m.isMaterial ? m : mat(m)), x, y, z); }
function tor(p, r, t, m, x, y, z) { return add(p, new THREE.Mesh(new THREE.TorusGeometry(r, t, 12, 40), m.isMaterial ? m : mat(m)), x, y, z); }
function lathe(p, pts, m, x=0, y=0, z=0) {
  const g = new THREE.LatheGeometry(pts.map(([r, h]) => new THREE.Vector2(r, h)), 48);
  const mm = m.isMaterial ? m : glassMat(); mm.side = THREE.DoubleSide; return add(p, new THREE.Mesh(g, mm), x, y, z);
}
function pivot(p, x, y, z) { const g = G(); g.position.set(x, y, z); p.add(g); return g; }
function screen(p, w, h, x, y, z, ry=0, col=0x4ade80) { const s = makeScreen(w, h, col); s.position.set(x, y, z); s.rotation.y = ry; p.add(s); P.screen = s; s.userData.draw('', '', ''); return s; }
function lamp(p, x, y, z) { const m = new THREE.MeshStandardMaterial({color: 0x111111, emissive: 0x000000}); sph(p, 0.035, m, x, y, z); P.lamp = m; }
function knobs(p, n, x, y, z, dx=0.14) { for (let k = 0; k < n; k++) { const c = cyl(p, 0.04, 0.04, 0.04, dark, x + k * dx, y, z); c.rotation.x = Math.PI / 2; } }
function glow(m) { P.glow = P.glow || []; P.glow.push(m); return m; }
function sampleObj(o, from) { P.sample = o; o.userData.home = o.position.clone(); o.userData.from = from || new THREE.Vector3(0, 0.8, 0.9); o.visible = false; }
const tube = (p, x, y, z, c=0xfca5a5, h=0.3, r=0.04) => { const g = pivot(p, x, y, z); cyl(g, r, r * 0.8, h, glassMat(0xf0f9ff, 0.6), 0, h / 2, 0); cyl(g, r * 0.85, r * 0.7, h * 0.55, glassMat(c, 0.9), 0, h * 0.3, 0); cyl(g, r * 1.1, r * 1.1, 0.04, mat(0x3b82f6), 0, h + 0.02, 0); return g; };
function beakerAt(p, x, y, z, s=1, liq=0x93c5fd) {
  const g = pivot(p, x, y, z); lathe(g, [[0, 0], [0.18 * s, 0], [0.18 * s, 0.32 * s], [0.2 * s, 0.34 * s]], glassMat(0xe0f2fe, 0.35));
  const l = cyl(g, 0.17 * s, 0.17 * s, 0.18 * s, glassMat(liq, 0.75), 0, 0.1 * s, 0); P.liquid = P.liquid || l; return g;
}
function flaskAt(p, x, y, z, s=1, liq=0xfde68a) {
  const g = pivot(p, x, y, z); lathe(g, [[0, 0], [0.22 * s, 0], [0.24 * s, 0.04 * s], [0.08 * s, 0.34 * s], [0.08 * s, 0.46 * s], [0.095 * s, 0.48 * s]], glassMat(0xe0f2fe, 0.35));
  lathe(g, [[0, 0.01], [0.21 * s, 0.01], [0.2 * s, 0.06 * s], [0.13 * s, 0.16 * s], [0, 0.16 * s]], glassMat(liq, 0.8)); return g;
}
function legs(p, w, d, h, y0=0) { for (const sx of [-1, 1]) for (const sz of [-1, 1]) cyl(p, 0.025, 0.025, h, dark, sx * w / 2, y0 + h / 2, sz * d / 2); }

// ---------- builders: one per arch ----------
const B = {
  cabinet(p, o={}) {
    const w = o.w || 1.3, h = o.h || 1.5, d = o.d || 1.0;
    box(p, w, h, d, BODYC, 0, h / 2, 0); const inner = glow(new THREE.MeshStandardMaterial({color: 0x334155, emissive: 0x000000}));
    box(p, w - 0.12, h - 0.25, 0.02, inner, 0, h / 2, d / 2 - 0.05);
    for (let k = 1; k < (o.shelves || 3); k++) box(p, w - 0.16, 0.02, d - 0.15, steel, 0, k * h / (o.shelves || 3), 0.02);
    P.door = pivot(p, -w / 2, 0, d / 2); P.doorAxis = 'y'; P.doorOpen = -1.9;
    box(P.door, w, h - 0.05, 0.05, o.glass ? glassMat(0xbfdbfe, 0.35) : mat(BODYC), w / 2, h / 2, 0.03);
    box(P.door, 0.04, 0.35, 0.05, steel, w - 0.1, h / 2, 0.08);
    screen(p, 0.42, 0.2, w / 2 - 0.3, h + 0.13, d / 2 - 0.1); box(p, w, 0.3, d * 0.6, mat(0xcbd5e1), 0, h + 0.15, -d * 0.2); lamp(p, w / 2 - 0.08, h + 0.13, d / 2 - 0.08);
    if (o.samples !== false) { const s = G(); for (let k = 0; k < 4; k++) cyl(s, 0.14, 0.14, 0.04, glassMat(0xfef3c7, 0.8), -0.36 + k * 0.24, 0.02, 0); add(p, s, 0, h / 3 + 0.03, 0.1); sampleObj(s, new THREE.Vector3(0, h / 3 + 0.3, 1.4)); }
    if (o.shake) { P.shake = G(); add(p, P.shake, 0, 0.25, 0); box(P.shake, w - 0.25, 0.04, d - 0.3, steel, 0, 0, 0); flaskAt(P.shake, -0.25, 0.02, 0, 0.8); flaskAt(P.shake, 0.25, 0.02, 0, 0.8); }
  },
  fridge(p) { B.cabinet(p, {w: 1.0, h: 2.0, d: 0.9, shelves: 5}); },
  shakerinc(p) { B.cabinet(p, {w: 1.4, h: 1.3, d: 1.1, glass: true, shake: true, shelves: 1, samples: false}); },
  autoclave(p) {
    cyl(p, 0.55, 0.55, 1.2, BODYC, 0, 0.6, 0); cyl(p, 0.5, 0.5, 0.02, mat(0x94a3b8), 0, 1.21, 0);
    P.door = pivot(p, 0, 1.22, -0.55); P.doorAxis = 'x'; P.doorOpen = -1.5; cyl(P.door, 0.56, 0.56, 0.12, steel, 0, 0.06, 0.55);
    const gauge = cyl(P.door, 0.12, 0.12, 0.05, mat(0xf8fafc), 0, 0.15, 0.55); P.gauge = gauge;
    cyl(P.door, 0.03, 0.03, 0.3, steel, 0.25, 0.25, 0.55); screen(p, 0.3, 0.16, 0, 0.9, 0.56); lamp(p, 0.25, 0.9, 0.53);
    const basket = G(); cyl(basket, 0.4, 0.4, 0.5, mat(0x94a3b8, 0.8, 0.3), 0, 0.25, 0); add(p, basket, 0, 0.6, 0); sampleObj(basket, new THREE.Vector3(0, 1.8, 0));
    P.steam = makeParticles(30, 0xffffff, 0.05); add(p, P.steam, 0, 1.4, 0);
  },
  furnace(p) { B.cabinet(p, {w: 0.9, h: 0.7, d: 0.8, shelves: 1}); P.glow.forEach(g => g.color.set(0x7c2d12)); },
  glovebox(p) {
    box(p, 2.0, 0.9, 0.9, mat(0x94a3b8), 0, 0.45, 0); const g = box(p, 2.0, 0.9, 0.9, glassMat(0xbfdbfe, 0.3), 0, 1.35, 0);
    for (const x of [-0.45, 0.45]) { tor(p, 0.13, 0.03, blackM, x, 1.25, 0.46); const gl = cyl(p, 0.11, 0.08, 0.5, mat(0x111827), x, 1.25, 0.2); gl.rotation.x = Math.PI / 2; }
    box(p, 0.5, 0.5, 0.6, steel, 1.25, 1.1, 0); screen(p, 0.36, 0.18, 0.7, 1.95, 0.46); lamp(p, 0.95, 1.95, 0.46);
    const s = G(); cyl(s, 0.13, 0.13, 0.04, glassMat(0xfef3c7, 0.8), 0, 0.02, 0); add(p, s, 0, 0.92, 0); sampleObj(s, new THREE.Vector3(1.25, 1.4, 0));
  },
  hood(p) {
    box(p, 1.8, 0.8, 0.9, mat(0x94a3b8), 0, 0.4, 0); box(p, 1.8, 1.2, 0.08, mat(BODYC), 0, 1.4, -0.42); box(p, 0.08, 1.2, 0.9, mat(BODYC), -0.86, 1.4, 0); box(p, 0.08, 1.2, 0.9, mat(BODYC), 0.86, 1.4, 0);
    box(p, 1.8, 0.35, 0.9, mat(BODYC), 0, 2.15, 0); box(p, 1.7, 0.02, 0.8, mat(0xe5e7eb), 0, 0.81, 0);
    P.door = pivot(p, 0, 0.9, 0.44); P.doorAxis = 'slide'; P.doorOpen = 0.45; box(P.door, 1.64, 0.7, 0.03, glassMat(0xbfdbfe, 0.3), 0, 0.35, 0);
    const uv = glow(new THREE.MeshStandardMaterial({color: 0x312e81, emissive: 0x000000})); box(p, 1.4, 0.04, 0.05, uv, 0, 1.95, -0.2);
    screen(p, 0.4, 0.18, 0.5, 2.15, 0.46); lamp(p, 0.8, 2.15, 0.46); P.flow = makeParticles(40, 0x93c5fd, 0.018); add(p, P.flow, 0, 1.2, 0);
    const s = G(); beakerAt(s, -0.2, 0, 0, 0.8); flaskAt(s, 0.25, 0, 0, 0.7); add(p, s, 0, 0.82, 0); sampleObj(s, new THREE.Vector3(0, 0.82, 1.2));
  },
  bench(p, o={}) {
    const w = o.w || 1.3, h = o.h || 0.6, d = o.d || 0.9;
    box(p, w, h, d, BODYC, 0, h / 2, 0); const sl = box(p, w * 0.98, 0.08, d * 0.5, mat(0x94a3b8), 0, h - 0.02, -d * 0.2); sl.rotation.x = -0.2;
    screen(p, 0.5, 0.26, -w / 2 + 0.36, h * 0.6, d / 2 + 0.002); knobs(p, 3, 0.05, h * 0.55, d / 2 + 0.02); lamp(p, w / 2 - 0.1, h * 0.8, d / 2 + 0.01);
    P.door = pivot(p, 0.15, h, -0.05); P.doorAxis = 'x'; P.doorOpen = -1.3; box(P.door, 0.5, 0.05, 0.4, mat(0x64748b), 0.15, 0.025, 0.2);
    const s = tube(G(), 0, 0, 0); add(p, s, 0.3, h - 0.2, 0.15); s.scale.setScalar(0.8); sampleObj(s, new THREE.Vector3(0.3, h + 0.6, 0.6));
  },
  analyzer(p) {
    box(p, 2.0, 0.9, 1.0, BODYC, 0, 0.45, 0); const lid = box(p, 1.95, 0.1, 0.95, glassMat(0xbfdbfe, 0.4), 0, 0.95, 0);
    P.spin = G(); add(p, P.spin, -0.5, 0.92, 0.05); cyl(P.spin, 0.32, 0.32, 0.05, mat(0x64748b), 0, 0, 0);
    for (let k = 0; k < 16; k++) { const a = k / 16 * Math.PI * 2; tube(P.spin, Math.cos(a) * 0.25, 0.02, Math.sin(a) * 0.25, k % 3 ? 0xfde68a : 0xfca5a5, 0.18, 0.025); }
    const arm = box(p, 0.06, 0.06, 0.6, steel, 0.2, 1.15, 0); P.shake = arm; box(p, 0.45, 0.6, 0.6, mat(0xcbd5e1), 1.3, 0.3, 0.1);
    screen(p, 0.42, 0.3, 1.3, 0.75, 0.42, 0, 0x38bdf8); lamp(p, 0.9, 0.8, 0.51);
    const s = G(); tube(s, 0, 0, 0, 0xfde68a, 0.22, 0.03); add(p, s, 0.45, 0.92, 0.25); sampleObj(s, new THREE.Vector3(0.45, 1.6, 0.8));
  },
  spectro(p) {
    box(p, 1.4, 0.45, 0.85, BODYC, 0, 0.225, 0); box(p, 0.5, 0.12, 0.4, mat(0x94a3b8), 0.2, 0.5, -0.05);
    P.door = pivot(p, 0.2, 0.56, -0.25); P.doorAxis = 'x'; P.doorOpen = -1.3; box(P.door, 0.5, 0.05, 0.4, mat(0x334155), 0, 0.02, 0.2);
    screen(p, 0.42, 0.24, -0.38, 0.3, 0.43); knobs(p, 4, 0.05, 0.12, 0.43, 0.12); lamp(p, 0.6, 0.38, 0.43);
    const beam = glow(new THREE.MeshStandardMaterial({color: 0x7c3aed, emissive: 0x000000, transparent: true, opacity: 0.5}));
    const b = cyl(p, 0.015, 0.015, 0.5, beam, 0.2, 0.5, -0.05); b.rotation.z = Math.PI / 2;
    const c = G(); box(c, 0.1, 0.32, 0.1, glassMat(0xe0f2fe, 0.5), 0, 0.16, 0); box(c, 0.085, 0.22, 0.085, glassMat(0xa78bfa, 0.8), 0, 0.12, 0); add(p, c, 0.2, 0.45, -0.05); sampleObj(c, new THREE.Vector3(0.2, 1.1, 0.4));
  },
  colorimeter(p) { B.spectro(p); root.scale.setScalar(0.85); },
  nanodrop(p) {
    box(p, 0.5, 0.35, 0.6, BODYC, 0, 0.175, 0); cyl(p, 0.03, 0.03, 0.04, steel, 0, 0.37, 0.1);
    P.door = pivot(p, 0, 0.36, -0.2); P.doorAxis = 'x'; P.doorOpen = -1.4; box(P.door, 0.12, 0.08, 0.36, mat(0x64748b), 0, 0.05, 0.2);
    screen(p, 0.6, 0.38, 0.75, 0.4, 0.2, -0.4, 0x38bdf8); box(p, 0.7, 0.45, 0.04, blackM, 0.75, 0.4, 0.17).rotation.y = -0.4; box(p, 0.06, 0.2, 0.06, dark, 0.75, 0.1, 0.1);
    lamp(p, 0.18, 0.3, 0.3); const d = sph(G(), 0.018, glassMat(0x93c5fd, 0.9), 0, 0, 0); const g = G(); g.add(d); add(p, g, 0, 0.4, 0.1); sampleObj(g, new THREE.Vector3(0, 0.9, 0.3));
  },
  reader(p) {
    box(p, 1.1, 0.45, 0.9, BODYC, 0, 0.225, 0); screen(p, 0.36, 0.2, -0.3, 0.3, 0.452); lamp(p, 0.4, 0.35, 0.452);
    P.door = pivot(p, 0.15, 0.18, 0.45); P.doorAxis = 'drawer'; P.doorOpen = 0.45;
    const tray = box(P.door, 0.5, 0.03, 0.36, mat(0x334155), 0, 0, 0.0); const plate = G(); box(plate, 0.46, 0.06, 0.32, glassMat(0xf8fafc, 0.8), 0, 0.03, 0);
    for (let r = 0; r < 4; r++) for (let c = 0; c < 6; c++) cyl(plate, 0.02, 0.02, 0.02, glassMat([0xfde68a, 0xfbbf24, 0xf59e0b, 0xd97706][(r + c) % 4], 0.9), -0.18 + c * 0.072, 0.065, -0.11 + r * 0.072);
    add(P.door, plate, 0, 0.02, 0); sampleObj(plate, new THREE.Vector3(0, 0.6, 0.6));
  },
  extractor(p) { B.cabinet(p, {w: 1.0, h: 0.9, d: 0.8, glass: true, shelves: 1}); },
  sequencer(p) { B.cabinet(p, {w: 1.1, h: 1.6, d: 0.9, glass: false, shelves: 2}); },
  massspec(p) {
    box(p, 1.8, 1.0, 0.9, BODYC, 0, 0.5, 0); cyl(p, 0.18, 0.18, 0.5, steel, -0.6, 1.2, 0); box(p, 0.5, 0.35, 0.4, mat(0x94a3b8), 0.6, 1.17, 0);
    screen(p, 0.5, 0.28, 0.2, 0.7, 0.452, 0, 0x38bdf8); lamp(p, 0.75, 0.75, 0.452); const plasma = glow(new THREE.MeshStandardMaterial({color: 0x312e81, emissive: 0x000000}));
    sph(p, 0.08, plasma, -0.6, 1.0, 0.25); B._vial(p, -0.6, 1.0, 0.5);
  },
  _vial(p, x, y, z) { const v = G(); cyl(v, 0.035, 0.035, 0.12, glassMat(0xf0f9ff, 0.6), 0, 0.06, 0); cyl(v, 0.038, 0.038, 0.03, mat(0x2563eb), 0, 0.13, 0); add(p, v, x, y, z); sampleObj(v, new THREE.Vector3(x, y + 0.6, z + 0.4)); },
  lcstack(p) {
    const cols = [0xe5e7eb, 0xd1d5db, 0xe5e7eb, 0xcbd5e1, 0xe5e7eb]; for (let k = 0; k < 5; k++) box(p, 0.9, 0.28, 0.8, mat(cols[k]), 0, 0.14 + k * 0.3, 0);
    for (let k = 0; k < 4; k++) { cyl(p, 0.08, 0.08, 0.3, glassMat([0x93c5fd, 0xfde68a, 0xe0f2fe, 0xbbf7d0][k], 0.6), -0.3 + k * 0.2, 1.65, 0); }
    screen(p, 0.3, 0.14, -0.2, 0.75, 0.402); lamp(p, 0.35, 1.05, 0.402); screen(p, 0.6, 0.38, 1.1, 0.7, 0.1, -0.3, 0x38bdf8);
    const col = cyl(p, 0.025, 0.025, 0.4, steel, 0.25, 0.45, 0.42); col.rotation.z = Math.PI / 2; glow(col.material);
    P.door = pivot(p, -0.45, 0.6, 0.4); P.doorAxis = 'y'; P.doorOpen = -1.6; box(P.door, 0.9, 0.26, 0.02, mat(0xcbd5e1), 0.45, 0, 0.01);
    B._vial(p, -0.2, 0.62, 0.15); P.drops = makeParticles(10, 0x60a5fa, 0.015); add(p, P.drops, 0, 1.4, 0);
  },
  gc(p) {
    box(p, 1.2, 0.9, 0.8, BODYC, 0, 0.45, 0); box(p, 0.4, 0.15, 0.4, mat(0x94a3b8), -0.3, 0.97, 0); cyl(p, 0.03, 0.03, 0.2, steel, -0.3, 1.15, 0);
    P.door = pivot(p, -0.55, 0.45, 0.4); P.doorAxis = 'y'; P.doorOpen = -1.6; box(P.door, 0.75, 0.65, 0.04, mat(0xd1d5db), 0.375, 0, 0.02);
    const oven = glow(new THREE.MeshStandardMaterial({color: 0x475569, emissive: 0x000000})); box(p, 0.7, 0.6, 0.02, oven, -0.17, 0.45, 0.38); tor(p, 0.2, 0.01, steel, -0.17, 0.45, 0.3);
    screen(p, 0.3, 0.16, 0.4, 0.65, 0.402); lamp(p, 0.4, 0.4, 0.402); cyl(p, 0.1, 0.1, 1.0, mat(0x166534), 1.0, 0.5, -0.2); B._vial(p, -0.3, 1.04, 0.15);
  },
  cycler(p) {
    box(p, 0.9, 0.45, 0.8, BODYC, 0, 0.225, 0); const blk = glow(new THREE.MeshStandardMaterial({color: 0x94a3b8, metalness: 0.7, roughness: 0.3, emissive: 0x000000}));
    box(p, 0.55, 0.06, 0.45, blk, 0, 0.47, -0.05); P.door = pivot(p, 0, 0.5, -0.38); P.doorAxis = 'x'; P.doorOpen = -1.6; box(P.door, 0.85, 0.16, 0.75, mat(0xcbd5e1), 0, 0.08, 0.37);
    screen(p, 0.36, 0.2, 0.15, 0.25, 0.402, 0, 0x38bdf8); lamp(p, -0.3, 0.3, 0.402);
    const s = G(); for (let k = 0; k < 8; k++) tube(s, -0.21 + k * 0.06, 0, 0, 0xfde68a, 0.1, 0.018); add(p, s, 0, 0.5, -0.05); sampleObj(s, new THREE.Vector3(0, 1.1, 0.4));
  },
  geltank(p, vertical=false) {
    box(p, 1.2, 0.04, 0.6, glassMat(0xbfdbfe, 0.5), 0, 0.02, 0); for (const z of [-0.3, 0.3]) box(p, 1.2, 0.25, 0.02, glassMat(0xbfdbfe, 0.35), 0, 0.14, z);
    for (const x of [-0.6, 0.6]) box(p, 0.02, 0.25, 0.6, glassMat(0xbfdbfe, 0.35), x, 0.14, 0);
    box(p, 1.16, 0.18, 0.56, glassMat(0x93c5fd, 0.25), 0, 0.11, 0); box(p, 0.6, 0.04, 0.4, glassMat(0xe0f2fe, 0.8), 0, 0.12, 0);
    P.door = pivot(p, 0, 0.28, -0.31); P.doorAxis = 'x'; P.doorOpen = -1.5; box(P.door, 1.22, 0.03, 0.62, glassMat(0xfde68a, 0.4), 0, 0.015, 0.31);
    cyl(P.door, 0.03, 0.03, 0.06, mat(0xdc2626), 0.55, 0.05, 0.31); cyl(P.door, 0.03, 0.03, 0.06, blackM, -0.55, 0.05, 0.31);
    box(p, 0.7, 0.25, 0.45, mat(0xe2e8f0), 0, 0.12, 0.85); screen(p, 0.3, 0.14, 0, 0.18, 1.08); lamp(p, 0.25, 0.18, 1.08);
    P.bands = G(); add(p, P.bands, 0, 0.145, 0); for (let l = 0; l < 6; l++) for (let b = 0; b < 3; b++) { const m = box(P.bands, 0.04, 0.005, 0.06, new THREE.MeshBasicMaterial({color: 0x7c3aed}), -0.25 + b * 0.1, 0, -0.15 + l * 0.06); }
    P.bands.userData.x0 = -0.25; P.bands.visible = false; P.bubbles = makeParticles(20, 0xffffff, 0.01); add(p, P.bubbles, 0, 0.15, 0);
  },
  vgel(p) {
    box(p, 0.6, 0.05, 0.4, glassMat(0xbfdbfe, 0.5), 0, 0.025, 0); box(p, 0.55, 0.45, 0.35, glassMat(0xbfdbfe, 0.3), 0, 0.25, 0); box(p, 0.4, 0.35, 0.03, glassMat(0xe0f2fe, 0.8), 0, 0.27, 0);
    P.door = pivot(p, 0, 0.48, 0); P.doorAxis = 'lift'; P.doorOpen = 0.4; box(P.door, 0.58, 0.05, 0.38, mat(0xfde68a), 0, 0.025, 0); cyl(P.door, 0.02, 0.02, 0.05, mat(0xdc2626), 0.2, 0.07, 0);
    box(p, 0.6, 0.25, 0.45, mat(0xe2e8f0), 0.8, 0.125, 0.1); screen(p, 0.3, 0.14, 0.8, 0.17, 0.33); lamp(p, 1.0, 0.17, 0.33);
    P.bands = G(); add(p, P.bands, 0, 0.4, 0.02); for (let l = 0; l < 5; l++) for (let b = 0; b < 3; b++) box(P.bands, 0.05, 0.008, 0.005, new THREE.MeshBasicMaterial({color: 0x1d4ed8}), -0.14 + l * 0.07, -b * 0.05, 0);
    P.bands.visible = false; P.bandsY = true; P.bubbles = makeParticles(15, 0xffffff, 0.008); add(p, P.bubbles, 0, 0.1, 0);
  },
  illum(p) { box(p, 0.9, 0.2, 0.6, mat(0x1f2937), 0, 0.1, 0); const g = glow(new THREE.MeshStandardMaterial({color: 0x1e1b4b, emissive: 0x000000})); box(p, 0.7, 0.01, 0.45, g, 0, 0.205, 0);
    P.door = pivot(p, 0, 0.21, -0.3); P.doorAxis = 'x'; P.doorOpen = -1.4; box(P.door, 0.9, 0.02, 0.6, glassMat(0xf97316, 0.35), 0, 0.01, 0.3); lamp(p, 0.38, 0.12, 0.3); screen(p, 0.2, 0.08, -0.25, 0.12, 0.302);
    const gel = G(); box(gel, 0.4, 0.02, 0.3, glassMat(0xe0f2fe, 0.7), 0, 0, 0); for (let k = 0; k < 4; k++) box(gel, 0.05, 0.022, 0.008, new THREE.MeshBasicMaterial({color: 0xf97316}), -0.12 + k * 0.08, 0, 0.05 - k * 0.02); add(p, gel, 0, 0.22, 0); sampleObj(gel, new THREE.Vector3(0, 0.7, 0.5)); },
  geldoc(p) { B.cabinet(p, {w: 0.9, h: 0.9, d: 0.7, shelves: 1, samples: false}); cyl(root, 0.08, 0.08, 0.2, blackM, 0, 1.15, 0); B.illum(pivot(root, 0, 0.02, 0)); P.sample.scale.setScalar(0.8); },
  balance(p) {
    const big = CFG.d >= 0.01; box(p, 0.7, 0.18, 0.9, BODYC, 0, 0.09, 0); cyl(p, big ? 0.24 : 0.12, big ? 0.24 : 0.12, 0.02, steel, 0, big ? 0.2 : 0.22, -0.05);
    if (!big) { box(p, 0.66, 0.55, 0.6, glassMat(0xe0f2fe, 0.25), 0, 0.46, -0.1); P.door = pivot(p, 0.33, 0.2, 0.2); P.doorAxis = 'slide'; P.doorOpen = 0.45; box(P.door, 0.02, 0.52, 0.58, glassMat(0xbfdbfe, 0.3), 0, 0.26, -0.3); }
    screen(p, 0.36, 0.12, 0, 0.1, 0.452); lamp(p, 0.28, 0.1, 0.452);
    const boat = G(); box(boat, 0.16, 0.02, 0.16, mat(0xf8fafc), 0, 0, 0); cyl(boat, 0.05, 0.07, 0.04, mat(0xf1f5f9), 0, 0.03, 0); add(p, boat, 0, big ? 0.22 : 0.24, -0.05); sampleObj(boat, new THREE.Vector3(0, 0.7, 0.6));
  },
  moisture(p) { CFG.d = 0.001; B.balance(p); P.door = pivot(p, 0, 0.2, -0.3); P.doorAxis = 'x'; P.doorOpen = -1.4; box(P.door, 0.68, 0.18, 0.6, mat(BODYC), 0, 0.1, 0.25);
    const h = glow(new THREE.MeshStandardMaterial({color: 0x7f1d1d, emissive: 0x000000})); box(P.door, 0.4, 0.01, 0.3, h, 0, 0.0, 0.25); },
  stirrer(p, heat=false) {
    box(p, 0.6, 0.15, 0.7, BODYC, 0, 0.075, 0); const top = heat ? glow(new THREE.MeshStandardMaterial({color: 0x9ca3af, emissive: 0x000000})) : mat(0xf8fafc);
    box(p, 0.5, 0.02, 0.5, top, 0, 0.16, -0.05); knobs(p, 2, -0.12, 0.08, 0.36, 0.24); lamp(p, 0, 0.1, 0.355); screen(p, 0.16, 0.07, 0, 0.05, 0.352);
    const b = beakerAt(G(), 0, 0, 0); add(p, b, 0, 0.17, -0.05); P.spin = G(); add(b, P.spin, 0, 0.03, 0); box(P.spin, 0.12, 0.02, 0.025, mat(0xf8fafc), 0, 0, 0); sampleObj(b, new THREE.Vector3(0, 0.8, 0.5));
    P.bubbles = makeParticles(12, 0xffffff, 0.015); add(b, P.bubbles, 0, 0.05, 0);
  },
  hotplate(p) { B.stirrer(p, true); },
  mantle(p) {
    lathe(p, [[0, 0], [0.32, 0], [0.34, 0.25], [0.3, 0.3], [0.22, 0.3]], mat(0x57534e)); glow(p.children[p.children.length - 1].material);
    box(p, 0.3, 0.12, 0.2, mat(0x334155), 0.45, 0.06, 0.2); lamp(p, 0.45, 0.1, 0.305); screen(p, 0.14, 0.06, 0.45, 0.06, 0.302);
    const f = G(); sph(f, 0.26, glassMat(0xe0f2fe, 0.35), 0, 0.26, 0); sph(f, 0.2, glassMat(0xfde68a, 0.7), 0, 0.22, 0); cyl(f, 0.05, 0.05, 0.4, glassMat(0xe0f2fe, 0.4), 0, 0.65, 0);
    cyl(f, 0.07, 0.07, 0.6, glassMat(0xbfdbfe, 0.35), 0, 1.1, 0); add(p, f, 0, 0.05, 0); sampleObj(f, new THREE.Vector3(0, 0.9, 0.6)); P.bubbles = makeParticles(15, 0xffffff, 0.02); add(f, P.bubbles, 0, 0.2, 0);
  },
  vortex(p) {
    cyl(p, 0.22, 0.26, 0.3, BODYC, 0, 0.15, 0); P.shake = G(); add(p, P.shake, 0, 0.32, 0); cyl(P.shake, 0.08, 0.06, 0.05, mat(0x111827), 0, 0, 0); lamp(p, 0, 0.15, 0.25);
    const t = tube(G(), 0, 0, 0, 0x93c5fd, 0.4, 0.06); add(P.shake, t, 0, 0.02, 0); t.rotation.z = 0.15; sampleObj(t, new THREE.Vector3(0, 0.9, 0.4)); knobs(p, 1, 0, 0.1, 0.25);
  },
  shaker(p) {
    box(p, 1.0, 0.25, 0.8, BODYC, 0, 0.125, 0); P.shake = G(); add(p, P.shake, 0, 0.27, 0); box(P.shake, 0.95, 0.03, 0.75, steel, 0, 0, 0);
    const fl = G(); flaskAt(fl, -0.25, 0, 0, 0.8); flaskAt(fl, 0.25, 0, 0, 0.8); add(P.shake, fl, 0, 0.015, 0); sampleObj(fl, new THREE.Vector3(0, 0.9, 0.6)); screen(p, 0.3, 0.12, -0.2, 0.12, 0.402); lamp(p, 0.3, 0.12, 0.402);
  },
  waterbath(p) {
    box(p, 1.1, 0.4, 0.7, BODYC, 0, 0.2, 0); box(p, 0.98, 0.04, 0.6, glassMat(0x60a5fa, 0.6), 0, 0.36, 0); P.liquid = p.children[p.children.length - 1];
    P.door = pivot(p, 0, 0.41, -0.35); P.doorAxis = 'x'; P.doorOpen = -1.7; const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, 1.1, 24, 1, true, 0, Math.PI), glassMat(0xbfdbfe, 0.35)); lid.rotation.z = Math.PI / 2; add(P.door, lid, 0, 0, 0.35);
    screen(p, 0.3, 0.12, -0.25, 0.2, 0.352); lamp(p, 0.3, 0.2, 0.352); knobs(p, 2, 0.05, 0.2, 0.36);
    const rack = G(); for (let k = 0; k < 6; k++) tube(rack, -0.3 + k * 0.12, 0, 0, 0xfca5a5, 0.25, 0.035); add(p, rack, 0, 0.3, 0); sampleObj(rack, new THREE.Vector3(0, 0.9, 0.5));
    P.steam = makeParticles(20, 0xffffff, 0.03); add(p, P.steam, 0, 0.42, 0);
  },
  desiccator(p) {
    lathe(p, [[0, 0], [0.3, 0], [0.34, 0.1], [0.38, 0.4], [0.4, 0.42]], glassMat(0xe0f2fe, 0.3)); cyl(p, 0.3, 0.3, 0.08, mat(0x3b82f6), 0, 0.06, 0); cyl(p, 0.36, 0.36, 0.01, mat(0xf8fafc), 0, 0.2, 0);
    P.door = pivot(p, 0, 0.42, 0); P.doorAxis = 'lift'; P.doorOpen = 0.4; lathe(P.door, [[0.42, 0], [0.38, 0.12], [0.06, 0.25], [0.06, 0.32], [0, 0.32]], glassMat(0xe0f2fe, 0.3));
    const c = G(); lathe(c, [[0, 0], [0.08, 0], [0.11, 0.12]], mat(0xf8fafc)); add(p, c, 0, 0.21, 0); sampleObj(c, new THREE.Vector3(0.6, 0.6, 0.3)); P.silica = p.children[1].material;
  },
  anjar(p) { B.desiccator(p); P.silica.color.set(0x94a3b8); box(root, 0.1, 0.06, 0.12, mat(0xdc2626), 0.25, 0.3, 0.2); },
  burner(p) {
    cyl(p, 0.18, 0.2, 0.04, dark, 0, 0.02, 0); cyl(p, 0.035, 0.035, 0.45, steel, 0, 0.27, 0); P.spin = cyl(p, 0.045, 0.045, 0.06, mat(0xd97706, 0.7, 0.3), 0, 0.1, 0);
    const tub = cyl(p, 0.02, 0.02, 0.5, mat(0xdc2626), 0.25, 0.06, 0); tub.rotation.z = Math.PI / 2;
    P.flame = G(); add(p, P.flame, 0, 0.5, 0); const outer = new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.32, 16, 1, true), new THREE.MeshBasicMaterial({color: 0x60a5fa, transparent: true, opacity: 0.45}));
    const inner = new THREE.Mesh(new THREE.ConeGeometry(0.03, 0.14, 16), new THREE.MeshBasicMaterial({color: 0x1d4ed8, transparent: true, opacity: 0.8})); outer.position.y = 0.16; inner.position.y = 0.07; P.flame.add(outer, inner); P.flame.visible = false;
    const loop = G(); cyl(loop, 0.012, 0.012, 0.4, mat(0x1f2937), 0, 0, 0); const w = cyl(loop, 0.003, 0.003, 0.15, mat(0x94a3b8, 0.9, 0.2), 0, 0.27, 0); tor(loop, 0.015, 0.003, mat(0x94a3b8, 0.9), 0, 0.36, 0); P.hot = w.material;
    loop.rotation.z = 1.2; add(p, loop, -0.18, 0.62, 0); sampleObj(loop, new THREE.Vector3(-0.6, 0.8, 0.3));
  },
  pump(p) { box(p, 0.7, 0.35, 0.35, mat(0x334155), 0, 0.2, 0); P.spin = cyl(p, 0.15, 0.15, 0.1, mat(0x64748b), 0.4, 0.2, 0); P.spin.rotation.z = Math.PI / 2; box(p, 0.8, 0.04, 0.4, dark, 0, 0.02, 0);
    flaskAt(p, -0.8, 0, 0, 1.1); const t = cyl(p, 0.02, 0.02, 0.6, mat(0xfde68a), -0.45, 0.5, 0); t.rotation.z = Math.PI / 2; lamp(p, -0.25, 0.3, 0.18); screen(p, 0.16, 0.07, -0.05, 0.3, 0.178); sampleObj(flaskAt(p, -1.25, 0, 0, 0.8), new THREE.Vector3(-1.25, 0.8, 0.4)); },
  meter(p) {
    box(p, 0.5, 0.15, 0.45, BODYC, 0, 0.075, 0); const sc = box(p, 0.46, 0.2, 0.05, mat(BODYC), 0, 0.22, -0.18); sc.rotation.x = -0.3;
    screen(p, 0.34, 0.15, 0, 0.23, -0.15, 0, 0x38bdf8); P.screen.rotation.x = -0.3; lamp(p, 0.18, 0.1, 0.226); knobs(p, 3, -0.14, 0.1, 0.226, 0.1);
    const arm = cyl(p, 0.012, 0.012, 0.7, steel, 0.45, 0.35, -0.1); P.probe = pivot(p, 0.45, 0.55, 0.05); cyl(P.probe, 0.02, 0.02, 0.28, glassMat(0xe0f2fe, 0.6), 0, -0.14, 0); sph(P.probe, 0.025, glassMat(0x93c5fd, 0.8), 0, -0.29, 0);
    const b = beakerAt(G(), 0, 0, 0, 0.7); add(p, b, 0.45, 0, 0.05); sampleObj(b, new THREE.Vector3(0.45, 0.6, 0.6));
  },
  handheld(p) { box(p, 0.16, 0.05, 0.36, BODYC, 0, 0.025, 0); screen(p, 0.12, 0.1, 0, 0.052, 0.06, 0, 0x38bdf8); P.screen.rotation.x = -Math.PI / 2; lamp(p, 0, 0.055, -0.08);
    P.door = pivot(p, 0, 0.05, -0.18); P.doorAxis = 'x'; P.doorOpen = -1.0; box(P.door, 0.14, 0.015, 0.1, glassMat(0x60a5fa, 0.6), 0, 0.01, 0.05);
    const d = G(); sph(d, 0.015, glassMat(0xf87171, 0.9), 0, 0, 0); add(p, d, 0, 0.065, -0.14); sampleObj(d, new THREE.Vector3(0, 0.4, -0.2)); },
  still(p) { box(p, 0.7, 0.6, 0.4, BODYC, 0, 0.3, 0); const c = cyl(p, 0.06, 0.06, 0.9, glassMat(0xbfdbfe, 0.4), 0.5, 0.75, 0); c.rotation.z = 0.6; glow(new THREE.MeshStandardMaterial());
    sph(p, 0.18, glassMat(0xe0f2fe, 0.4), -0.1, 0.78, 0); screen(p, 0.2, 0.08, -0.15, 0.35, 0.202); lamp(p, 0.15, 0.35, 0.202);
    const b = G(); lathe(b, [[0, 0], [0.12, 0], [0.12, 0.4], [0.05, 0.48]], glassMat(0xe0f2fe, 0.4)); P.liquid = cyl(b, 0.11, 0.11, 0.05, glassMat(0x93c5fd, 0.8), 0, 0.03, 0); add(p, b, 0.95, 0, 0); sampleObj(b, new THREE.Vector3(0.95, 0.5, 0.5));
    P.drops = makeParticles(8, 0x60a5fa, 0.015); add(p, P.drops, 0.9, 0.55, 0); P.steam = makeParticles(12, 0xffffff, 0.03); add(p, P.steam, -0.1, 0.9, 0); },
  column(p) { box(p, 0.5, 0.05, 0.4, dark, 0, 0.025, 0); for (const x of [-0.12, 0.12]) cyl(p, 0.09, 0.09, 0.9, glassMat(0xbfdbfe, 0.6), x, 0.5, 0); cyl(p, 0.07, 0.07, 0.8, mat(0xfde68a), -0.12, 0.5, 0); cyl(p, 0.07, 0.07, 0.8, mat(0xc4b5fd), 0.12, 0.5, 0);
    box(p, 0.3, 0.2, 0.15, mat(BODYC), 0, 1.05, 0.05); screen(p, 0.2, 0.1, 0, 1.05, 0.13, 0, 0x38bdf8); lamp(p, 0.12, 1.12, 0.13); P.drops = makeParticles(8, 0x60a5fa, 0.012); add(p, P.drops, 0.35, 0.2, 0);
    sampleObj(beakerAt(p, 0.45, 0.05, 0, 0.7), new THREE.Vector3(0.45, 0.6, 0.5)); },
  microscope(p, o={}) {
    box(p, 0.5, 0.06, 0.6, mat(BODYC), 0, 0.03, 0); const arm = box(p, 0.12, 0.8, 0.14, mat(BODYC), 0, 0.45, -0.22); arm.rotation.x = 0.12;
    box(p, 0.42, 0.03, 0.36, blackM, 0, 0.42, 0.02); const lightM = glow(new THREE.MeshStandardMaterial({color: 0xfef9c3, emissive: 0x000000})); cyl(p, 0.05, 0.05, 0.02, lightM, 0, 0.09, 0.02);
    cyl(p, 0.06, 0.05, 0.12, dark, 0, 0.34, 0.02); const head = box(p, 0.16, 0.14, 0.22, mat(BODYC), 0, 0.82, -0.05);
    for (const x of [-0.05, 0.05]) { const e = cyl(p, 0.025, 0.025, 0.2, dark, x, 0.98, 0.05); e.rotation.x = -0.6; }
    P.spin = pivot(p, 0, 0.72, 0.02); for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2; const ob = cyl(P.spin, 0.022, 0.016, 0.14 + k * 0.02, steel, Math.cos(a) * 0.06, -0.1, Math.sin(a) * 0.06); }
    cyl(P.spin, 0.09, 0.09, 0.03, dark, 0, 0, 0); P.spinSlow = true; for (const x of [-0.09, 0.09]) { const k = cyl(p, 0.06, 0.06, 0.03, dark, x, 0.3, -0.2); k.rotation.z = Math.PI / 2; }
    const slide = G(); box(slide, 0.26, 0.006, 0.09, glassMat(0xe0f2fe, 0.6), 0, 0, 0); box(slide, 0.05, 0.007, 0.05, mat(0xa78bfa), 0, 0.001, 0); add(p, slide, 0, 0.44, 0.02); sampleObj(slide, new THREE.Vector3(0.4, 0.7, 0.5));
    if (o.box) { box(p, 0.7, 0.6, 0.6, mat(0xe2e8f0), 0.85, 0.3, -0.1); screen(p, 0.5, 0.3, 0.85, 0.35, 0.202, 0, 0x38bdf8); }
    else if (o.cam) screen(p, 0.5, 0.32, 0.7, 0.6, 0.1, -0.4, 0x38bdf8); else lamp(p, 0.2, 0.05, 0.3);
  },
  confocal(p) { B.microscope(p, {box: true}); },
  digital(p) { B.microscope(p, {cam: true}); },
  stereo(p) { box(p, 0.5, 0.06, 0.5, mat(BODYC), 0, 0.03, 0); cyl(p, 0.03, 0.03, 0.8, steel, 0, 0.4, -0.2); box(p, 0.16, 0.18, 0.2, mat(BODYC), 0, 0.6, -0.05);
    for (const x of [-0.05, 0.05]) { const e = cyl(p, 0.025, 0.025, 0.2, dark, x, 0.76, 0.05); e.rotation.x = -0.6; } P.spin = pivot(p, 0, 0.5, -0.05); cyl(P.spin, 0.07, 0.07, 0.1, dark, 0, 0, 0); P.spinSlow = true;
    const lightM = glow(new THREE.MeshStandardMaterial({color: 0xfef9c3, emissive: 0x000000})); cyl(p, 0.12, 0.12, 0.01, lightM, 0, 0.065, 0.02); lamp(p, 0.2, 0.05, 0.25);
    const s = G(); cyl(s, 0.1, 0.1, 0.02, glassMat(0xfef3c7, 0.8), 0, 0, 0); add(p, s, 0, 0.08, 0.02); sampleObj(s, new THREE.Vector3(0.4, 0.5, 0.5)); },
  inverted(p) { box(p, 0.6, 0.25, 0.6, mat(BODYC), 0, 0.125, 0); box(p, 0.5, 0.03, 0.4, blackM, 0, 0.4, 0.05); cyl(p, 0.03, 0.03, 0.5, mat(BODYC), 0, 0.65, -0.22);
    const lightM = glow(new THREE.MeshStandardMaterial({color: 0xfef9c3, emissive: 0x000000})); box(p, 0.12, 0.05, 0.12, lightM, 0, 0.85, 0.05); box(p, 0.06, 0.25, 0.06, mat(BODYC), 0, 0.27, 0.05);
    for (const x of [-0.05, 0.05]) { const e = cyl(p, 0.025, 0.025, 0.2, dark, x, 0.3, 0.38); e.rotation.x = 0.9; } P.spin = pivot(p, 0, 0.34, 0.05); for (let k = 0; k < 4; k++) cyl(P.spin, 0.02, 0.015, 0.09, steel, Math.cos(k * 1.57) * 0.05, 0, Math.sin(k * 1.57) * 0.05); P.spinSlow = true;
    if (CFG.chamber) box(p, 0.3, 0.12, 0.25, glassMat(0xfde68a, 0.3), 0, 0.48, 0.05); lamp(p, 0.25, 0.2, 0.301);
    const fl = G(); box(fl, 0.22, 0.05, 0.14, glassMat(0xfecaca, 0.6), 0, 0, 0); box(fl, 0.06, 0.04, 0.05, mat(0x3b82f6), 0.14, 0.01, 0); add(p, fl, 0, 0.44, 0.05); sampleObj(fl, new THREE.Vector3(0.4, 0.7, 0.5)); },
  em(p) { box(p, 1.4, 0.7, 0.8, BODYC, 0, 0.35, 0); cyl(p, 0.2, 0.25, 1.4, mat(0xe5e7eb, 0.4), -0.3, 1.4, 0); cyl(p, 0.26, 0.26, 0.15, mat(0x94a3b8), -0.3, 0.8, 0);
    const beam = glow(new THREE.MeshStandardMaterial({color: 0x1e3a8a, emissive: 0x000000, transparent: true, opacity: 0.6})); cyl(p, 0.02, 0.02, 1.2, beam, -0.3, 1.4, 0.21);
    box(p, 1.2, 0.05, 0.7, mat(0x64748b), 1.4, 0.75, 0); legs(p, 0, 0, 0); box(p, 0.06, 0.75, 0.06, dark, 1.4, 0.375, 0); screen(p, 0.6, 0.4, 1.4, 1.05, 0, 0, 0x94a3b8); screen(p, 0.3, 0.14, 0.35, 0.5, 0.402);
    lamp(p, 0.5, 0.6, 0.402); P.door = pivot(p, -0.3, 0.8, 0.27); P.doorAxis = 'drawer'; P.doorOpen = 0.3; box(P.door, 0.12, 0.08, 0.1, steel, 0, 0, 0); B._vial(P.door, 0, 0.04, 0); },
  afm(p) { box(p, 0.8, 0.12, 0.8, mat(0x334155), 0, 0.06, 0); box(p, 0.6, 0.6, 0.6, glassMat(0xbfdbfe, 0.2), 0, 0.42, 0); box(p, 0.3, 0.25, 0.3, mat(BODYC), 0, 0.6, 0);
    P.probe = pivot(p, 0, 0.46, 0); box(P.probe, 0.08, 0.01, 0.02, steel, 0, 0, 0); cyl(P.probe, 0.0, 0.01, 0.04, steel, 0.03, -0.02, 0); const laser = glow(new THREE.MeshStandardMaterial({color: 0x7f1d1d, emissive: 0x000000})); cyl(p, 0.005, 0.005, 0.2, laser, 0.05, 0.55, 0);
    screen(p, 0.5, 0.32, 0.9, 0.5, 0, -0.5, 0x38bdf8); lamp(p, 0.35, 0.08, 0.4); const s = G(); cyl(s, 0.06, 0.06, 0.01, mat(0x9ca3af, 0.8, 0.2), 0, 0, 0); add(p, s, 0, 0.13, 0); sampleObj(s, new THREE.Vector3(0.5, 0.5, 0.5)); },
  nmr(p) { cyl(p, 0.55, 0.6, 1.6, mat(0xe5e7eb, 0.5, 0.3), 0, 0.8, 0); for (const a of [0, 2.1, 4.2]) cyl(p, 0.03, 0.03, 0.4, steel, Math.cos(a) * 0.5, 0.2, Math.sin(a) * 0.5);
    cyl(p, 0.1, 0.1, 0.3, mat(0x94a3b8), 0, 1.75, 0); box(p, 0.9, 1.0, 0.6, mat(0xd1d5db), 1.4, 0.5, 0); screen(p, 0.5, 0.3, 1.4, 0.75, 0.302, 0, 0x38bdf8); lamp(p, 1.75, 0.3, 0.302);
    const field = glow(new THREE.MeshStandardMaterial({color: 0x1e1b4b, emissive: 0x000000, transparent: true, opacity: 0.35})); tor(p, 0.7, 0.01, field, 0, 0.8, 0);
    const t = G(); cyl(t, 0.012, 0.012, 0.35, glassMat(0xf0f9ff, 0.7), 0, 0, 0); cyl(t, 0.025, 0.025, 0.05, mat(0x2563eb), 0, 0.18, 0); add(p, t, 0, 1.75, 0); sampleObj(t, new THREE.Vector3(0, 2.4, 0.3)); },
  centrifuge(p, o={}) {
    const r = o.r || 0.45, h = o.h || 0.55; box(p, r * 2.2, h, r * 2.2, BODYC, 0, h / 2, 0); cyl(p, r, r, 0.02, blackM, 0, h + 0.005, 0);
    P.spin = G(); add(p, P.spin, 0, h - 0.06, 0); cyl(P.spin, r * 0.8, r * 0.85, 0.08, steel, 0, 0, 0); for (let k = 0; k < 6; k++) { const a = k / 6 * Math.PI * 2; const t = cyl(P.spin, 0.05, 0.04, 0.22, glassMat(0xfca5a5, 0.85), Math.cos(a) * r * 0.6, 0.05, Math.sin(a) * r * 0.6); t.rotation.set(Math.sin(a) * 0.5, 0, -Math.cos(a) * 0.5); }
    P.door = pivot(p, 0, h, -r * 1.1); P.doorAxis = 'x'; P.doorOpen = -1.6; const lid = cyl(P.door, r * 1.05, r * 1.05, 0.06, mat(BODYC), 0, 0.03, r * 1.1); cyl(P.door, r * 0.4, r * 0.4, 0.065, glassMat(0x93c5fd, 0.5), 0, 0.035, r * 1.1);
    screen(p, 0.38, 0.16, -0.12, h * 0.55, r * 1.1 + 0.002, 0, 0x38bdf8); lamp(p, r * 0.8, h * 0.55, r * 1.1 + 0.01); knobs(p, 2, 0.2, h * 0.3, r * 1.1 + 0.02);
    const s = tube(G(), 0, 0, 0, 0x991b1b, 0.24, 0.045); add(p, s, r * 0.6, h, 0); sampleObj(s, new THREE.Vector3(r * 0.6, h + 0.6, 0.6));
  },
  microfuge(p) { B.centrifuge(p, {r: 0.25, h: 0.3}); },
  floorfuge(p) { B.centrifuge(p, {r: 0.5, h: 1.0}); },
  bioreactor(p, mode) {
    box(p, 0.7, 0.9, 0.5, mat(0xe2e8f0), 0.9, 0.45, 0); screen(p, 0.45, 0.28, 0.9, 0.6, 0.252, 0, 0x38bdf8); lamp(p, 1.1, 0.25, 0.252);
    for (let k = 0; k < 3; k++) { const pmp = cyl(p, 0.06, 0.06, 0.04, mat([0xdc2626, 0x2563eb, 0x16a34a][k]), 0.75 + k * 0.15, 0.3, 0.27); pmp.rotation.x = Math.PI / 2; }
    const v = G(); add(p, v, 0, 0, 0); cyl(v, 0.32, 0.32, 0.9, glassMat(0xe0f2fe, 0.25), 0, 0.5, 0); P.liquid = cyl(v, 0.3, 0.3, 0.6, glassMat(CFG.kind === 'bioreactor' ? 0xfde68a : 0x93c5fd, 0.6), 0, 0.36, 0);
    cyl(v, 0.36, 0.36, 0.05, steel, 0, 0.975, 0); cyl(v, 0.36, 0.36, 0.05, steel, 0, 0.03, 0); for (const a of [0, 1.6, 3.2]) cyl(v, 0.015, 0.015, 0.4, steel, Math.cos(a) * 0.2, 1.15, Math.sin(a) * 0.2);
    box(v, 0.2, 0.2, 0.2, dark, 0, 1.12, 0); P.spin = G(); add(v, P.spin, 0, 0.5, 0); cyl(P.spin, 0.012, 0.012, 0.8, steel, 0, 0.1, 0);
    for (const y of [-0.15, 0.15]) for (let k = 0; k < 6; k++) { const bl = box(P.spin, 0.08, 0.06, 0.008, steel, Math.cos(k * 1.047) * 0.08, y, Math.sin(k * 1.047) * 0.08); bl.rotation.y = -k * 1.047; }
    P.bubbles = makeParticles(30, 0xffffff, 0.015); add(v, P.bubbles, 0, 0.1, 0); P.bubbleR = 0.25;
    if (mode === 'airlift') { P.spin.visible = false; cyl(v, 0.12, 0.12, 0.6, glassMat(0xbfdbfe, 0.3), 0, 0.4, 0); P.bubbleR = 0.1; }
    if (mode === 'packed') { P.spin.visible = false; for (let k = 0; k < 60; k++) sph(v, 0.04, mat(0xd97706), (Math.random() - 0.5) * 0.45, 0.15 + Math.random() * 0.5, (Math.random() - 0.5) * 0.45); }
    if (mode === 'membrane') { for (let k = 0; k < 8; k++) cyl(v, 0.01, 0.01, 0.5, mat(0xf8fafc), -0.15 + k * 0.04, 0.4, 0.12); }
    const inoc = G(); flaskAt(inoc, 0, 0, 0, 0.6); add(p, inoc, -0.7, 0, 0.2); sampleObj(inoc, new THREE.Vector3(-0.7, 0.6, 0.6));
  },
  airlift(p) { B.bioreactor(p, 'airlift'); }, packedbed(p) { B.bioreactor(p, 'packed'); }, membranebr(p) { B.bioreactor(p, 'membrane'); },
  flask(p) { B.shaker(p); },
  freezedryer(p) { box(p, 0.9, 0.7, 0.7, BODYC, 0, 0.35, 0); P.door = pivot(p, 0, 0.7, 0); P.doorAxis = 'lift'; P.doorOpen = 0.6; cyl(P.door, 0.3, 0.3, 0.6, glassMat(0xbfdbfe, 0.25), 0, 0.3, 0);
    for (let k = 0; k < 3; k++) cyl(p, 0.26, 0.26, 0.01, steel, 0, 0.8 + k * 0.17, 0); const cold = glow(new THREE.MeshStandardMaterial({color: 0x0c4a6e, emissive: 0x000000})); cyl(p, 0.2, 0.2, 0.02, cold, 0, 0.71, 0);
    screen(p, 0.36, 0.16, -0.15, 0.5, 0.352, 0, 0x38bdf8); lamp(p, 0.3, 0.5, 0.352); P.frost = makeParticles(20, 0xe0f2fe, 0.02); add(p, P.frost, 0, 0.9, 0);
    const s = G(); for (let k = 0; k < 5; k++) cyl(s, 0.03, 0.03, 0.08, glassMat(0xfde68a, 0.8), -0.12 + k * 0.06, 0.04, 0); add(p, s, 0, 0.81, 0); sampleObj(s, new THREE.Vector3(0, 1.5, 0.4)); },
  spraydryer(p) { box(p, 0.9, 0.8, 0.6, BODYC, 0, 0.4, 0); cyl(p, 0.25, 0.25, 0.6, glassMat(0xe0f2fe, 0.25), -0.15, 1.1, 0); lathe(p, [[0.25, 0], [0.05, -0.3]], glassMat(0xe0f2fe, 0.25), -0.15, 0.8, 0);
    cyl(p, 0.1, 0.1, 0.35, glassMat(0xe0f2fe, 0.25), 0.3, 1.1, 0); lathe(p, [[0.1, 0], [0.03, -0.2]], glassMat(0xe0f2fe, 0.25), 0.3, 0.92, 0); screen(p, 0.3, 0.15, 0.1, 0.5, 0.302, 0, 0x38bdf8); lamp(p, -0.3, 0.5, 0.302);
    const hot = glow(new THREE.MeshStandardMaterial({color: 0x7c2d12, emissive: 0x000000})); cyl(p, 0.08, 0.08, 0.1, hot, -0.15, 1.45, 0); P.steam = makeParticles(30, 0xfef3c7, 0.012); add(p, P.steam, -0.15, 0.9, 0); sampleObj(beakerAt(p, 0.8, 0, 0.2, 0.7, 0xf8fafc), new THREE.Vector3(0.8, 0.6, 0.6)); },
  homogenizer(p, beads=false) { box(p, 0.4, 0.04, 0.4, dark, 0, 0.02, 0); cyl(p, 0.015, 0.015, 0.9, steel, -0.15, 0.45, -0.1); P.shake = pivot(p, 0, 0.75, 0); cyl(P.shake, 0.06, 0.06, 0.25, mat(BODYC), 0, 0.12, 0);
    cyl(P.shake, 0.012, 0.012, 0.35, steel, 0, -0.15, 0); lamp(p, 0, 0.92, 0.06); const b = G(); lathe(b, [[0, 0], [0.07, 0], [0.07, 0.3]], glassMat(0xe0f2fe, 0.4)); P.liquid = cyl(b, 0.065, 0.065, 0.15, glassMat(0xfca5a5, 0.8), 0, 0.08, 0); add(p, b, 0, 0.04, 0); sampleObj(b, new THREE.Vector3(0.4, 0.4, 0.4)); P.bubbles = makeParticles(10, 0xffffff, 0.01); add(b, P.bubbles, 0, 0.1, 0); },
  sonicator(p) { B.homogenizer(p); box(root, 0.4, 0.3, 0.4, mat(0xe2e8f0), 0.6, 0.15, 0); screen(root, 0.24, 0.1, 0.6, 0.18, 0.202, 0, 0x38bdf8); },
  viscometer(p) { box(p, 0.4, 0.05, 0.4, dark, 0, 0.025, 0); cyl(p, 0.015, 0.015, 0.8, steel, -0.15, 0.4, -0.1); box(p, 0.25, 0.2, 0.2, mat(BODYC), 0, 0.65, 0); screen(p, 0.18, 0.1, 0, 0.67, 0.102, 0, 0x38bdf8); lamp(p, 0.08, 0.58, 0.102);
    P.spin = pivot(p, 0, 0.55, 0); cyl(P.spin, 0.006, 0.006, 0.3, steel, 0, -0.15, 0); cyl(P.spin, 0.03, 0.03, 0.05, steel, 0, -0.3, 0); sampleObj(beakerAt(p, 0, 0.05, 0, 0.8, 0xd97706), new THREE.Vector3(0.4, 0.4, 0.4)); },
  texture(p) { box(p, 0.6, 0.08, 0.5, mat(BODYC), 0, 0.04, 0); for (const x of [-0.25, 0.25]) cyl(p, 0.025, 0.025, 1.0, steel, x, 0.55, -0.1); P.probe = pivot(p, 0, 0.75, 0); box(P.probe, 0.6, 0.08, 0.1, mat(BODYC), 0, 0, -0.1); cyl(P.probe, 0.02, 0.02, 0.25, steel, 0, -0.13, 0);
    screen(p, 0.5, 0.3, 0.8, 0.5, 0, -0.4, 0x38bdf8); lamp(p, 0.25, 0.06, 0.25); const s = G(); box(s, 0.12, 0.12, 0.12, mat(0xfbbf24), 0, 0.06, 0); add(p, s, 0, 0.08, 0); sampleObj(s, new THREE.Vector3(0.4, 0.4, 0.4)); },
  calorimeter(p) { box(p, 0.8, 0.6, 0.7, BODYC, 0, 0.3, 0); P.door = pivot(p, 0, 0.6, -0.3); P.doorAxis = 'x'; P.doorOpen = -1.5; cyl(P.door, 0.25, 0.25, 0.06, mat(0x94a3b8), 0, 0.03, 0.3); screen(p, 0.3, 0.15, 0.15, 0.35, 0.352, 0, 0x38bdf8); lamp(p, -0.25, 0.35, 0.352);
    const bomb = G(); cyl(bomb, 0.1, 0.1, 0.3, steel, 0, 0.15, 0); add(p, bomb, 0, 0.32, 0); sampleObj(bomb, new THREE.Vector3(0.6, 0.8, 0.4)); const g = glow(new THREE.MeshStandardMaterial({color: 0x7c2d12, emissive: 0x000000})); sph(bomb, 0.03, g, 0, 0.1, 0); },
  kjeldahl(p) { box(p, 0.9, 0.25, 0.5, BODYC, 0, 0.125, 0); const blk = glow(new THREE.MeshStandardMaterial({color: 0x6b7280, emissive: 0x000000})); box(p, 0.8, 0.06, 0.4, blk, 0, 0.28, 0);
    const s = G(); for (let k = 0; k < 6; k++) { cyl(s, 0.035, 0.035, 0.7, glassMat(0xe0f2fe, 0.4), -0.3 + k * 0.12, 0.35, 0); cyl(s, 0.03, 0.03, 0.12, glassMat(0x16a34a, 0.8), -0.3 + k * 0.12, 0.06, 0); } add(p, s, 0, 0.26, 0); sampleObj(s, new THREE.Vector3(0, 1.2, 0.4));
    screen(p, 0.3, 0.12, 0.2, 0.13, 0.252); lamp(p, -0.3, 0.13, 0.252); P.steam = makeParticles(20, 0xffffff, 0.03); add(p, P.steam, 0, 1.0, 0); },
  soxhlet(p) { B.mantle(p); cyl(root, 0.09, 0.09, 0.4, glassMat(0xbfdbfe, 0.3), 0, 0.85, 0); cyl(root, 0.06, 0.06, 0.25, mat(0xfef3c7), 0, 0.85, 0); },
  filterunit(p) { flaskAt(p, 0, 0, 0, 1.3); cyl(p, 0.18, 0.12, 0.3, glassMat(0xe0f2fe, 0.35), 0, 0.85, 0); cyl(p, 0.15, 0.15, 0.01, mat(0xf8fafc), 0, 0.71, 0);
    const side = cyl(p, 0.02, 0.02, 0.4, mat(0xfde68a), 0.3, 0.45, 0); side.rotation.z = Math.PI / 2; box(p, 0.4, 0.3, 0.3, mat(0x334155), 0.8, 0.15, 0); lamp(p, 0.8, 0.2, 0.152); screen(p, 0.16, 0.07, 0.75, 0.1, 0.152);
    const liq = G(); cyl(liq, 0.16, 0.13, 0.15, glassMat(0xfde68a, 0.7), 0, 0, 0); add(p, liq, 0, 0.82, 0); sampleObj(liq, new THREE.Vector3(0, 1.4, 0.3)); P.drops = makeParticles(8, 0xfde68a, 0.012); add(p, P.drops, 0, 0.45, 0); },
  tff(p) { box(p, 1.0, 0.7, 0.6, mat(0xe2e8f0), 0, 0.35, 0); box(p, 0.4, 0.3, 0.12, mat(0x94a3b8), -0.2, 0.95, 0); P.spin = cyl(p, 0.12, 0.12, 0.08, mat(0x64748b), 0.3, 0.85, 0.2); P.spin.rotation.x = Math.PI / 2;
    screen(p, 0.3, 0.15, 0.2, 0.45, 0.302, 0, 0x38bdf8); lamp(p, -0.3, 0.45, 0.302); const r = G(); cyl(r, 0.15, 0.15, 0.4, glassMat(0xe0f2fe, 0.3), 0, 0.2, 0); P.liquid = cyl(r, 0.14, 0.14, 0.3, glassMat(0xfde68a, 0.7), 0, 0.15, 0); add(p, r, 0.85, 0.0, 0.3); sampleObj(r, new THREE.Vector3(0.85, 0.6, 0.7)); P.drops = makeParticles(8, 0x93c5fd, 0.012); add(p, P.drops, -0.2, 0.75, 0.1); },
  dialysis(p) { B.stirrer(p); const bag = cyl(P.sample, 0.035, 0.035, 0.22, glassMat(0xfde68a, 0.7), 0.05, 0.18, 0); },
  tlc(p, paper=CFG.mode === 'paper') { box(p, 0.5, 0.02, 0.25, glassMat(0xbfdbfe, 0.5), 0, 0.01, 0); for (const z of [-0.12, 0.12]) box(p, 0.5, 0.6, 0.01, glassMat(0xbfdbfe, 0.25), 0, 0.3, z); for (const x of [-0.25, 0.25]) box(p, 0.01, 0.6, 0.25, glassMat(0xbfdbfe, 0.25), x, 0.3, 0);
    P.liquid = box(p, 0.48, 0.04, 0.23, glassMat(0x93c5fd, 0.5), 0, 0.03, 0); P.door = pivot(p, 0, 0.61, 0); P.doorAxis = 'lift'; P.doorOpen = 0.35; box(P.door, 0.52, 0.02, 0.27, glassMat(0xbfdbfe, 0.4), 0, 0, 0);
    const pl = G(); const plate = box(pl, 0.25, 0.5, 0.005, mat(paper ? 0xfef3c7 : 0xf8fafc), 0, 0.25, 0); P.front = box(pl, 0.25, 0.01, 0.006, new THREE.MeshBasicMaterial({color: 0x38bdf8}), 0, 0.05, 0);
    P.spots = [0x15803d, 0xf59e0b, 0x7c3aed].map((c, k) => { const s = sph(pl, 0.012, new THREE.MeshBasicMaterial({color: c}), -0.07 + k * 0.07, 0.05, 0.004); s.userData.rf = [0.6, 0.9, 0.35][k]; return s; });
    pl.rotation.x = -0.1; add(p, pl, 0, 0.02, 0); sampleObj(pl, new THREE.Vector3(0, 0.9, 0.3)); lamp(p, 0.3, 0.02, 0.15); },
  ecg(p) { box(p, 0.6, 0.9, 0.5, mat(0xe2e8f0), 0, 0.45, 0); box(p, 0.7, 0.3, 0.6, BODYC, 0, 1.05, 0); screen(p, 0.5, 0.25, 0, 1.08, 0.302, 0, 0x4ade80); lamp(p, 0.28, 0.95, 0.302);
    box(p, 1.8, 0.1, 0.6, mat(0x475569), -1.3, 0.6, 0); box(p, 0.6, 0.15, 0.4, mat(0x93c5fd), -1.6, 0.72, 0); const pat = G(); box(pat, 1.0, 0.18, 0.35, mat(0xfcd34d), 0, 0, 0); sph(pat, 0.12, mat(0xfcd34d), -0.65, 0.05, 0); add(p, pat, -1.1, 0.75, 0);
    sampleObj(pat, new THREE.Vector3(-1.1, 1.2, 0.6)); for (let k = 0; k < 5; k++) { const w = cyl(p, 0.006, 0.006, 1.1, mat([0xdc2626, 0xfacc15, 0x16a34a, 0x111827, 0xf8fafc][k]), -0.55, 0.85, -0.1 + k * 0.05); w.rotation.z = 1.3; } },
  xray(p) { box(p, 2.0, 0.08, 0.8, mat(0x94a3b8), 0, 0.8, 0); legs(p, 1.8, 0.6, 0.76); cyl(p, 0.05, 0.05, 2.2, steel, -1.2, 1.1, -0.5); P.probe = pivot(p, -0.4, 1.9, 0); box(P.probe, 1.0, 0.08, 0.1, mat(0xe2e8f0), -0.4, 0, -0.5);
    box(P.probe, 0.35, 0.25, 0.3, mat(0xf1f5f9), 0, -0.1, 0); const beam = glow(new THREE.MeshStandardMaterial({color: 0x1e1b4b, emissive: 0x000000, transparent: true, opacity: 0.3})); const cone = new THREE.Mesh(new THREE.ConeGeometry(0.35, 0.9, 4, 1, true), beam); cone.rotation.x = Math.PI; add(P.probe, cone, 0, -0.65, 0);
    const pat = G(); box(pat, 1.2, 0.2, 0.4, mat(0xfcd34d), 0, 0, 0); sph(pat, 0.14, mat(0xfcd34d), -0.75, 0.05, 0); add(p, pat, 0, 0.95, 0); sampleObj(pat, new THREE.Vector3(0, 1.4, 1.0));
    box(p, 0.5, 1.2, 0.4, mat(0xe2e8f0), 1.6, 0.6, 0); screen(p, 0.4, 0.3, 1.6, 1.0, 0.202, 0, 0x94a3b8); lamp(p, 1.6, 0.7, 0.202); },
  // ---------- glassware ----------
  _glass(p, pts, liq, h0=0.08, s=1) { const g = G(); lathe(g, pts.map(([r, y]) => [r * s, y * s]), glassMat(0xe0f2fe, 0.35)); const L = lathe(g, liq.map(([r, y]) => [r * s * 0.95, y * s]), glassMat(CFG.liq || 0x60a5fa, 0.75)); add(p, g, 0, 0.01, 0);
    P.liquid = L; L.scale.y = 0.02; P.fill = true; box(p, 1.2, 0.02, 0.8, mat(0x334155), 0, 0, 0); return g; },
  beaker(p) { B._glass(p, [[0, 0], [0.3, 0], [0.3, 0.6], [0.33, 0.63]], [[0, 0.005], [0.29, 0.005], [0.29, 0.3], [0, 0.3]]); },
  conical(p) { B._glass(p, [[0, 0], [0.32, 0], [0.34, 0.04], [0.1, 0.5], [0.1, 0.7], [0.12, 0.72]], [[0, 0.005], [0.31, 0.005], [0.31, 0.04], [0.2, 0.25], [0, 0.25]]); },
  volumetric(p) { B._glass(p, [[0, 0], [0.18, 0], [0.26, 0.15], [0.18, 0.32], [0.05, 0.38], [0.05, 0.9], [0.06, 0.92]], [[0, 0.005], [0.17, 0.005], [0.25, 0.15], [0.17, 0.31], [0.045, 0.37], [0.045, 0.75], [0, 0.75]]);
    tor(root, 0.052, 0.003, new THREE.MeshBasicMaterial({color: 0xffffff}), 0, 0.76, 0).rotation.x = Math.PI / 2; },
  cylinder(p) { B._glass(p, [[0, 0], [0.09, 0], [0.09, 1.0], [0.11, 1.02]], [[0, 0.005], [0.085, 0.005], [0.085, 0.5], [0, 0.5]]); cyl(root, 0.2, 0.2, 0.03, glassMat(0xe0f2fe, 0.4), 0, 0.02, 0);
    for (let k = 1; k < 10; k++) box(root, 0.04, 0.003, 0.003, new THREE.MeshBasicMaterial({color: 0xffffff}), 0.08, k * 0.1, 0.03); },
  testtube(p) { B._glass(p, [[0, 0], [0.04, 0.01], [0.06, 0.05], [0.06, 0.6]], [[0, 0.005], [0.055, 0.05], [0.055, 0.2], [0, 0.2]]); },
  rack(p) { box(p, 0.9, 0.03, 0.25, mat(0x2563eb), 0, 0.05, 0); box(p, 0.9, 0.03, 0.25, mat(0x2563eb), 0, 0.25, 0); for (let k = 0; k < 6; k++) tube(p, -0.37 + k * 0.15, 0.06, 0, [0xfca5a5, 0x93c5fd, 0xfde68a][k % 3], 0.4, 0.04);
    const t = tube(G(), 0, 0, 0, 0xa7f3d0, 0.4, 0.04); add(p, t, 0.45, 0.06, 0); sampleObj(t, new THREE.Vector3(0.45, 0.7, 0.3)); },
  petri(p) { box(p, 1.0, 0.02, 0.7, mat(0x334155), 0, 0, 0); cyl(p, 0.3, 0.3, 0.05, glassMat(0xe0f2fe, 0.35), 0, 0.035, 0); P.liquid = cyl(p, 0.29, 0.29, 0.02, glassMat(0xe8d9a8, 0.85), 0, 0.022, 0); P.liquid.scale.y = 0.05; P.fill = true;
    P.door = pivot(p, -0.31, 0.07, 0); P.doorAxis = 'z'; P.doorOpen = 1.0; cyl(P.door, 0.31, 0.31, 0.02, glassMat(0xe0f2fe, 0.3), 0.31, 0, 0); },
  pipette(p) { B._glass(p, [[0, 0], [0.01, 0], [0.02, 0.15], [0.05, 0.4], [0.05, 0.6], [0.02, 0.8], [0.02, 1.4]], [[0, 0.01], [0.015, 0.1], [0.04, 0.4], [0.04, 0.6], [0.015, 0.8], [0.015, 1.1], [0, 1.1]]); cyl(root, 0.05, 0.04, 0.15, mat(0xdc2626), 0, 1.48, 0); },
  micropipette(p) { const g = G(); cyl(g, 0.06, 0.05, 0.7, mat(0xf1f5f9), 0, 0.6, 0); cyl(g, 0.03, 0.03, 0.18, mat(0x2563eb), 0, 1.03, 0); box(g, 0.05, 0.1, 0.08, mat(0xf1f5f9), 0.06, 0.85, 0); cyl(g, 0.03, 0.006, 0.25, glassMat(0xfef3c7, 0.7), 0, 0.15, 0);
    screen(g, 0.06, 0.03, 0, 0.75, 0.061); add(p, g, 0, 0.05, 0); P.shake = g; const b = beakerAt(G(), 0, 0, 0, 0.7); add(p, b, 0.4, 0, 0); P.liquid = b.children[1]; box(p, 1.2, 0.02, 0.8, mat(0x334155), 0, 0, 0); },
  burette(p) { cyl(p, 0.02, 0.02, 2.0, steel, -0.3, 1.0, 0); box(p, 0.3, 0.02, 0.2, dark, -0.3, 0.01, 0); B._glass(pivot(p, 0, 0.6, 0), [[0, 0], [0.005, 0], [0.03, 0.15], [0.03, 1.3], [0.035, 1.32]], [[0, 0.15], [0.027, 0.15], [0.027, 1.2], [0, 1.2]]);
    P.liquid.scale.y = 1; P.fill = 'drain'; box(p, 0.06, 0.04, 0.04, mat(0x1d4ed8), 0, 0.66, 0); const f = flaskAt(G(), 0, 0, 0, 0.8, 0xf9a8d4); add(p, f, 0, 0.02, 0); P.flaskLiq = f.children[1]; P.drops = makeParticles(6, 0x93c5fd, 0.01); add(p, P.drops, 0, 0.55, 0); },
  funnel(p) { B.conical(p); lathe(root, [[0.02, 0.6], [0.02, 0.8], [0.25, 1.05], [0.26, 1.07]], glassMat(0xe0f2fe, 0.4)); lathe(root, [[0.02, 0.82], [0.23, 1.04]], mat(0xf8fafc)); P.drops = makeParticles(6, 0x60a5fa, 0.01); add(root, P.drops, 0, 0.6, 0); },
  sepfunnel(p) { cyl(p, 0.02, 0.02, 1.6, steel, -0.4, 0.8, 0); tor(p, 0.15, 0.015, steel, 0, 1.0, 0).rotation.x = Math.PI / 2; const g = G(); sph(g, 0.18, glassMat(0xe0f2fe, 0.3), 0, 0, 0); g.scale.set(1, 1.6, 1); add(p, g, 0, 1.05, 0);
    const top = cyl(p, 0.1, 0.1, 0.12, glassMat(0xf9a8d4, 0.7), 0, 1.2, 0); const bot = cyl(p, 0.14, 0.14, 0.15, glassMat(0x93c5fd, 0.7), 0, 0.95, 0); P.liquid = bot; cyl(p, 0.015, 0.015, 0.3, glassMat(0xe0f2fe, 0.4), 0, 0.65, 0); box(p, 0.08, 0.03, 0.03, mat(0x1d4ed8), 0, 0.73, 0);
    beakerAt(p, 0, 0, 0, 0.8); P.drops = makeParticles(6, 0x93c5fd, 0.01); add(p, P.drops, 0, 0.45, 0); },
  bottle(p) { B._glass(p, [[0, 0], [0.22, 0], [0.24, 0.05], [0.24, 0.5], [0.1, 0.62], [0.1, 0.72]], [[0, 0.005], [0.22, 0.005], [0.22, 0.45], [0, 0.45]]); cyl(root, 0.11, 0.11, 0.1, mat(0x2563eb), 0, 0.77, 0); root.children[0].children[0].material.color.set(0x92400e); },
  watchglass(p) { box(p, 1.0, 0.02, 0.7, mat(0x334155), 0, 0, 0); lathe(p, [[0, 0.02], [0.2, 0.04], [0.3, 0.08]], glassMat(0xe0f2fe, 0.4)); P.liquid = cyl(p, 0.15, 0.15, 0.01, glassMat(0x93c5fd, 0.8), 0, 0.03, 0); P.fill = 'evap'; },
  rod(p) { B.beaker(p); const r = cyl(root, 0.015, 0.015, 0.9, glassMat(0xf0f9ff, 0.6), 0.1, 0.5, 0); r.rotation.z = 0.25; P.spin = pivot(root, 0, 0, 0); P.spin.add(r); },
  cuvette(p) { box(p, 1.0, 0.02, 0.7, mat(0x334155), 0, 0, 0); box(p, 0.12, 0.45, 0.12, glassMat(0xe0f2fe, 0.4), 0, 0.235, 0); for (const x of [-0.061, 0.061]) box(p, 0.002, 0.45, 0.1, mat(0xe5e7eb), x, 0.235, 0);
    P.liquid = box(p, 0.11, 0.33, 0.11, glassMat(0xa78bfa, 0.8), 0, 0.18, 0); P.liquid.scale.y = 0.02; P.fill = true; },
  dropper(p) { B.testtube(p); const d = G(); cyl(d, 0.01, 0.02, 0.3, glassMat(0xf0f9ff, 0.6), 0, 0, 0); sph(d, 0.04, mat(0xdc2626), 0, 0.18, 0); d.scale.y = 1.4; add(root, d, 0, 0.9, 0); P.drops = makeParticles(5, 0x60a5fa, 0.012); add(root, P.drops, 0, 0.6, 0); },
  ctube(p) { B._glass(p, [[0, 0], [0.02, 0.01], [0.07, 0.12], [0.07, 0.7]], [[0, 0.01], [0.065, 0.12], [0.065, 0.4], [0, 0.4]]); cyl(root, 0.08, 0.08, 0.08, mat(0x2563eb), 0, 0.75, 0); },
  mctube(p) { B._glass(p, [[0, 0], [0.01, 0.01], [0.05, 0.12], [0.05, 0.35]], [[0, 0.01], [0.045, 0.12], [0.045, 0.2], [0, 0.2]], 0.08, 1.5); P.door = pivot(root, 0.075, 0.54, 0); P.doorAxis = 'z'; P.doorOpen = 1.5; cyl(P.door, 0.08, 0.08, 0.03, glassMat(0xf0f9ff, 0.6), -0.075, 0, 0); },
  cryovial(p) { B._glass(p, [[0, 0], [0.05, 0.01], [0.06, 0.05], [0.06, 0.5]], [[0, 0.02], [0.055, 0.05], [0.055, 0.35], [0, 0.35]], 0.08, 1.2); cyl(root, 0.075, 0.075, 0.12, mat(0xf97316), 0, 0.66, 0); P.frost = makeParticles(12, 0xe0f2fe, 0.012); add(root, P.frost, 0, 0.3, 0); },
  slide(p) { box(p, 1.0, 0.02, 0.7, mat(0x334155), 0, 0, 0); box(p, 0.75, 0.01, 0.25, glassMat(0xe0f2fe, 0.5), 0, 0.02, 0); box(p, 0.2, 0.011, 0.24, mat(0xf8fafc), -0.27, 0.021, 0);
    P.liquid = box(p, 0.25, 0.004, 0.12, glassMat(0xa78bfa, 0.8), 0.1, 0.027, 0); P.liquid.scale.x = 0.05; P.fill = 'smear'; },
  coverslip(p) { B.slide(p); P.door = pivot(root, -0.02, 0.03, 0); P.doorAxis = 'z'; P.doorOpen = 0.8; box(P.door, 0.22, 0.003, 0.22, glassMat(0xf0f9ff, 0.5), 0.12, 0, 0); P.doorClosedStart = false; },
  spatula(p) { box(p, 1.0, 0.02, 0.7, mat(0x334155), 0, 0, 0); P.shake = G(); add(p, P.shake, 0, 0.1, 0); box(P.shake, 0.6, 0.01, 0.04, steel, 0, 0, 0); box(P.shake, 0.12, 0.01, 0.08, steel, 0.33, 0, 0);
    P.liquid = sph(p, 0.06, mat(0xf8fafc), 0.33, 0.12, 0); P.liquid.scale.set(1, 0.4, 1); P.fill = true; P.liquid.scale.y = 0.02; },
  loop(p) { B.burner(p); },
  needle(p) { B.burner(p); },
};

const build = B[CFG.arch] || B.bench;
build(root);
// frame the model
const bb = new THREE.Box3().setFromObject(root), size = bb.getSize(new THREE.Vector3()), ctr = bb.getCenter(new THREE.Vector3());
const R = Math.max(size.x, size.y * 1.2, size.z) * 1.25 + 0.3;
camera.position.set(ctr.x + R * 0.9, ctr.y + R * 0.6, ctr.z + R * 1.3); controls.target.copy(ctr); camera.near = 0.01; camera.updateProjectionMatrix();
floor.scale.setScalar(Math.max(1, R / 3)); grid.scale.setScalar(Math.max(1, R / 3));

// ---------- state + actions ----------
const S = {power: false, open: false, loaded: false, running: 0, done: false, ppe: false, flame: false, oil: false, set: false, fillT: 0, t: 0, result: ''};
MachineSound.use(CFG.sound || 'generic');
$('mname').textContent = CFG.icon + ' ' + CFG.name; $('mcat').innerHTML = CFG.domains.map(d => `<span class="badge">${d}</span>`).join('');
$('sets').innerHTML = CFG.settings.length ? '<b>Settings</b><br>' + CFG.settings.map(s => '• ' + s).join('<br>') : '';
function draw(a, b='', c='') { if (P.screen) P.screen.userData.draw(a, b, c); }
function status(t) { $('status').textContent = t; }
const A = {
  ppe() { S.ppe = true; Sound.click(); status('🥼🧤🥽 Safety gear on'); },
  power() { S.power = true; draw('READY', CFG.short, ''); Sound.beep(); if (P.lamp) P.lamp.emissive.setHex(0x22c55e); },
  open() { if (P.door) { S.open = true; Sound.pop(); MachineSound.event('door'); } if (P.flame && !S.flame) A.flame(); },
  close() { S.open = false; Sound.click(); MachineSound.event('door'); },
  load() { if (P.door && !S.open) S.open = true; S.loaded = true; if (P.sample) { P.sample.visible = true; P.sample.userData.t = 0; } if (P.fill) S.fillT = 0.001; Sound.down(); MachineSound.event('load'); },
  set() { S.set = true; draw('SET', (CFG.settings[0] || '').slice(0, 18), (CFG.settings[1] || '').slice(0, 18)); Sound.click(); },
  calibrate() { draw('CAL', 'standard OK', ''); Sound.ok(); },
  tare() { draw('0.0000 g', 'TARE', ''); Sound.click(); },
  oil() { S.oil = true; Sound.down(); status('💧 Oil drop added (100× only)'); },
  flame() { S.flame = true; if (P.flame) P.flame.visible = true; Sound.up(); },
  mix() { S.running = 1.5; Sound.motor(0.4); },
  start() { if (P.door && P.doorAxis !== 'slide' && P.doorAxis !== 'z') S.open = false; if (!S.power) A.power(); S.running = 3.5; S.done = false; Sound.beep(880); if (P.lamp) P.lamp.emissive.setHex(0xf59e0b); },
  wait() { S.running = Math.max(S.running, 2); },
  read() { S.done = true; S.running = 0; draw('DONE', CFG.result1 || 'Result ready', CFG.result2 || ''); if (P.lamp) P.lamp.emissive.setHex(0x22c55e); if (P.bands) P.bands.visible = true; Sound.done(); },
  clean() { S.open = false; S.flame = false; if (P.flame) P.flame.visible = false; Sound.motor(0); Sound.hiss(0); status('🧽 Cleaned and switched off'); draw('', '', ''); if (P.lamp) P.lamp.emissive.setHex(0x000000); },
};
const done = CFG.steps.map(() => false);
let cur = 0, autoOn = false, autoT = 0;
function doStep(k) {
  if ((window.__EXAMON && window.__EXAMFINISHED) || k >= CFG.steps.length) return;
  const st = CFG.steps[k]; (A[st.act] || A.set)(); done[k] = true; cur = k + 1;
  msg(`<b>Step ${k + 1}:</b> ${st.text}` + (st.why ? `<div id="why">Why: ${st.why}</div>` : ''));
  Tutor.check(st.why ? 'Done. ' + st.why : undefined);
  if (cur >= CFG.steps.length) { autoOn = false; $('auto').classList.remove('on'); S.power = false; }   // last step done: machine switched off
}
Tutor.set(CFG.steps.map((s, k) => ({text: s.text, hint: s.why || s.text, ok: () => done[k]})), `This is the ${CFG.name}. ${CFG.intro}`);
$('next').onclick = () => doStep(cur);
$('auto').onclick = () => { autoOn = !autoOn; $('auto').classList.toggle('on', autoOn); autoT = 0; if (cur >= CFG.steps.length) reset(); };
function reset() { if (window.__EXAMON) return; done.fill(false); cur = 0; Object.assign(S, {power: false, open: false, loaded: false, running: 0, done: false, flame: false, fillT: 0});
  if (P.sample) P.sample.visible = false; if (P.flame) P.flame.visible = false; if (P.bands) P.bands.visible = false; if (P.lamp) P.lamp.emissive.setHex(0); draw('', '', '');
  Tutor.set(CFG.steps.map((s, k) => ({text: s.text, hint: s.why || s.text, ok: () => done[k]})), 'Reset. Start again from step 1.'); msg(''); status(''); }
$('reset').onclick = reset;
if (CFG.autoplay && !window.__EXAMON) { autoOn = true; $('auto').classList.add('on'); status('▶ Playing your test run…'); }
if (P.doorClosedStart === false) S.open = true;

// ---------- animation ----------
let prog = 0;
renderer.setAnimationLoop(t => {
  const dt = frameDt(t); S.t += dt;
  if (autoOn) { autoT += dt; if (autoT > (S.running > 0 ? 2.8 : 1.6)) { autoT = 0; doStep(cur); } }
  if (P.door) {
    const target = S.open ? P.doorOpen : 0, ax = P.doorAxis;
    if (ax === 'y') P.door.rotation.y += (target - P.door.rotation.y) * 0.12;
    else if (ax === 'x') P.door.rotation.x += (target - P.door.rotation.x) * 0.12;
    else if (ax === 'z') P.door.rotation.z += (target - P.door.rotation.z) * 0.12;
    else if (ax === 'slide' || ax === 'lift') { P.door.userData.y0 = P.door.userData.y0 ?? P.door.position.y; P.door.position.y += (P.door.userData.y0 + target - P.door.position.y) * 0.12; }
    else if (ax === 'drawer') { P.door.userData.z0 = P.door.userData.z0 ?? P.door.position.z; P.door.position.z += (P.door.userData.z0 + target - P.door.position.z) * 0.12; }
  }
  if (P.sample && P.sample.visible) { const u = P.sample.userData; u.t = Math.min(1, (u.t || 0) + dt * 1.2); const e = 1 - Math.pow(1 - u.t, 3); P.sample.position.lerpVectors(u.from, u.home, e); }
  if (P.fill && S.fillT > 0) { S.fillT = Math.min(1, S.fillT + dt * 0.6);
    if (P.fill === 'drain') { P.liquid.scale.y = 1 - 0.5 * S.fillT; if (P.flaskLiq) P.flaskLiq.scale.y = 1 + S.fillT; }
    else if (P.fill === 'evap') P.liquid.scale.set(1 - 0.6 * S.fillT, 1, 1 - 0.6 * S.fillT);
    else if (P.fill === 'smear') P.liquid.scale.x = 0.05 + 0.95 * S.fillT; else P.liquid.scale.y = Math.max(0.02, S.fillT); }
  const run = S.running > 0;
  if (run) { S.running -= dt * 0.35; prog = Math.min(1, prog + dt * 0.12); Tutor.run(prog, CFG.runLabel); if (S.running <= 0) { S.running = 0; } }
  else if (!S.done) prog = 0;
  if (!run && !S.done) Tutor.run(null);
  if (P.spin) P.spin.rotation.y += run ? (P.spinSlow ? dt * 0.8 : dt * 25) : 0;
  if (P.shake) { P.shake.position.x = run ? Math.sin(S.t * 30) * 0.015 : P.shake.position.x * 0.8; P.shake.position.z = run ? Math.cos(S.t * 30) * 0.015 : P.shake.position.z * 0.8; }
  if (P.probe) P.probe.position.y += ((run ? -0.08 : 0) + (P.probe.userData.y0 ?? (P.probe.userData.y0 = P.probe.position.y)) - P.probe.position.y) * 0.08;
  if (P.glow) P.glow.forEach(m => m.emissive && m.emissive.setRGB(run ? 0.7 : (S.power ? 0.05 : 0), run ? 0.25 : 0.02, run ? 0.1 : 0.05));
  if (P.lamp && run) P.lamp.emissive.setHex(Math.sin(S.t * 8) > 0 ? 0xf59e0b : 0x78350f);
  [P.steam, P.bubbles, P.drops, P.frost, P.flow].forEach((grp, gi) => { if (!grp) return; grp.visible = run;
    if (run) grp.children.forEach(pp => { pp.userData.t = (pp.userData.t + dt * (gi === 2 ? 0.9 : 0.4)) % 1; const a = pp.userData.a ?? (pp.userData.a = Math.random() * 6.28);
      const rr = (P.bubbleR || 0.12) * (pp.userData.r ?? (pp.userData.r = Math.random()));
      pp.position.set(Math.cos(a) * rr, gi === 2 ? -pp.userData.t * 0.4 : pp.userData.t * (gi === 0 ? 0.8 : 0.5), Math.sin(a) * rr); }); });
  if (P.flame) { P.flame.scale.y = 1 + Math.sin(S.t * 20) * 0.05; if (P.hot) P.hot.emissive = P.hot.emissive || new THREE.Color(); if (P.hot && P.hot.emissive) P.hot.emissive.setRGB(S.flame && run ? 1 : 0, S.flame && run ? 0.2 : 0, 0); }
  if (P.bands && run) { P.bands.visible = true; P.bands.children.forEach((b, k) => { if (P.bandsY) b.position.y = -0.02 - prog * (0.06 + (k % 3) * 0.06); else b.position.x = -0.25 + (k % 3) * 0.1 + prog * (0.15 + (k % 3) * 0.12); }); }
  if (P.spots && run) { P.front.position.y = 0.05 + prog * 0.4; P.spots.forEach(s => s.position.y = 0.05 + prog * 0.4 * s.userData.rf); }
  if (P.gauge) P.gauge.rotation.y = run ? prog * 2 : 0;
  if (run && P.screen && Math.floor(S.t * 4) !== Math.floor((S.t - dt) * 4)) draw('RUN ' + Math.round(prog * 100) + '%', CFG.short, CFG.settings[0] ? CFG.settings[0].slice(0, 20) : '');
  MachineSound.update(dt, {power: S.power, run, prog, flame: S.flame});   // realistic machine sound (core/labsound.py)
  controls.update(); renderer.render(scene, camera);
});
</script>
"""


def page(cfg, height):
    fallback = ("<script>setTimeout(()=>{if(!window.__lab3d_ok){const e=document.getElementById('err');"
                "e.style.display='flex';e.style.background='rgba(11,16,34,.92)';"
                "e.textContent='3D could not load (WebGL or internet blocked). The tutorial and test below still work.';}},6000);</script>")
    body = BODY.replace("__COMMON__", BASE_JS + SOUND_JS).replace("__CFG__", json.dumps(cfg))
    return (HEAD + EXTRA_CSS + body + fallback).replace("__H__", str(height)).replace("__V__", THREE_VERSION).replace("__XV__", EXTRA_VERSION)


def render(m, steps, settings=(), result=None, autoplay=False, height=500, intro=""):
    """Show the 3D machine with its guided procedure."""
    cfg = dict(id=m["id"], key=f"{m['id']}--0", simpage=m.get("sim"), arch=m["arch"], color=m.get("color", 0xe2e8f0), name=m["name"], icon=m.get("cat_icon", "🧪"), domains=m["domains"][:4],
               kind=m["kind"], mode=m.get("mode"), d=m.get("d", 0.01), chamber=bool(m.get("chamber")),
               steps=[dict(text=s["text"], act=s["act"], why=s.get("why", "")) for s in steps],
               settings=list(settings)[:6], short=m["name"][:18].upper(), autoplay=bool(autoplay),
               result1=(result or {}).get("line1", ""), result2=(result or {}).get("line2", ""),
               runLabel=f"{m['name']} running…", sound=profile_for(m), intro=intro or "Press 'Do next step' or 'Auto demo' and I will guide you.")
    if height == 470 and hasattr(st, "iframe"):  # COST: the page comes from orinnco.com; the server sends only its settings
        from core.static_lab import view_url
        url = view_url(cfg)
        if url:
            st.iframe(url, height=height + 4)
            return
    html = page(cfg, height)
    if hasattr(st, "iframe"):
        st.iframe(html, height=height + 4)
    else:
        components.html(html, height=height + 4)
