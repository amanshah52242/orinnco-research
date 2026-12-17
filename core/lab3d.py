"""3D virtual lab machines (three.js) for the Education Hub.

Each machine runs entirely in the browser: drag to rotate, scroll to zoom and use
the on-screen controls to operate it. These are learning SIMULATIONS.
three.js is loaded from the jsDelivr CDN.
"""
import streamlit as st
import streamlit.components.v1 as components

THREE_VERSION = "0.170.0"

HEAD = """
<style>
  html,body{margin:0;background:#0b1022;font-family:system-ui,sans-serif;color:#e2e8ff;overflow:hidden}
  #wrap{position:relative;width:100%;height:__H__px}
  canvas{display:block}
  #ui{position:absolute;left:12px;top:12px;width:230px;background:rgba(15,23,42,.88);border:1px solid #2b3550;
      border-radius:12px;padding:10px 12px;font-size:13px}
  #ui h4{margin:0 0 6px;color:#7dd3fc;font-size:14px}
  #ui label{display:block;margin-top:8px}
  #ui input[type=range]{width:100%}
  #ui button{margin:4px 4px 0 0;padding:5px 9px;border-radius:8px;border:1px solid #38bdf8;background:#13203d;
      color:#e2e8ff;cursor:pointer;font-size:12px}
  #ui button.on{background:#38bdf8;color:#04111f}
  #msg{margin-top:8px;padding:6px 8px;border-radius:8px;background:#13203d;min-height:18px}
  #hint{position:absolute;right:12px;bottom:10px;font-size:11px;color:#94a3b8}
  #view{position:absolute;right:12px;top:12px;width:170px;height:170px;border-radius:50%;border:6px solid #111;background:#fff}
  #err{position:absolute;inset:0;display:none;align-items:center;justify-content:center;text-align:center;padding:30px;color:#fca5a5}
</style>
<script type="importmap">
{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@__V__/build/three.module.min.js",
            "three/addons/":"https://cdn.jsdelivr.net/npm/three@__V__/examples/jsm/"}}
</script>
"""

COMMON_JS = """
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
const msg = t => document.getElementById('msg').innerHTML = t;
window.addEventListener('resize', () => {
  renderer.setSize(wrap.clientWidth, wrap.clientHeight);
  camera.aspect = wrap.clientWidth / wrap.clientHeight; camera.updateProjectionMatrix();
});
"""

# ---------------------------------------------------------------------------
MICROSCOPE = """
<div id="wrap"><div id="ui"><h4>🔬 3D Microscope</h4>
 Objective:<br>
 <button data-o="4">4x</button><button data-o="10">10x</button><button data-o="40">40x</button><button data-o="100">100x</button>
 <label><input type="checkbox" id="oil"> Immersion oil on slide</label>
 <label>Light <input type="range" id="light" min="0" max="100" value="60"></label>
 <label>Coarse focus <input type="range" id="coarse" min="0" max="100" value="15"></label>
 <label>Fine focus <input type="range" id="fine" min="-10" max="10" value="0"></label>
 <div id="msg">Start at 4x and focus with the coarse knob.</div></div>
 <canvas id="view" width="170" height="170"></canvas>
 <div id="hint">Drag to rotate · Scroll to zoom</div><div id="err"></div></div>
<script type="module">
__COMMON__
camera.position.set(3.2, 3.0, 4.2); controls.target.set(0, 1.4, 0);
const body = new THREE.Group(); scene.add(body);
const metal = mat(0xe5e7eb, 0.6, 0.35), dark = mat(0x1f2937, 0.4, 0.6);
const base = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.25, 2.0), metal); base.position.y = 0.125; body.add(base);
const lamp = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.06, 32), new THREE.MeshStandardMaterial({color:0xfff7cc, emissive:0xfff2a8, emissiveIntensity:0.6}));
lamp.position.set(0, 0.28, 0.25); body.add(lamp);
const arm = new THREE.Mesh(new THREE.BoxGeometry(0.35, 2.3, 0.35), metal); arm.position.set(0, 1.35, -0.75); body.add(arm);
const armTop = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.35, 1.1), metal); armTop.position.set(0, 2.45, -0.3); body.add(armTop);
const stage = new THREE.Group(); body.add(stage);
const plate = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.08, 1.1), dark); stage.add(plate);
const slide = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.02, 0.3), new THREE.MeshStandardMaterial({color:0xbae6fd, transparent:true, opacity:0.7}));
slide.position.y = 0.05; stage.add(slide);
const drop = new THREE.Mesh(new THREE.SphereGeometry(0.06, 16, 8, 0, Math.PI*2, 0, Math.PI/2), new THREE.MeshStandardMaterial({color:0xfde68a, transparent:true, opacity:0.8}));
drop.position.y = 0.06; drop.visible = false; stage.add(drop);
stage.position.set(0, 1.0, 0.25);
const turret = new THREE.Group(); turret.position.set(0, 2.15, 0.25); body.add(turret);
const nose = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.38, 0.15, 32), metal); turret.add(nose);
const OBJ = [4, 10, 40, 100], COL = [0xef4444, 0xfacc15, 0x3b82f6, 0xf8fafc];
OBJ.forEach((o, i) => {
  const len = 0.25 + i * 0.07;
  const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.09, len, 20), metal);
  const ring = new THREE.Mesh(new THREE.CylinderGeometry(0.095, 0.095, 0.03, 20), mat(COL[i], 0.2, 0.4));
  const a = i * Math.PI / 2;
  lens.position.set(Math.sin(a) * 0.22, -len/2 - 0.05, Math.cos(a) * 0.22); ring.position.set(lens.position.x, -0.12, lens.position.z);
  turret.add(lens, ring);
});
const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.9, 24), metal);
tube.position.set(0, 2.75, -0.05); tube.rotation.x = -0.5; body.add(tube);
const eye = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.25, 24), dark);
eye.position.set(0, 3.2, -0.3); eye.rotation.x = -0.5; body.add(eye);
const knobC = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.1, 24), dark); knobC.rotation.z = Math.PI/2; knobC.position.set(0.25, 1.0, -0.75); body.add(knobC);
const knobF = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.08, 24), mat(0x64748b)); knobF.rotation.z = Math.PI/2; knobF.position.set(0.34, 1.0, -0.75); body.add(knobF);

let objective = 4, turretTarget = 0;
const btns = [...document.querySelectorAll('[data-o]')];
btns.forEach(b => b.onclick = () => { objective = +b.dataset.o; turretTarget = -OBJ.indexOf(objective) * Math.PI/2; update(); });
['oil','light','coarse','fine'].forEach(id => document.getElementById(id).oninput = update);
const view = document.getElementById('view').getContext('2d');
const cells = Array.from({length: 40}, (_, i) => [Math.random()*170, Math.random()*170]);
function update() {
  btns.forEach(b => b.classList.toggle('on', +b.dataset.o === objective));
  const oil = document.getElementById('oil').checked, light = +document.getElementById('light').value;
  const coarse = +document.getElementById('coarse').value, fine = +document.getElementById('fine').value;
  drop.visible = oil;
  stage.position.y = 0.7 + coarse / 100 * 0.9 + fine * 0.004;
  knobC.rotation.x = coarse / 10; knobF.rotation.x = fine / 3;
  lamp.material.emissiveIntensity = light / 60;
  const target = {4: 50, 10: 55, 40: 60, 100: 62}[objective];
  let blur = Math.min(Math.abs(coarse + fine * 0.5 - target) / 4, 12);
  if (objective === 100 && !oil) blur = Math.max(blur, 6);
  const zoom = {4: 0.5, 10: 0.9, 40: 1.6, 100: 2.6}[objective];
  view.filter = `blur(${blur.toFixed(1)}px) brightness(${(0.3 + light/100*0.9).toFixed(2)})`;
  view.fillStyle = '#fff'; view.fillRect(0, 0, 170, 170);
  cells.forEach(([x, y]) => { view.fillStyle = '#e11d48'; view.globalAlpha = 0.75; view.beginPath(); view.arc(85 + (x-85)*zoom/1.2, 85 + (y-85)*zoom/1.2, 7*zoom, 0, 6.28); view.fill();
                              view.fillStyle = '#fecdd3'; view.beginPath(); view.arc(85 + (x-85)*zoom/1.2, 85 + (y-85)*zoom/1.2, 2.8*zoom, 0, 6.28); view.fill(); });
  view.globalAlpha = 1;
  if (objective === 100 && !oil) msg('⚠️ At 100x add immersion oil first.');
  else if (blur < 1.2) msg(`✅ In focus at ${objective * 10}x total magnification.`);
  else msg(`Total magnification ${objective * 10}x. Not in focus yet: ${objective >= 40 ? 'use the FINE knob only' : 'use coarse, then fine'}.`);
}
update();
renderer.setAnimationLoop(() => {
  turret.rotation.y += (turretTarget - turret.rotation.y) * 0.12;
  controls.update(); renderer.render(scene, camera);
});
</script>
"""

# ---------------------------------------------------------------------------
CENTRIFUGE = """
<div id="wrap"><div id="ui"><h4>🌀 3D Centrifuge</h4>
 Click the holes in the rotor to load or remove tubes.
 <label>Speed: <b id="rpmv">3000</b> RPM <input type="range" id="rpm" min="500" max="15000" step="100" value="3000"></label>
 <button id="lid">Close lid</button><button id="start">▶ Start</button><button id="stop">■ Stop</button>
 <div id="msg">Open lid. Load tubes in opposite pairs.</div></div>
 <div id="hint">Drag to rotate · Scroll to zoom · Click holes to load tubes</div><div id="err"></div></div>
<script type="module">
__COMMON__
camera.position.set(0, 4.2, 4.0); controls.target.set(0, 0.8, 0);
const shell = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 1.7, 1.1, 48, 1, true), mat(0xe2e8f0, 0.2, 0.4));
shell.material.side = THREE.DoubleSide; shell.position.y = 0.55; scene.add(shell);
const bottom = new THREE.Mesh(new THREE.CylinderGeometry(1.7, 1.7, 0.08, 48), mat(0x94a3b8)); bottom.position.y = 0.04; scene.add(bottom);
const panel = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.5, 0.3), mat(0x1e293b)); panel.position.set(0, 0.45, 1.75); scene.add(panel);
const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.25), new THREE.MeshStandardMaterial({color:0x064e3b, emissive:0x10b981, emissiveIntensity:0.3}));
screen.position.set(0, 0.5, 1.91); scene.add(screen);
const rotor = new THREE.Group(); rotor.position.y = 0.95; scene.add(rotor);
rotor.add(new THREE.Mesh(new THREE.CylinderGeometry(1.1, 0.8, 0.35, 40), mat(0x9ca3af, 0.8, 0.25)));
const holes = [], tubes = [];
for (let i = 0; i < 8; i++) {
  const a = i / 8 * Math.PI * 2;
  const h = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.36, 20), mat(0x111827, 0.2, 0.8));
  h.position.set(Math.cos(a) * 0.8, 0.01, Math.sin(a) * 0.8); h.userData.i = i; rotor.add(h); holes.push(h);
  const t = new THREE.Group();
  const glass = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.7, 16), new THREE.MeshStandardMaterial({color:0xe0f2fe, transparent:true, opacity:0.55}));
  const liquid = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.4, 16), mat(0xb91c1c, 0, 0.3)); liquid.position.y = -0.12;
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.08, 16), mat(0x2563eb)); cap.position.y = 0.38;
  t.add(glass, liquid, cap); t.position.set(h.position.x, 0.25, h.position.z); t.visible = false; t.userData.i = i;
  rotor.add(t); tubes.push(t);
}
const lid = new THREE.Group(); lid.position.set(0, 1.12, -1.6); scene.add(lid);
const lidMesh = new THREE.Mesh(new THREE.CylinderGeometry(1.65, 1.65, 0.1, 48), new THREE.MeshStandardMaterial({color:0x60a5fa, transparent:true, opacity:0.45}));
lidMesh.position.z = 1.6; lid.add(lidMesh);
window.__lab3d = {camera, holes};
let lidClosed = false, lidAngle = -1.9, speed = 0, target = 0, unbalancedRun = false;
lid.rotation.x = lidAngle;
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
renderer.domElement.addEventListener('click', e => {
  if (lidClosed || speed > 0.01) return;
  const r = renderer.domElement.getBoundingClientRect();
  mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(mouse, camera);
  const hit = ray.intersectObjects([...holes, ...tubes.flatMap(t => t.children)])[0];
  if (!hit) return;
  const i = hit.object.userData.i ?? hit.object.parent.userData.i;
  tubes[i].visible = !tubes[i].visible; check();
});
function loaded() { return tubes.filter(t => t.visible).map(t => t.userData.i); }
function balanced() {
  const s = loaded(); if (!s.length) return false;
  let x = 0, z = 0; s.forEach(i => { x += Math.cos(i/8*Math.PI*2); z += Math.sin(i/8*Math.PI*2); });
  return Math.abs(x) < 1e-6 && Math.abs(z) < 1e-6;
}
function check() {
  const s = loaded();
  if (!s.length) msg('Rotor empty. Click holes to load tubes.');
  else msg(balanced() ? `✅ ${s.length} tubes, balanced.` : `⚠️ ${s.length} tubes, NOT balanced. Put tubes opposite each other.`);
}
const rpm = document.getElementById('rpm');
rpm.oninput = () => { document.getElementById('rpmv').textContent = rpm.value; if (target) target = +rpm.value; };
document.getElementById('lid').onclick = () => {
  if (speed > 0.01) return msg('🛑 Never open the lid while the rotor is spinning!');
  lidClosed = !lidClosed; document.getElementById('lid').textContent = lidClosed ? 'Open lid' : 'Close lid';
};
document.getElementById('start').onclick = () => {
  if (!lidClosed) return msg('Close the lid first.');
  if (!loaded().length) return msg('Load tubes first.');
  unbalancedRun = !balanced(); target = +rpm.value;
  const rcf = Math.round(1.118e-5 * 10 * target * target);
  msg(unbalancedRun ? '❌ UNBALANCED! The machine is shaking. Stop it now and rebalance.' : `▶ Spinning at ${target} RPM ≈ ${rcf.toLocaleString()} × g (radius 10 cm).`);
  screen.material.emissiveIntensity = 1.2;
};
document.getElementById('stop').onclick = () => { target = 0; msg('Slowing down… wait until the rotor stops before opening.'); };
renderer.setAnimationLoop(() => {
  lid.rotation.x += ((lidClosed ? 0 : lidAngle) - lid.rotation.x) * 0.1;
  speed += ((target / 15000) - speed) * 0.02;
  if (speed < 0.002 && target === 0) { speed = 0; screen.material.emissiveIntensity = 0.3; }
  rotor.rotation.y += speed * 0.9;
  const shake = unbalancedRun && speed > 0.02 ? speed * 0.06 : 0;
  rotor.position.x = (Math.random() - 0.5) * shake; shell.position.x = rotor.position.x * 0.6;
  controls.update(); renderer.render(scene, camera);
});
check();
</script>
"""

# ---------------------------------------------------------------------------
SPECTRO = """
<div id="wrap"><div id="ui"><h4>🌈 3D Spectrophotometer</h4>
 <label>Wavelength: <b id="wlv">540</b> nm <input type="range" id="wl" min="340" max="700" value="540"></label>
 <button id="blank">Insert BLANK</button><button id="sample">Insert SAMPLE</button>
 <label>Sample concentration: <b id="cv">40</b> µmol/L <input type="range" id="c" min="0" max="200" value="40"></label>
 <button id="zero">Set zero (blank)</button><button id="read">Read</button>
 <div id="msg">1. Insert the blank. 2. Set zero. 3. Insert the sample. 4. Read.</div></div>
 <div id="hint">Drag to rotate · Scroll to zoom</div><div id="err"></div></div>
<script type="module">
__COMMON__
camera.position.set(3.4, 3.0, 4.0); controls.target.set(0, 0.7, 0);
const box = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.1, 1.8), mat(0xf1f5f9, 0.1, 0.5)); box.position.y = 0.55; scene.add(box);
const lidm = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.08, 0.7), mat(0x334155)); lidm.position.set(0.6, 1.15, 0); scene.add(lidm);
const slot = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.05, 0.3), mat(0x0f172a)); slot.position.set(0.6, 1.11, 0); scene.add(slot);
const disp = document.createElement('canvas'); disp.width = 256; disp.height = 96;
const dctx = disp.getContext('2d'); const tex = new THREE.CanvasTexture(disp);
const screen = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 0.4), new THREE.MeshBasicMaterial({map: tex}));
screen.position.set(-0.6, 0.75, 0.905); scene.add(screen);
const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 2.4, 8), new THREE.MeshBasicMaterial({color:0x22c55e, transparent:true, opacity:0.0}));
beam.rotation.z = Math.PI/2; beam.position.set(0, 1.25, 0); scene.add(beam);
const cuv = new THREE.Group(); scene.add(cuv);
const glass = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.6, 0.2), new THREE.MeshStandardMaterial({color:0xe0f2fe, transparent:true, opacity:0.45}));
const liq = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.4, 0.18), new THREE.MeshStandardMaterial({color:0xffffff, transparent:true, opacity:0.8}));
liq.position.y = -0.08; cuv.add(glass, liq); cuv.position.set(0.6, 2.4, 0); cuv.visible = false;
let inserted = null, zeroed = false, cuvTarget = 2.4;
function wlColor(w) { const c = new THREE.Color(); c.setHSL(Math.max(0, Math.min(0.8, (700 - w) / 360 * 0.8)), 1, 0.5); return c; }
function show(line1, line2) {
  dctx.fillStyle = '#052e16'; dctx.fillRect(0, 0, 256, 96); dctx.fillStyle = '#4ade80';
  dctx.font = 'bold 34px monospace'; dctx.fillText(line1, 12, 44); dctx.font = '18px monospace'; dctx.fillText(line2, 12, 80); tex.needsUpdate = true;
}
const wl = document.getElementById('wl'), c = document.getElementById('c');
wl.oninput = () => { document.getElementById('wlv').textContent = wl.value; beam.material.color = wlColor(+wl.value); zeroed = false; show('A ---', wl.value + ' nm  re-zero!'); };
c.oninput = () => { document.getElementById('cv').textContent = c.value; if (inserted === 'sample') tint(); };
function tint() { const k = +c.value / 200; liq.material.color.setRGB(1, 1 - 0.75 * k, 1 - 0.35 * k); }
function insert(kind) { inserted = kind; cuv.visible = true; cuv.position.y = 2.4; cuvTarget = 1.25;
  if (kind === 'blank') liq.material.color.set(0xffffff); else tint(); msg(kind === 'blank' ? 'Blank inserted. Now press "Set zero".' : 'Sample inserted. Press "Read".'); }
document.getElementById('blank').onclick = () => insert('blank');
document.getElementById('sample').onclick = () => insert('sample');
document.getElementById('zero').onclick = () => {
  if (inserted !== 'blank') return msg('Insert the BLANK before setting zero.');
  zeroed = true; show('A 0.000', wl.value + ' nm  T 100%'); msg('✅ Zero set. Now insert the sample.'); };
document.getElementById('read').onclick = () => {
  if (!inserted) return msg('Insert a cuvette first.');
  beam.material.opacity = 0.8; setTimeout(() => beam.material.opacity = 0, 900);
  if (inserted === 'blank') return show(zeroed ? 'A 0.000' : 'A 0.120', wl.value + ' nm');
  const peak = Math.exp(-((((+wl.value) - 540) / 60) ** 2));
  const A = 15000 * 1 * (+c.value) / 1e6 * peak + (zeroed ? 0 : 0.12);
  show('A ' + A.toFixed(3), wl.value + ' nm  T ' + (Math.pow(10, -A) * 100).toFixed(1) + '%');
  msg(zeroed ? (A > 2 ? '⚠️ Too high (A > 2). Dilute the sample.' : `✅ Absorbance ${A.toFixed(3)}. A = ε·l·c`) : '⚠️ You did not zero with a blank. Reading includes +0.120 error.');
};
show('READY', 'insert blank'); beam.material.color = wlColor(540);
renderer.setAnimationLoop(() => {
  cuv.position.y += (cuvTarget - cuv.position.y) * 0.08;
  controls.update(); renderer.render(scene, camera);
});
</script>
"""

MACHINES = {"microscope": MICROSCOPE, "centrifuge": CENTRIFUGE, "spectrophotometer": SPECTRO}


def render_machine(name, height=520):
    """Show a 3D machine. If WebGL or the CDN is blocked, a message is shown instead."""
    body = MACHINES[name].replace("__COMMON__", COMMON_JS)
    fallback = ("<script>setTimeout(()=>{if(!window.__lab3d_ok){const e=document.getElementById('err');"
                "e.style.display='flex';e.style.background='rgba(11,16,34,.92)';e.textContent='3D could not load (WebGL or internet blocked). Please check your connection and reload the page.';}},6000);</script>")
    page = (HEAD + body + fallback).replace("__H__", str(height)).replace("__V__", THREE_VERSION)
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


TOOLS_3D = [("🧊 3D Microscope", microscope_3d), ("🧊 3D Centrifuge", centrifuge_3d),
            ("🧊 3D Spectrophotometer", spectrophotometer_3d)]

_M, _C, _S = TOOLS_3D
LAB3D_BY_FIELD = {
    "MBBS": [_M, _C], "BDS": [_M], "B.Sc Nursing": [_M], "GNM": [_M],
    "BMLT (Medical Lab Technology)": [_M, _C, _S],
    "B.Tech Biotechnology": [_M, _C, _S], "B.Sc Biotechnology": [_M, _C, _S],
    "B.Sc Microbiology": [_M, _C, _S], "B.Sc Biochemistry": [_M, _C, _S],
    "B.Sc Genetics": [_M, _C], "B.Sc Forensic Science": [_M, _C, _S],
    "B.Sc Life Sciences (Zoology / Botany)": [_M], "B.Sc Agriculture": [_M],
    "B.V.Sc & AH (Veterinary)": [_M, _C], "B.Pharm": [_M, _C, _S], "D.Pharm": [_M],
    "Pharm.D": [_C, _S], "B.Sc Physics / Chemistry / Maths": [_S],
    "B.Sc Nutrition & Dietetics": [_S], "BAMS (Ayurveda)": [_M], "BHMS (Homoeopathy)": [_M],
}
