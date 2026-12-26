// ORINNCO Body Lens. Everything runs in the visitor's browser: 3D, animation and camera. No picture leaves the phone.
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {card} from './card.js';
import {PROC, HORMONES, RATE} from './live.js';
import {camera as cameraMode} from './camera.js';
const $ = id => document.getElementById(id), store = {get(k) { try { return localStorage.getItem('orn_' + k); } catch (e) { return null; } }, set(k, v) { try { localStorage.setItem('orn_' + k, v); } catch (e) { /* private mode */ } }};
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';'), qs = new URLSearchParams(location.search);
let lang = store.get('lang') === 'hi' ? 1 : 0; const t = (en, hi) => lang ? hi : en;
const SPECIES = {human: ['🧍 Human', '🧍 इंसान'], dog: ['🐕 Dog', '🐕 कुत्ता'], cat: ['🐈 Cat', '🐈 बिल्ली'], horse: ['🐎 Horse', '🐎 घोड़ा'], bird: ['🐦 Bird', '🐦 पक्षी']};
const LAYERS = {bones: ['🦴 Bones', '🦴 हड्डियाँ'], muscles: ['💪 Muscles', '💪 मांसपेशियाँ'], organs: ['🫁 Organs', '🫁 अंग'], heart: ['❤️ Heart', '❤️ दिल'], brain: ['🧠 Brain', '🧠 दिमाग'], arteries: ['🔴 Arteries', '🔴 धमनियाँ'], veins: ['🔵 Veins', '🔵 शिराएँ'], nerves: ['⚡ Nerves, eye, ear', '⚡ नस, आँख, कान'], joints: ['🔗 Joints', '🔗 जोड़'], lymph: ['🟢 Lymph nodes', '🟢 लिम्फ नोड'], fascia: ['⬜ Fascia', '⬜ फेशिया'], membranes: ['🫧 Membranes', '🫧 झिल्लियाँ'], repro: ['♂️ Reproductive', '♂️ प्रजनन'], skin: ['🙂 Skin', '🙂 त्वचा']};
const COLOR = {bone: 'e9dfc7', cart: 'a9d3dd', tooth: 'fbfaf3', lig: 'd8d3bd', tendon: 'e6dccb', muscle: 'b5483f', art: 'd62839', vein: '3f6fd1', nerve: 'f2cf4a', lymph: '6cc36a', gland: 'd99a5b', lung: 'e09a9a', gut: 'd98a78', gall: '6d9c46', fat: 'eed58a', eye: 'e6eef5', iris: '5b7fa8', liver: '8e3b2f', heart: 'b32834', spleen: '7b3a5e', kidney: '93403c', brain: 'e2ada4', cereb: 'cf8f8f', white: 'f1e9dc', deep: 'b98fae', pleura: 'b8d8ec', skin: 'd9a78a'};
const D = 'data/', A = {THREE, sp: '', layers: {}, packs: {}, sel: null, only: false, live: null, live_k: 0, cam: null};
window.__body = A;
// ---------- scene
const canvas = $('gl'), R = new THREE.WebGLRenderer({canvas, antialias: true, alpha: true, preserveDrawingBuffer: false}); R.setClearColor(0, 0); R.outputColorSpace = THREE.LinearSRGBColorSpace;
const scene = new THREE.Scene(), body = new THREE.Group(); scene.add(body);
const persp = new THREE.PerspectiveCamera(32, 1, .002, 60), ctl = new OrbitControls(persp, canvas); ctl.enableDamping = true; ctl.dampingFactor = .12; ctl.minDistance = .01; ctl.maxDistance = 12;
const NB = 16, U = {uB: {value: Array.from({length: NB}, () => new THREE.Matrix4())}, uT: {value: 0}, uBeat: {value: 0}, uBreath: {value: 0}, uSz: {value: 1}, uHeart: {value: new THREE.Vector3()}, uAx: {value: new THREE.Vector4(1, 0, 0, 0)}, uFill: {value: 0}, uPal: {value: []}, uFlat: {value: 0}, uL: {value: new THREE.Vector3(.35, .65, 1).normalize()}};
const VS = `
uniform mat4 uB[${NB}]; uniform float uT,uBeat,uBreath,uSz,uFill,uFlat; uniform vec3 uHeart; uniform vec4 uAx;
in vec3 aI; in vec3 aS; out vec3 vN; out vec3 vV; out float vPart; flat out int vMat;
float bump(float x,float a,float b){return smoothstep(a-.06,a+.05,x)*(1.-smoothstep(b-.03,b+.12,x));}
void main(){ vec3 p=position,n=normal; int act=int(aI.z+.5); vPart=aI.x; vMat=int(aI.y+.5);
 float at=bump(uBeat,.04,.13),ve=bump(uBeat,.2,.42);
 if(act==1){vec3 d=p-uHeart;p=uHeart+d*(1.-.13*ve+.035*at);}
 else if(act==2){vec3 d=p-uHeart;p=uHeart+d*(1.-.10*at+.03*ve);}
 else if(act==3){p+=n*.0045*uSz*uBreath;if(uAx.x>.5)p.y-=.006*uBreath;}
 else if(act==4){if(uAx.x>.5)p.y-=.011*uBreath*uSz;else p.x-=.010*uBreath*uSz;}
 else if(act==5){p+=n*.0016*uSz*sin((p.x+p.y+p.z)*70./uSz-uT*2.6);}
 else if(act==7){float d=distance(p,uHeart)/uSz;p+=n*.0009*uSz*bump(fract(uBeat-d*.16),.2,.42);}
 else if(act==8){vec3 d=uAx.x>.5?vec3(p.x,0.,p.z-uAx.w):vec3(0.,p.y-uAx.z,p.z);p+=d*.035*uBreath;if(uAx.x>.5)p.y+=.004*uBreath;}
 else if(act==9){p+=n*.006*uSz*uFill;}
 mat4 m=uB[int(aS.x+.5)]*aS.z+uB[int(aS.y+.5)]*(1.-aS.z);
 vec4 w=modelViewMatrix*(m*vec4(p,1.)); vN=normalize(mat3(modelViewMatrix)*(mat3(m)*n)); vV=uFlat>.5?vec3(0.,0.,1.):normalize(-w.xyz); gl_Position=projectionMatrix*w; }`;
const FS = `
uniform sampler2D uState; uniform vec3 uPal[27]; uniform float uPass,uAlpha,uPack,uT; uniform vec3 uL;
in vec3 vN; in vec3 vV; in float vPart; flat in int vMat; out vec4 o;
void main(){ int id=int(vPart+.5); float s=texelFetch(uState,ivec2(id,0),0).r*255.;
 if(s<.5)discard; if(uPass>1.5){ if(s<1.5)discard; o=vec4(float(id&255)/255.,float(id>>8)/255.,uPack/255.,1.);return; }
 if(uPass<.5&&s<1.5)discard; if(uPass>.5&&s>1.5)discard;
 vec3 n=normalize(vN); if(!gl_FrontFacing)n=-n; float f=dot(n,uL)*.5+.5,r=1.-abs(dot(n,vV));
 vec3 c=uPal[vMat]; c*=.93+.14*fract(float(id)*.618); if(s>2.5)c=mix(c,vec3(1.,.72,.15),.62+.12*sin(uT*5.));
 c=c*(.22+.9*f*f)+vec3(.10,.13,.18)*r*r+pow(max(dot(n,normalize(uL+vV)),0.),28.)*.13; float a=1.; if(uPass>.5)a=uAlpha*(.18+1.1*r*r); o=vec4(c*a,a); }`;
let IDX, WIKI = null;
const act = (sp, pk, n, mat) => pk === 'heart' ? (/atrium/i.test(n) ? 2 : 1) : /lobe of .*lung|^lung|air sac|segmental bronch/i.test(n) ? 3 : /diaphragm$|segment of liver|^liver|gallbladder|^spleen/i.test(n) ? 4 : /stomach|gizzard|duoden|jejun|ileum|colon|intestine|oesoph|caecum|crop/i.test(n) ? 5 : pk === 'arteries' && mat === 'art' || /^aorta/i.test(n) ? 7 : /\brib|costal cart|sternum|sternebra|xiphoid|intercostal|pleura|pectoralis/i.test(n) && !/arter|vein|nerve/i.test(n) ? 8 : /urinary bladder/i.test(n) ? 9 : 0;
// ---------- which moving bone each point follows (used by the camera on people)
const J = {}, ramp = (x, a, b) => Math.min(1, Math.max(0, (x - a) / (b - a)));
const BN = {pelvis: 0, chest: 1, head: 2, uarl: 3, uarr: 4, farl: 5, farr: 6, hanl: 7, hanr: 8, thil: 9, thir: 10, shil: 11, shir: 12, fool: 13, foor: 14}; A.BN = BN; A.J = J;
function segDist(p, a, b) { const x = b[0] - a[0], y = b[1] - a[1], z = b[2] - a[2], l = x * x + y * y + z * z, u = Math.max(0, Math.min(1, ((p[0] - a[0]) * x + (p[1] - a[1]) * y + (p[2] - a[2]) * z) / l)); return [Math.hypot(p[0] - a[0] - u * x, p[1] - a[1] - u * y, p[2] - a[2] - u * z), u]; }
function skinAt(x, y, z) {
  const s = x > 0 ? 'l' : 'r', p = [x, y, z], ax = Math.abs(x);
  if (y > 1.44 && ax < .12) return [BN.head, BN.chest, ramp(y, 1.45, 1.53)];
  if (ax > .13 && y < 1.46) {
    const u = segDist(p, J['sho' + s], J['elb' + s]), f = segDist(p, J['elb' + s], J['wri' + s]), h = segDist(p, J['wri' + s], J['han' + s]), d = Math.min(u[0], f[0], h[0]);
    if (d < .075 && (y < 1.33 || ax > .15)) {
      if (y > J['elb' + s][1] + .03) { const w = y > 1.33 ? ramp(ax, .15, .185) : 1; return [BN['uar' + s], BN.chest, w]; }
      if (y > J['elb' + s][1] - .03) return [BN['uar' + s], BN['far' + s], ramp(y, J['elb' + s][1] - .03, J['elb' + s][1] + .03)];
      if (y > J['wri' + s][1] - .02) return [BN['far' + s], BN['han' + s], ramp(y, J['wri' + s][1] - .02, J['wri' + s][1] + .02)];
      return [BN['han' + s], 0, 1];
    }
  }
  if (y > .92) return [BN.chest, BN.pelvis, ramp(y, .98, 1.22)];
  if (y > .5) return [BN.pelvis, BN['thi' + s], ramp(y, .79, .91)];
  if (y > .4) return [BN['thi' + s], BN['shi' + s], ramp(y, J['kne' + s][1] - .03, J['kne' + s][1] + .03)];
  return [BN['shi' + s], BN['foo' + s], ramp(y, J['ank' + s][1] - .005, J['ank' + s][1] + .03)];
}
A.skinAt = skinAt;
// animals: 0 rump, 1 chest, 2 head, 3 front feet, 4 back feet. ZONE: x of rump, chest, skull start; y where legs begin
let ZONE = null;
function zones(sp) { const f = IDX.flows[sp], fore = f.art[2], hind = f.art[0]; const sh = fore[2], hip = hind[hind.length - 4], hd = f.nerve[0][0]; ZONE = {rx: hip[0], cx: sh[0], hx: hd[0], cy: Math.min(sh[1], hip[1]) - .02 * RATE[sp][2], fy: fore[fore.length - 1][1], hy: hind[hind.length - 1][1], bird: sp === 'bird'}; A.zone = ZONE; }
function skinAnimal(x, y) {
  const z = ZONE, m = (z.rx + z.cx) / 2, nx = z.cx + (z.hx - z.cx) * .12; if (x > nx && y > z.cy * .8) return [2, 1, ramp(x, nx, z.cx + (z.hx - z.cx) * .85)];
  if (y < z.cy && !(z.bird && x > m)) { const k = !z.bird && x > m ? [3, 1, z.fy] : [4, 0, z.hy]; return [k[0], k[1], 1 - ramp(y, k[2], z.cy)]; }
  return [1, 0, ramp(x, z.rx, z.cx)];
}
function rigid(n, side) { // a hard bone never bends: it follows one moving bone only
  const s = side || 'l', q = (re, k) => re.test(n) ? BN[k] : -1; let r;
  for (const [re, k] of [[/^(femur)/i, 'thi' + s], [/^(tibia|fibula|patella)/i, 'shi' + s], [/^talus|calcan|navicular|cuboid|cuneiform bone|metatars|toe|sesamoid/i, 'foo' + s], [/^humerus/i, 'uar' + s], [/^(radius|ulna)$/i, 'far' + s], [/capitate|hamate|lunate|scaphoid|trapez|triquet|pisiform|metacarp|finger|thumb/i, 'han' + s], [/^(clavicle|scapula|manubrium|body of sternum|xiphoid)|rib|vertebra t/i, 'chest'], [/^(hip bone|sacrum|coccyx)/i, 'pelvis'], [/vertebra|atlas|axis/i, ''], [/./, 'head']]) if ((r = k ? q(re, k) : re.test(n) ? -2 : -1) !== -1) return r;
  return -2;
}
// ---------- loading
function mat(pack, pass) {
  return new THREE.ShaderMaterial({glslVersion: THREE.GLSL3, uniforms: {...U, uState: pack.state, uPass: {value: pass}, uAlpha: pack.alpha, uPack: {value: pack.i}}, vertexShader: VS, fragmentShader: FS, side: THREE.DoubleSide, transparent: pass === 1, premultipliedAlpha: true, blending: pass === 1 ? THREE.CustomBlending : THREE.NoBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, depthWrite: pass !== 1});
}
const names = Object.keys(LAYERS), loading = {};
function load(pk) {
  const sp = A.sp, key = sp + '/' + pk; if (!IDX.packs[key]) return Promise.resolve(null); if (A.packs[pk]) return Promise.resolve(A.packs[pk]);
  return loading[key] = loading[key] || (async () => {
    const m = IDX.packs[key], r = await fetch(D + m.f); if (!r.ok) throw Error(m.f); const buf = new Uint8Array(await r.arrayBuffer()); await MeshoptDecoder.ready;
    const vb = new Uint8Array(m.v * 8), ib = new Uint8Array(m.i * 4); MeshoptDecoder.decodeVertexBuffer(vb, m.v, 8, buf.subarray(0, m.vl)); MeshoptDecoder.decodeIndexBuffer(ib, m.i, 4, buf.subarray(m.vl));
    const v16 = new Uint16Array(vb.buffer), ix = new Uint32Array(ib.buffer), P = new Float32Array(m.v * 3), N = new Float32Array(m.v * 3), I = new Float32Array(m.v * 3), S = new Float32Array(m.v * 3);
    const mats = m.p.map(() => ''), acts = [], rig = [];
    for (let i = 0; i < m.v; i++) { for (let k = 0; k < 3; k++) P[3 * i + k] = m.o[k] + v16[4 * i + k] * m.s; const w = v16[4 * i + 3], id = w & 2047, mt = w >> 11; if (!mats[id] || mats[id] === 'cart') mats[id] = IDX.mats[mt]; I[3 * i] = id; I[3 * i + 1] = mt; }
    m.p.forEach((p, i) => { acts[i] = act(sp, pk, p[0], mats[i]); rig[i] = sp === 'human' && pk === 'bones' ? rigid(p[0], p[1]) : -2; });
    for (let i = 0; i < m.v; i++) { const id = I[3 * i]; I[3 * i + 2] = acts[id]; if (sp === 'human') { const q = rig[id] >= 0 ? [rig[id], 0, 1] : pk === 'brain' ? [BN.head, 0, 1] : skinAt(P[3 * i], P[3 * i + 1], P[3 * i + 2]); S[3 * i] = q[0]; S[3 * i + 1] = q[1]; S[3 * i + 2] = q[2]; } else { const trunk = pk !== 'bones' || /rib|costal|stern|xiph/i.test(m.p[id][0]), q = skinAnimal(P[3 * i], trunk ? Math.max(P[3 * i + 1], ZONE.cy + 1e-4) : P[3 * i + 1]); S[3 * i] = q[0]; S[3 * i + 1] = q[1]; S[3 * i + 2] = q[2]; } }
    for (let i = 0; i < ix.length; i += 3) { const a = ix[i] * 3, b = ix[i + 1] * 3, c = ix[i + 2] * 3, x1 = P[b] - P[a], y1 = P[b + 1] - P[a + 1], z1 = P[b + 2] - P[a + 2], x2 = P[c] - P[a], y2 = P[c + 1] - P[a + 1], z2 = P[c + 2] - P[a + 2], nx = y1 * z2 - z1 * y2, ny = z1 * x2 - x1 * z2, nz = x1 * y2 - y1 * x2; for (const q of [a, b, c]) { N[q] += nx; N[q + 1] += ny; N[q + 2] += nz; } }
    for (let i = 0; i < N.length; i += 3) { const l = Math.hypot(N[i], N[i + 1], N[i + 2]) || 1; N[i] /= l; N[i + 1] /= l; N[i + 2] /= l; }
    const box = m.p.map(() => [9, 9, 9, -9, -9, -9]); for (let i = 0; i < m.v; i++) { const b = box[I[3 * i]]; for (let k = 0; k < 3; k++) { b[k] = Math.min(b[k], P[3 * i + k]); b[k + 3] = Math.max(b[k + 3], P[3 * i + k]); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('aI', new THREE.BufferAttribute(I, 3)); g.setAttribute('aS', new THREE.BufferAttribute(S, 3)); g.setIndex(new THREE.BufferAttribute(ix, 1));
    const st = new Uint8Array(m.p.length * 4), tex = new THREE.DataTexture(st, m.p.length, 1); tex.needsUpdate = true;
    const p = {pk, i: names.indexOf(pk), parts: m.p, mats, box, st, tex, state: {value: tex}, alpha: {value: .5}, g};
    p.solid = new THREE.Mesh(g, mat(p, 0)); p.ghost = new THREE.Mesh(g, mat(p, 1)); p.pick = mat(p, 2); p.ghost.renderOrder = 5; for (const o of [p.solid, p.ghost]) { o.frustumCulled = false; }
    if (A.sp !== sp) return null; A.packs[pk] = p; body.add(p.solid, p.ghost); return p;
  })().finally(() => { delete loading[key]; });
}
// ---------- what is shown: 0 hidden, 1 see-through, 2 solid, 3 lit up
function paint() {
  const lit = A.live ? liveLit() : null;
  for (const [pk, p] of Object.entries(A.packs)) {
    const lv = A.layers[pk] || 0, only = A.live && PROC[A.live].only && PROC[A.live].only[pk]; let any1 = false, any2 = false;
    p.parts.forEach(([n], i) => {
      let s = lv; if (only && !new RegExp(only, 'i').test(n)) s = 0;
      if (s && A.sel) { const me = A.sel.pk === pk && A.sel.i === i; s = me ? 3 : A.only ? 0 : 1; } else if (s && lit) s = lit(pk, n) ? 3 : s;
      p.st[4 * i] = s; if (s === 1) any1 = true; if (s > 1) any2 = true;
    });
    if (A.sel && !lv && A.sel.pk === pk) { p.st[4 * A.sel.i] = 3; any2 = true; }
    p.tex.needsUpdate = true; p.ghost.visible = any1; p.solid.visible = any2; p.alpha.value = A.sel ? .22 : pk === 'skin' ? .35 : pk === 'bones' ? .4 : .55;
  }
}
A.paint = paint;
async function setLayer(pk, v, quiet) { A.layers[pk] = v; if (v) { if (!A.packs[pk] && !quiet) tip(t('Loading…', 'लोड हो रहा है…')); try { await load(pk); if (!quiet) tip(''); } catch (e) { console.error(e); tip(t('This part could not load. Check the internet and tap again.', 'यह भाग लोड नहीं हुआ। इंटरनेट देखें और फिर टैप करें।')); A.layers[pk] = 0; } } paint(); drawLayers(); }
A.setLayer = setLayer;
function drawLayers() {
  $('layers').innerHTML = names.filter(k => IDX.packs[A.sp + '/' + k]).map(k => { const s = A.layers[k] || 0; return `<button class="btn chip s${s}" data-k="${k}" aria-pressed="${!!s}">${LAYERS[k][lang]}${s === 1 ? `<i>${t('see-through', 'पारदर्शी')}</i>` : ''}</button>`; }).join('');
  $('layers').querySelectorAll('button').forEach(b => { b.onclick = () => { const k = b.dataset.k; stopLive(); setLayer(k, {0: 2, 2: 1, 1: 0}[A.layers[k] || 0]); }; });
}
const tip = (s, ms) => { $('tip').hidden = !s; $('tip').textContent = s; clearTimeout(tip.x); if (ms) tip.x = setTimeout(() => { $('tip').hidden = true; }, ms); }; A.tip = tip;
// ---------- species
async function setSpecies(sp, keep) {
  if (!SPECIES[sp]) sp = 'human'; if (A.sp === sp) return; const was = {...A.layers}, lv = A.live;
  A.sp = sp; for (const p of Object.values(A.packs)) { body.remove(p.solid, p.ghost); p.g.dispose(); p.tex.dispose(); } A.packs = {}; A.sel = null; $('sheet').hidden = true; A.layers = {}; $('species').value = sp;
  if (sp !== 'human') zones(sp); const f = IDX.flows[sp]; U.uHeart.value.fromArray(f.heart[0]); U.uSz.value = RATE[sp][2]; U.uAx.value.set(sp === 'human' ? 1 : 0, 0, f.heart[0][1], -.02);
  buildFlows(); await setLayer('bones', keep ? was.bones ?? 2 : 2, keep); if (keep) for (const k in was) if (was[k] && k !== 'bones') await setLayer(k, was[k], true);
  frame(); if (lv && keep) startLive(lv, true); else stopLive();
}
A.setSpecies = setSpecies;
function bounds() { const b = new THREE.Box3(); (A.packs.bones || {box: []}).box.forEach(q => { b.expandByPoint(new THREE.Vector3(q[0], q[1], q[2])); b.expandByPoint(new THREE.Vector3(q[3], q[4], q[5])); }); return b; } A.bounds = bounds;
let fly = null;
function frame(b, dir) {
  b = b || bounds(); const c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3()), as = innerWidth / innerHeight, k = Math.tan(persp.fov * Math.PI / 360);
  const usable = innerHeight > 500 ? .68 : .6, d = Math.max(s.y / 2 / k / usable, Math.hypot(s.x, s.z * (A.sp === 'human' ? .2 : .5)) / 2 / k / as / .92, .03) + s.z / 2;
  const v = dir || (A.sp === 'human' ? new THREE.Vector3(.18, .05, 1) : new THREE.Vector3(.35, .16, 1)); v.normalize(); fly = {a: persp.position.clone(), b: c.clone().addScaledVector(v, d), c: ctl.target.clone(), d: c, k: 0};
}
// ---------- information card
const bx = (p, i) => new THREE.Box3(new THREE.Vector3(...p.box[i].slice(0, 3)), new THREE.Vector3(...p.box[i].slice(3)));
const cName = (pk, i) => { const p = IDX.packs[A.sp + '/' + pk].p[i]; return card(A.sp, pk, p[0], p[1], A.packs[pk] ? A.packs[pk].mats[i] : pk === 'nerves' ? 'nerve' : '', null, lang); };
async function select(pk, i, zoom) {
  stopSay(); if (!A.packs[pk]) { await load(pk); } const p = A.packs[pk]; if (!p) return; A.sel = {pk, i}; paint();
  const b = bx(p, i), z = b.getSize(new THREE.Vector3()), [n, sd] = p.parts[i], c = card(A.sp, pk, n, sd, p.mats[i], [z.x, z.y, z.z], lang), sh = $('sheet');
  const dup = p.parts.findIndex((q, k) => k !== i && q[0] === n);
  sh.innerHTML = `<button class="btn x" aria-label="Close">✕</button><h2>${esc(c.en)}</h2><div class="hi">${esc(c.hi)}</div><div class="la" id="la"></div>${c.rows.map(r => `<h3>${r[0]}</h3><p>${esc(r[1])}</p>`).join('')}
  <div class="acts"><button class="btn" data-a="say">🔊 ${t('Listen', 'सुनें')}</button><button class="btn ${A.only ? 'on' : ''}" data-a="only">👁 ${t('Only this', 'सिर्फ यही')}</button>${A.cam ? '' : `<button class="btn" data-a="zoom">🔎 ${t('Zoom', 'पास से')}</button>`}${dup >= 0 ? `<button class="btn" data-a="dup">↔️ ${t('Other side', 'दूसरी ओर')}</button>` : ''}<button class="btn" data-a="more">📖 ${t('Read more', 'और पढ़ें')}</button></div><div id="more"></div>`;
  sh.hidden = false; sh.scrollTop = 0; sh.querySelector('.x').onclick = unselect;
  const doit = {say: () => say(`${lang ? c.hi : c.en}. ${c.rows.map(r => r[1]).join('. ')}`), only: () => { A.only = !A.only; paint(); sh.querySelector('[data-a=only]').classList.toggle('on', A.only); }, zoom: () => frame(b.clone().expandByScalar(b.getSize(z).length() * .25), persp.position.clone().sub(ctl.target)), dup: () => select(pk, dup, true), more: async () => { const w = await wiki(n), m = $('more'); m.innerHTML = w && w.d ? `<h3>${t('Read more', 'और पढ़ें')} (English, Wikipedia)</h3><p>${esc(w.d)}</p>${w.u && /^https:\/\/en\.wikipedia\.org\//.test(w.u) ? `<a class="btn" style="display:inline-flex;align-items:center;text-decoration:none" target="_blank" rel="noopener" href="${esc(w.u)}">Wikipedia ↗</a>` : ''}` : `<p><small>${t('No longer text for this part yet.', 'इस भाग का लंबा लेख अभी नहीं है।')}</small></p>`; m.scrollIntoView({block: 'nearest'}); }};
  sh.querySelectorAll('[data-a]').forEach(q => { q.onclick = doit[q.dataset.a]; });
  if (zoom && !A.cam) frame(b.clone().expandByScalar(b.getSize(new THREE.Vector3()).length() * .5), persp.position.clone().sub(ctl.target));
  if (A.sp === 'human') wiki(n).then(w => { if (w && w.la && A.sel && A.sel.i === i && $('la')) $('la').textContent = 'Latin: ' + w.la; });
}
A.select = select;
function unselect() { A.sel = null; A.only = false; $('sheet').hidden = true; stopSay(); paint(); }
async function wiki(n) { if (A.sp !== 'human') return null; try { WIKI = WIKI || fetch(D + 'wiki.json').then(r => r.json()); return (await WIKI)[n]; } catch (e) { WIKI = null; return null; } }
function say(s) { stopSay(); if (!('speechSynthesis' in window)) { tip(t('This phone has no voice.', 'इस फ़ोन में आवाज़ नहीं है।'), 3000); return; } const u = new SpeechSynthesisUtterance(s.replace(/[^\p{L}\p{M}\p{N}\s.,:;()।'%-]/gu, ' ')); u.lang = lang ? 'hi-IN' : 'en-IN'; u.rate = .95; speechSynthesis.speak(u); }
const stopSay = () => { if ('speechSynthesis' in window) speechSynthesis.cancel(); };
// ---------- tap a part: draw part numbers to a one-pixel picture
const rt = new THREE.WebGLRenderTarget(1, 1);
function pickAt(x, y) {
  const cam = A.cam ? A.cam.ortho : persp, w = R.domElement.width, h = R.domElement.height; let u, v; const b = canvas.getBoundingClientRect();
  if (A.cam) { const q = A.cam.toCanvas(x - b.left, y - b.top, b.width, b.height); u = q[0] * w; v = q[1] * h; } else { u = (x - b.left) / b.width * w; v = (y - b.top) / b.height * h; }
  const keep = [], seeAll = !A.sel; let hit = null;
  for (const p of Object.values(A.packs)) { keep.push([p, p.solid.visible, p.ghost.visible, p.solid.material, p.st.slice()]); p.solid.material = p.pick; if (p.ghost.visible && !p.solid.visible || !seeAll) for (let i = 0; i < p.parts.length; i++) if (p.st[4 * i] === 1) p.st[4 * i] = 2; p.tex.needsUpdate = true; p.solid.visible = p.solid.visible || p.ghost.visible; p.ghost.visible = false; }
  const fv = flows.visible; flows.visible = false; cam.setViewOffset(w, h, u - 2, v - 2, 5, 5); rt.setSize(5, 5); R.setRenderTarget(rt); R.clear(); R.render(scene, cam); const buf = new Uint8Array(100); R.readRenderTargetPixels(rt, 0, 0, 5, 5, buf); R.setRenderTarget(null); cam.clearViewOffset(); flows.visible = fv;
  for (const k of [12, 7, 11, 13, 17, 6, 8, 16, 18, 2, 10, 14, 22, 0, 4, 20, 24]) if (buf[4 * k + 3] > 200) { hit = [names[buf[4 * k + 2]], buf[4 * k] + 256 * buf[4 * k + 1]]; break; }
  for (const [p, a, c, m, st] of keep) { p.solid.visible = a; p.ghost.visible = c; p.solid.material = m; p.st.set(st); p.tex.needsUpdate = true; } return hit;
}
A.pickAt = pickAt;
let dn = null; canvas.addEventListener('pointerdown', e => { dn = [e.clientX, e.clientY, performance.now()]; fly = null; });
canvas.addEventListener('pointerup', e => { if (!dn || Math.hypot(e.clientX - dn[0], e.clientY - dn[1]) > 9 || performance.now() - dn[2] > 600) return; const h = pickAt(e.clientX, e.clientY); if (h) { A.only = false; select(h[0], h[1]); } else if (A.sel) unselect(); });
// ---------- moving blood, air, food, signals and hormones
const flows = new THREE.Points(new THREE.BufferGeometry(), new THREE.ShaderMaterial({glslVersion: THREE.GLSL3, uniforms: {uPx: {value: 1}}, transparent: true, depthTest: false, depthWrite: false, vertexShader: 'uniform float uPx; in vec3 color; in float aZ; out vec3 vC; out float vA; void main(){vC=color; vA=aZ>0.?1.:0.; vec4 w=modelViewMatrix*vec4(position,1.); gl_Position=projectionMatrix*w; gl_PointSize=max(aZ*uPx/(projectionMatrix[3][3]>.5?1.:-w.z),aZ>0.?2.5:0.);}', fragmentShader: 'in vec3 vC; in float vA; out vec4 o; void main(){vec2 p=gl_PointCoord*2.-1.; float r=dot(p,p); if(r>1.||vA<.5)discard; o=vec4(vC*(1.15-.55*r),1.-.35*r);}'}));
flows.frustumCulled = false; flows.renderOrder = 9; flows.visible = false; scene.add(flows);
const MAXP = 1400, FP = new Float32Array(MAXP * 3), FC = new Float32Array(MAXP * 3), FZ = new Float32Array(MAXP); flows.geometry.setAttribute('position', new THREE.BufferAttribute(FP, 3)); flows.geometry.setAttribute('color', new THREE.BufferAttribute(FC, 3)); flows.geometry.setAttribute('aZ', new THREE.BufferAttribute(FZ, 1));
let ROAD = {}, drops = [];
const mkRoad = pts => { const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(...[0, 1, 2].map(k => pts[i][k] - pts[i - 1][k]))); return {pts, L, len: L[L.length - 1] || 1e-6, sk: A.sp === 'human' ? pts.map(p => skinAt(...p)) : pts.map(p => skinAnimal(p[0], p[1]))}; };
function at(r, u, o) { // place on a road, u from 0 to 1
  const d = u * r.len; let a = 0, b = r.L.length - 1; while (b - a > 1) { const m = a + b >> 1; if (r.L[m] <= d) a = m; else b = m; } const f = (d - r.L[a]) / ((r.L[b] - r.L[a]) || 1), p = r.pts[a], q = r.pts[b]; o.set(p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f, p[2] + (q[2] - p[2]) * f);
  if (A.cam) { const s = r.sk ? r.sk[a] : [0, 0, 1], w = o.clone().applyMatrix4(U.uB.value[s[0]]); if (s[2] < .999) { o.applyMatrix4(U.uB.value[s[1]]); o.lerp(w, s[2]); } else o.copy(w); } return o;
}
function buildFlows() { ROAD = {}; for (const [k, v] of Object.entries(IDX.flows[A.sp])) if (k !== 'heart') ROAD[k] = v.map(mkRoad); }
const HUE = {art: '#ff3b4e', vein: '#4f8bff', pa: '#4f8bff', pv: '#ff3b4e', air: '#9be7ff', gut: '#ffb74d', urine: '#ffe45c', nerve: '#fff176', lymph: '#7ee787'};
function fill() { // one drop: road, start, speed, colour, size, kind
  drops = []; if (!A.live) return; const P = PROC[A.live], sz = RATE[A.sp][2], c = x => new THREE.Color(x);
  if (A.live === 'hormone') { const h = HORMONES[A.live_k]; for (const r of A.hroads || []) for (let i = 0; i < 20; i++) drops.push({r, u: i / 20, v: .16, c: c(h[3]), z: .009 * sz, k: 'h'}); return; }
  for (const k of P.flows) { const R_ = ROAD[k] || [], total = R_.reduce((a, r) => a + r.len, 0), n = {nerve: 60, urine: 40, gut: 14, air: 150, lymph: 70, pa: 70, pv: 70}[k] || (A.live === 'heart' ? 330 : 420); for (const r of R_) { const m = Math.max(4, Math.round(n * r.len / total)); for (let i = 0; i < m; i++) drops.push({r, u: (i + .3 * Math.sin(i * 9)) / m, v: {art: .34, vein: .24, pa: .3, pv: .26, air: 0, gut: 0, urine: .12, nerve: .9, lymph: .10}[k] * (.7 * sz) / r.len, c: c(HUE[k]), z: {gut: .020, nerve: .017, air: .0065}[k] * sz || .0075 * sz, k, i, m, j: Math.sin(i * 7.3) * .0026 * sz, q: Math.cos(i * 5.1) * .0026 * sz}); } }
  if (drops.length > MAXP) drops.length = MAXP;
}
const V = new THREE.Vector3(), O2 = new THREE.Color('#9be7ff'), CO = new THREE.Color('#a7adb8'), FEEL = new THREE.Color('#69f0ae');
function moveFlows(dt) {
  flows.visible = !!drops.length; if (!drops.length) return; const beat = U.uBeat.value, push = .35 + 1.9 * Math.max(0, 1 - Math.abs(beat - .33) / .2), sp = A.live;
  drops.forEach((d, i) => {
    let z = d.z, c = d.c;
    if (d.k === 'gut') { d.u = (A.food + (d.i / d.m) * .035) % 1; } else if (d.k === 'air') { const q = d.i / d.m, b = U.uBreath.value; d.u = A.inhale ? Math.min(1, b * 1.15 * (.35 + .65 * q) + q * .08) : Math.max(0, 1 - (1 - b) * 1.2 * (.4 + .6 * q)); c = A.inhale ? O2 : CO; } else if (d.k === 'nerve') { const back = sp === 'nerve' && A.stepN === 3; d.u += (back ? -1 : 1) * d.v * dt; c = back ? FEEL : d.c; } else d.u += d.v * dt * (d.k === 'art' || d.k === 'pa' ? push : 1) * A.speed;
    d.u -= Math.floor(d.u); at(d.r, d.u, V); if (d.j) { const s = A.cam ? A.cam.scale || 1 : 1; V.x += d.j * s; V.z += d.q * s; } FP[3 * i] = V.x; FP[3 * i + 1] = V.y; FP[3 * i + 2] = V.z; FC[3 * i] = c.r; FC[3 * i + 1] = c.g; FC[3 * i + 2] = c.b;
    if (sp === 'blood' && A.flowOn && d.k !== A.flowOn) z *= .5; if (A.cam) z *= A.cam.scale || 1; FZ[i] = z;
  });
  for (let i = drops.length; i < MAXP; i++) FZ[i] = 0; const g = flows.geometry; g.attributes.position.needsUpdate = g.attributes.color.needsUpdate = g.attributes.aZ.needsUpdate = true; g.setDrawRange(0, drops.length);
  flows.material.uniforms.uPx.value = A.cam ? R.domElement.height / (A.cam.ortho.top - A.cam.ortho.bottom) * 1.25 : R.domElement.height / 2 / Math.tan(persp.fov * Math.PI / 360) * 1.1;
}
// ---------- live processes
A.speed = 1; A.food = 0; A.stepN = 0; A.inhale = true;
const steps = () => { const p = PROC[A.live]; return A.sp === 'bird' && p.bird || p.steps; };
function liveLit() {
  if (A.live === 'hormone') { const h = HORMONES[A.live_k], g = new RegExp(h[1], 'i'), z = h[2].map(x => new RegExp(x, 'i')), late = A.stepN; return (pk, n) => pk !== 'muscles' && !/arter|vein/i.test(n) && (late ? z.some(q => q.test(n)) : g.test(n)); }
  const s = steps()[A.stepN], re = s && s[2] ? new RegExp(s[2], 'i') : null; return (pk, n) => !!re && re.test(n) && !/arter|vein|node of/i.test(n);
}
async function startLive(k, quiet) {
  unselect(); if (!quiet && !A.live) A.before = {...A.layers}; A.live = k; A.stepN = 0; A.stepT = 0; A.food = 0; const P = PROC[k]; drawLive(); $('livebox').hidden = false;
  if (!quiet) tip(t('Loading…', 'लोड हो रहा है…')); const want = P.packs.filter(x => IDX.packs[A.sp + '/' + x]); if (k === 'urine' || k === 'digest' || k === 'heart' || k === 'blood') want.push('bones');
  for (const x of names) if (!want.includes(x)) A.layers[x] = 0; await Promise.all(want.map(x => setLayer(x, x === 'heart' && k !== 'heart' && k !== 'blood' ? 1 : x === 'heart' ? 2 : 1, true)));
  if (A.live !== k) return; if (!quiet) tip(''); if (k === 'hormone') setHormone(A.live_k); else { drawBox(); fill(); paint(); }
  if (!A.cam && !quiet) { if (k === 'heart' && A.packs.heart) { const b = new THREE.Box3(); A.packs.heart.box.forEach((q, i) => b.union(bx(A.packs.heart, i))); frame(b.expandByScalar(.03 * RATE[A.sp][2])); } else if (/breath|digest|urine|hormone/.test(k) && A.sp === 'human') frame(new THREE.Box3(new THREE.Vector3(-.2, .82, -.1), new THREE.Vector3(.2, 1.7, .1))); else frame(); }
}
A.startLive = startLive;
function stopLive() { if (!A.live) return; A.live = null; drops = []; stopSay(); $('livebox').hidden = true; drawLive(); if (A.before) { const b = A.before; A.before = null; for (const k of names) A.layers[k] = b[k] || 0; if (!Object.values(A.layers).some(Boolean)) A.layers.bones = 2; } paint(); drawLayers(); }
A.stopLive = stopLive;
function centre(re) { const q = new RegExp(re, 'i'), s = new THREE.Vector3(); for (const p of Object.values(A.packs)) { if (p.pk === 'muscles') continue; const out = []; p.parts.forEach(([n], i) => { if (q.test(n) && !/arter|vein/i.test(n)) out.push(bx(p, i).getCenter(new THREE.Vector3())); }); if (out.length) return out.length > 3 ? [out.reduce((a, b) => a.add(b), s).multiplyScalar(1 / out.length)] : out; } return []; }
function setHormone(i) {
  A.live_k = i; A.stepN = 0; A.stepT = 0; const h = HORMONES[i], g = centre(h[1]), hc = U.uHeart.value; A.hroads = [];
  for (const a of g.slice(0, 2)) for (const z of h[2]) for (const b of centre(z).slice(0, 2)) { const c = new THREE.CatmullRomCurve3([a, a.clone().lerp(hc, .5), hc.clone(), hc.clone().lerp(b, .5), b]); A.hroads.push(mkRoad(c.getPoints(40).map(v => [v.x, v.y, v.z]))); }
  drawBox(); fill(); paint();
}
const hasGland = h => centre(h[1]).length && h[2].some(z => centre(z).length);
function drawLive() { $('live').innerHTML = Object.entries(PROC).filter(([k]) => !(k === 'lymph' && A.sp !== 'human') && !(k === 'digest' && A.sp === 'horse')).map(([k, p]) => `<button class="btn ${A.live === k ? 'on' : ''}" data-k="${k}">${p.icon} ${p.name[lang]}</button>`).join(''); $('live').querySelectorAll('button').forEach(b => { b.onclick = () => A.live === b.dataset.k ? stopLive() : startLive(b.dataset.k); }); }
function drawBox() {
  const P = PROC[A.live], [bpm, br] = RATE[A.sp], fast = A.fast || 0, box = $('livebox'); let mid;
  if (A.live === 'hormone') { const h = HORMONES[A.live_k]; mid = `<div class="row">${HORMONES.map((x, i) => hasGland(x) ? `<button class="btn ${i === A.live_k ? 'on' : ''}" data-h="${i}">${x[0]}</button>` : '').join('')}</div><p><span style="color:${h[3]}">●</span> <b>${h[0]}</b>: ${esc(h[4][lang])} → ${t('blood', 'खून')} → ${esc(h[6][lang])}.<br><small>${t('Released when', 'कब निकलता है')}: ${esc(h[5][lang])}</small></p>`; } else mid = `<p id="step">${esc(steps()[A.stepN][lang])}</p>`;
  const rate = /heart|blood|breath/.test(A.live); box.innerHTML = `<b>${P.icon} ${P.name[lang]}</b> ${rate ? `<small id="rate"></small>` : ''}${mid}<div class="row">${rate ? `<button class="btn ${A.speed < 1 ? 'on' : ''}" data-b="slow">🐢 ${t('Slow', 'धीमा')}</button><button class="btn ${fast ? 'on' : ''}" data-b="run">🏃 ${t('Exercise', 'व्यायाम')}</button>` : ''}${A.live !== 'hormone' ? `<button class="btn" data-b="next">⏭ ${t('Next step', 'अगला कदम')}</button>` : ''}<button class="btn" data-b="say">🔊 ${t('Listen', 'सुनें')}</button><button class="btn" data-b="stop">✕ ${t('Close', 'बंद करें')}</button></div>`;
  if (rate) $('rate').textContent = A.live === 'breath' ? t(`about ${Math.round(br * (fast ? 2.3 : 1))} breaths a minute, typical`, `लगभग ${Math.round(br * (fast ? 2.3 : 1))} साँस प्रति मिनट, आम तौर पर`) : t(`about ${Math.round(bpm * (fast ? 1.9 : 1))} beats a minute, typical`, `लगभग ${Math.round(bpm * (fast ? 1.9 : 1))} धड़कन प्रति मिनट, आम तौर पर`);
  const doit = {slow: () => { A.speed = A.speed < 1 ? 1 : .22; drawBox(); }, run: () => { A.fast = !A.fast; drawBox(); }, next: () => { A.hold = performance.now() + 9000; setStep((A.stepN + 1) % steps().length); }, say: () => { const h = HORMONES[A.live_k]; say(A.live === 'hormone' ? `${h[0]}. ${h[4][lang]}. ${h[5][lang]}. ${h[6][lang]}.` : steps()[A.stepN][lang]); }, stop: stopLive};
  box.querySelectorAll('[data-b]').forEach(b => { b.onclick = doit[b.dataset.b]; }); box.querySelectorAll('[data-h]').forEach(b => { b.onclick = () => setHormone(+b.dataset.h); }); const on = box.querySelector('[data-h].on'); if (on) on.parentNode.scrollLeft = on.offsetLeft - 80;
}
function setStep(n) {
  A.stepN = n; const s = steps()[n]; A.flowOn = s && s[3] || ''; if (A.live !== 'hormone' && $('step')) $('step').textContent = s[lang]; if (A.live === 'digest') A.food = n ? digCut()[n - 1] : 0; paint();
}
function digCut() { // where on the food road each organ begins, measured from the organ positions
  if (digCut.sp === A.sp) return digCut.v; const r = ROAD.gut[0], c = A.sp === 'human' ? [14, 42, 56, 70, 131] : A.sp === 'bird' ? [2, 21, 22, 24, 84] : A.sp === 'horse' ? [2, 14, 14, 14, 14] : [2, 14, 28, 42, 102]; digCut.sp = A.sp; return digCut.v = c.map(i => r.L[Math.min(i, r.L.length - 1)] / r.len); }
let phase = 0, bph = 0;
function tickLive(dt) {
  const [bpm, br] = RATE[A.sp], f = A.fast ? 1.9 : 1, slow = A.speed; phase += dt * bpm * f / 60 * slow; bph += dt * br * (A.fast ? 2.3 : 1) / 60 * slow; U.uBeat.value = phase % 1; const b = bph % 1; A.inhale = b < .42; U.uBreath.value = A.inhale ? .5 - .5 * Math.cos(b / .42 * Math.PI) : .5 + .5 * Math.cos((b - .42) / .58 * Math.PI); U.uT.value += dt; U.uFill.value = A.live === 'urine' ? (U.uT.value * .06) % 1 : .3;
  if (!A.live) return; A.stepT += dt; const n = steps().length;
  if (A.live === 'heart') { const p = U.uBeat.value, s = p < .17 ? 0 : p < .5 ? 1 : 2; if (slow < 1 ? s !== A.stepN : A.stepT > 5) { A.stepT = 0; if (!(A.hold > performance.now())) setStep(slow < 1 ? s : (A.stepN + 1) % n); } } else if (A.live === 'breath') { if (A.sp !== 'bird') { const s = A.inhale ? 0 : 1; if (s !== A.stepN) setStep(s); } else if (A.stepT > 7) { A.stepT = 0; setStep((A.stepN + 1) % n); } } else if (A.live === 'digest') { A.food += dt * .022; if (A.food >= 1) A.food = 0; const c = digCut(); let s = 0; while (s < 5 && A.food >= c[s]) s++; if (s !== A.stepN && s < n) { A.stepN = s; if ($('step')) $('step').textContent = steps()[s][lang]; paint(); } } else if (A.live === 'hormone') { const s = Math.floor(A.stepT / 3) % 2; if (s !== A.stepN) { A.stepN = s; paint(); } } else if (A.stepT > 7.5) { A.stepT = 0; if (!(A.hold > performance.now())) setStep((A.stepN + 1) % n); }
}
// ---------- search
let ALL = null;
function openFind() {
  $('find').hidden = false; $('q').placeholder = t('Bone, muscle, organ, nerve…', 'हड्डी, मांसपेशी, अंग, नस…'); $('q').value = ''; ALL = [];
  for (const pk of names) { const m = IDX.packs[A.sp + '/' + pk]; if (m) m.p.forEach((p, i) => { const c = cName(pk, i); ALL.push([pk, i, c.en, c.hi, (c.en + ' ' + c.hi).toLowerCase()]); }); }
  listAll(''); $('q').focus();
}
function listAll(q) { const w = q.toLowerCase().split(/\s+/).filter(Boolean), r = ALL.filter(a => w.every(x => a[4].includes(x))); $('list').innerHTML = `<small>${r.length} ${t('parts', 'भाग')}</small>` + r.slice(0, 150).map(a => `<button data-a="${a[0]}|${a[1]}">${esc(a[2])}<small>${LAYERS[a[0]][lang]} · ${esc(a[3])}</small></button>`).join(''); $('list').querySelectorAll('button').forEach(b => { b.onclick = async () => { const [pk, i] = b.dataset.a.split('|'); $('find').hidden = true; stopLive(); tip(t('Loading…', 'लोड हो रहा है…')); A.only = false; try { await select(pk, +i, true); tip(''); } catch (e) { tip(t('This part could not load. Check the internet.', 'यह भाग लोड नहीं हुआ। इंटरनेट देखें।'), 4000); } }; }); }
$('q').oninput = e => listAll(e.target.value); $('fx').onclick = () => { $('find').hidden = true; }; $('bfind').onclick = openFind;
// ---------- top bar
function drawTop() { document.documentElement.lang = lang ? 'hi' : 'en'; $('species').innerHTML = Object.entries(SPECIES).map(([k, v]) => `<option value="${k}" ${k === A.sp ? 'selected' : ''}>${v[lang]}</option>`).join(''); $('blang').textContent = lang ? 'English' : 'हिंदी'; $('bcam').textContent = A.cam ? '✕ 📷' : innerWidth < 480 ? '📷' : '📷 ' + t('Camera', 'कैमरा'); }
$('species').onchange = e => { setSpecies(e.target.value, !!A.cam); if (A.cam) A.cam.force(e.target.value); };
$('blang').onclick = () => { lang = 1 - lang; if (store.get('lang') === 'hi' || !store.get('lang') || store.get('lang') === 'en') store.set('lang', lang ? 'hi' : 'en'); drawTop(); drawLayers(); drawLive(); if (A.live) drawBox(); if (A.sel) select(A.sel.pk, A.sel.i); if (A.cam) A.cam.draw(); if (!$('camask').hidden) askCam(); hint(); };
$('bcam').onclick = () => { if (A.cam) leaveCam(); else askCam(); };
const hint = () => { if (!A.cam) tip(t('Tap any part to know it. Tap a layer again to make it see-through.', 'किसी भी भाग पर टैप करें। परत पर दोबारा टैप करने से पारदर्शी होती है।'), 6000); };
function askCam() {
  const d = $('camask'); d.hidden = false; d.firstElementChild.innerHTML = `<button class="btn x" aria-label="Close">✕</button><h2>📷 ${t('See inside with the camera', 'कैमरे से अंदर देखें')}</h2><p>${t('Live view: point it at a person, dog, cat, horse or bird, with the whole body in view. The skeleton or organs appear on the body and move with it.', 'लाइव: कैमरा इंसान, कुत्ते, बिल्ली, घोड़े या पक्षी पर रखें, पूरा शरीर दिखे। शरीर पर कंकाल या अंग दिखेंगे और उसके साथ हिलेंगे।')}</p>
  <button class="btn pri" data-c="environment">🔙 ${t('Back camera', 'पीछे का कैमरा')}</button><button class="btn pri" data-c="user">🤳 ${t('Front camera', 'आगे का कैमरा')}</button>
  <p><small>${t('A camera cannot see inside a body. This is a teaching model placed on the body, not a scan or a medical test. The video stays on this phone.', 'कैमरा शरीर के अंदर नहीं देख सकता। यह शरीर पर बैठाया गया सीखने का मॉडल है, स्कैन या मेडिकल जाँच नहीं। वीडियो इसी फ़ोन में रहता है।')}</small></p>`;
  d.querySelector('.x').onclick = () => { d.hidden = true; }; d.querySelectorAll('[data-c]').forEach(b => { b.onclick = () => enterCam(b.dataset.c); });
}
async function enterCam(kind, file) { $('camask').hidden = true; unselect(); if (A.cam) A.cam.stop(); await cameraMode(A, {U, R, body, kind, file, t, tip, $, setSpecies, resize, drawTop}); drawTop(); }
A.enterCam = enterCam;
function leaveCam() { if (A.cam) A.cam.stop(); A.cam = null; U.uB.value.forEach(m => m.identity()); U.uFlat.value = 0; $('camrow').hidden = true; $('layers').hidden = false; drawTop(); resize(); frame(); hint(); tip(''); }
A.leaveCam = leaveCam;
// ---------- draw loop
function resize() { const c = A.cam, d = Math.min(devicePixelRatio || 1, c ? 1.5 : 2); if (c) { const k = Math.min(1, 1280 / Math.max(c.w, c.h) * (d > 1 ? 1 : .8)); R.setPixelRatio(1); R.setSize(Math.round(c.w * k), Math.round(c.h * k), false); } else { R.setPixelRatio(d); R.setSize(innerWidth, innerHeight, false); persp.aspect = innerWidth / innerHeight; const lift = innerWidth < 800 ? .045 : .05; persp.setViewOffset(innerWidth, innerHeight, 0, innerHeight * lift, innerWidth, innerHeight); persp.updateProjectionMatrix(); } }
addEventListener('resize', () => resize());
let last = performance.now();
function loop(now) {
  requestAnimationFrame(loop); const dt = Math.min(.05, (now - last) / 1000); last = now; if (document.hidden) return;
  if (fly) { fly.k = Math.min(1, fly.k + dt * 2.2); const e = 1 - (1 - fly.k) ** 3; persp.position.lerpVectors(fly.a, fly.b, e); ctl.target.lerpVectors(fly.c, fly.d, e); if (fly.k >= 1) fly = null; }
  tickLive(dt); if (A.cam) { A.cam.tick(now, dt); moveFlows(dt); R.render(scene, A.cam.ortho); if (A.shot) { const s = A.shot; A.shot = null; s(); } } else { ctl.update(); moveFlows(dt); R.render(scene, persp); }
}
(async () => {
  try { IDX = await (await fetch(D + 'index.json')).json(); } catch (e) { tip('Could not load. Check the internet and open the page again.'); return; }
  Object.assign(J, IDX.joints); U.uPal.value = IDX.mats.map(m => { const c = COLOR[m] || 'cccccc'; return new THREE.Vector3(...[0, 2, 4].map(k => parseInt(c.slice(k, k + 2), 16) / 255)); });
  drawTop(); resize(); tip(t('Loading the skeleton…', 'कंकाल लोड हो रहा है…')); await setSpecies(SPECIES[qs.get('sp')] ? qs.get('sp') : 'human'); drawTop(); drawLive(); window.__body_ok = 1; hint(); requestAnimationFrame(loop);
  const m = qs.get('m'); if (m === 'cam') askCam(); else if (m === 'live') startLive(PROC[qs.get('k')] ? qs.get('k') : 'heart'); else if (m === 'find') openFind(); else if (LAYERS[m]) setLayer(m, 2);
})();
{ const b = document.createElement('button'); b.className = 'btn'; b.textContent = 'ℹ️'; b.setAttribute('aria-label', 'About'); $('top').insertBefore(b, $('blang')); b.onclick = () => { const d = $('about'); d.hidden = false; d.firstElementChild.innerHTML = `<button class="btn x" aria-label="Close">✕</button><h2>${t('About Body Lens', 'बॉडी लेंस के बारे में')}</h2><p>${t('For learning only. It is not a medical device and cannot find any disease. Human model: adult male. Blood is drawn blue in veins only to tell it apart. The bird, the ear bones, the inner ear and the spinal cord are simple ORINNCO drawings. Organs of the cat and horse are fitted from the dog model.', 'सिर्फ सीखने के लिए। यह मेडिकल उपकरण नहीं है और बीमारी नहीं बता सकता। इंसान का मॉडल: वयस्क पुरुष। शिराओं का नीला रंग सिर्फ पहचान के लिए है। पक्षी, कान की हड्डियाँ, अंदरूनी कान और स्पाइनल कॉर्ड ORINNCO के सरल चित्र हैं। बिल्ली और घोड़े के अंग कुत्ते के मॉडल से बैठाए गए हैं।')}</p>
  <p><small>3D data: BodyParts3D, © The Database Center for Life Science, CC BY 4.0 (CC BY-SA 2.1 Japan). Z-Anatomy, the open source atlas of anatomy, CC BY-SA 4.0. Cranial nerves and foramina: University of Dundee, CAHID, CC BY 4.0. Horse skeleton: Diego Luján García, CC BY 4.0. Cat skeleton: westerly, CC BY 4.0, both prepared by Vetomy. Dog: dog-skeleton-3d (kazuse429-eng), with scans from Massey University, CC BY-SA 4.0; liver 3DVet_Printing and heart atugman, CC BY 4.0; brain atlas Johnson &amp; Barry, Cornell. Longer texts: Wikipedia, CC BY-SA. ORINNCO joined, simplified, renamed and recoloured the models; the files in <a href="data/index.json">/body/data</a> are shared under <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>. Camera detection: MediaPipe, Apache 2.0.</small></p>`; d.querySelector('.x').onclick = () => { d.hidden = true; }; }; }
