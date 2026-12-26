// ORINNCO Body Lens camera: finds a person or an animal in the picture and puts the 3D body on it. Runs only on this device.
import {OrthographicCamera, Matrix4, Vector3} from 'three';
const MP = 'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.21';
const CLASS = {3: 'bird', 8: 'cat', 10: 'horse', 12: 'dog', 13: 'horse', 15: 'human', 17: 'horse'}, KIND = {10: ['cow', 'गाय'], 17: ['sheep', 'भेड़']};
let vision = null, pose = null, seg = null;
async function make(cls, opt) { for (const delegate of ['GPU', 'CPU']) try { return await cls.createFromOptions(vision.files, {...opt, baseOptions: {...opt.baseOptions, delegate}}); } catch (e) { if (delegate === 'CPU') throw e; } return null; }
async function ready(what) {
  if (!vision) { const m = await import(MP + '/vision_bundle.mjs'); vision = {m, files: await m.FilesetResolver.forVisionTasks(MP + '/wasm')}; }
  if (what === 'seg' && !seg) seg = await make(vision.m.ImageSegmenter, {baseOptions: {modelAssetPath: 'models/animals.tflite'}, runningMode: 'VIDEO', outputCategoryMask: true, outputConfidenceMasks: false});
  if (what === 'pose' && !pose) pose = await make(vision.m.PoseLandmarker, {baseOptions: {modelAssetPath: 'models/pose.task'}, runningMode: 'VIDEO', numPoses: 1, minPoseDetectionConfidence: .5, minTrackingConfidence: .5});
}
const v3 = (x, y, z) => new Vector3(x, y, z), mid = (a, b) => a.clone().add(b).multiplyScalar(.5);
export async function camera(A, {U, R, body, kind, file, t, tip, $, setSpecies, resize, drawTop}) {
  const stage = $('stage'), vid = $('vid'), pic = $('photo'), B = U.uB.value; let stream = null, dead = false, src = vid, held = false;
  const C = {w: 640, h: 480, scale: 1, ortho: new OrthographicCamera(0, 1, 0, 1, -9999, 9999), tick() {}, force(sp) { C.want = sp; C.lost = 0; seen = null; lm = null; box = null; if (sp === 'human') need = 'pose'; }};
  let prof = null, off = [0, 0, 0, 0, 0], seen = null, lm = null, box = null, face = 1, flip = 1, need = 'seg', busy = false, tSeg = 0, tPose = 0, ts = 0, okAt = 0, cls = 0;
  const show = v => { body.visible = v; };
  C.stop = () => { dead = true; if (stream) stream.getTracks().forEach(x => x.stop()); vid.srcObject = null; vid.hidden = pic.hidden = true; stage.className = ''; body.visible = true; };
  C.toCanvas = (x, y, w, h) => { // screen point -> point in the drawn picture (object-fit cover or contain, front camera is mirrored)
    const k = (stage.classList.contains('photo') ? Math.min : Math.max)(w / C.w, h / C.h); let u = ((x - w / 2) / k + C.w / 2) / C.w; const v = ((y - h / 2) / k + C.h / 2) / C.h; if (stage.classList.contains('flip')) u = 1 - u; return [u, v]; };
  try {
    if (kind === 'photo') { const im = await createImageBitmap(file, {imageOrientation: 'from-image'}).catch(() => createImageBitmap(file)), k = Math.min(1, 1280 / Math.max(im.width, im.height)); pic.width = Math.round(im.width * k); pic.height = Math.round(im.height * k); pic.getContext('2d').drawImage(im, 0, 0, pic.width, pic.height); src = pic; C.w = pic.width; C.h = pic.height; stage.className = 'cam photo'; pic.hidden = false; vid.hidden = true; } else {
      tip(t('Allow the camera…', 'कैमरे की अनुमति दें…')); stream = await navigator.mediaDevices.getUserMedia({audio: false, video: {facingMode: kind, width: {ideal: 1280}, height: {ideal: 720}}}); if (dead) return; vid.srcObject = stream; vid.hidden = false; pic.hidden = true; await vid.play(); C.w = vid.videoWidth || 640; C.h = vid.videoHeight || 480; stage.className = 'cam' + (kind === 'user' ? ' flip' : '');
    }
  } catch (e) { if (stream) stream.getTracks().forEach(x => x.stop()); tip(kind === 'photo' ? t('This picture could not open. Try another one.', 'यह फोटो नहीं खुली। दूसरी चुनें।') : t('The camera did not open. Allow the camera for this site in the browser settings.', 'कैमरा नहीं खुला। ब्राउज़र सेटिंग में इस साइट को कैमरे की अनुमति दें।')); stage.className = ''; return; }
  const frame = () => { const o = C.ortho; o.left = 0; o.right = C.w; o.top = C.h; o.bottom = 0; o.near = -4 * C.w; o.far = 4 * C.w; o.position.set(0, 0, 0); o.updateProjectionMatrix(); };
  frame(); A.cam = C; U.uFlat.value = 1; show(false); resize();
  C.draw = () => {
    const row = $('camrow'); row.hidden = false; $('layers').hidden = true; const set = [['bones', '🦴 ' + t('Skeleton', 'कंकाल')], ['organs', '🫁 ' + t('Organs', 'अंग')], ['both', '🦴🫁 ' + t('Both', 'दोनों')], ['muscles', '💪 ' + t('Muscles', 'मांसपेशियाँ')], ['blood', '🩸 ' + t('Blood vessels', 'रक्तवाहिनियाँ')]].filter(([k]) => A.sp === 'human' || k !== 'muscles' && k !== 'blood');
    row.innerHTML = set.map(([k, n]) => `<button class="btn ${C.view === k ? 'on' : ''}" data-v="${k}">${n}</button>`).join('') + (kind === 'photo' ? '' : `<button class="btn ${held ? 'on' : ''}" data-v="hold">${held ? '▶️ ' + t('Go on', 'चालू करें') : '✋ ' + t('Hold still', 'रोकें')}</button><button class="btn" data-v="turn">🔄 ${t('Other camera', 'दूसरा कैमरा')}</button>`) + (A.sp !== 'human' ? `<button class="btn" data-v="flip">↔️ ${t('Turn head', 'सिर दूसरी ओर')}</button>` : '') + `<button class="btn" data-v="shot">📸 ${t('Save', 'सेव')}</button>`;
    row.querySelectorAll('button').forEach(b => { b.onclick = () => act(b.dataset.v); });
  };
  const VIEW = {bones: {bones: 2}, organs: {organs: 2, heart: 2, brain: 2}, both: {bones: 1, organs: 2, heart: 2, brain: 2}, muscles: {muscles: 2}, blood: {arteries: 2, veins: 2, heart: 2, bones: 1}};
  async function act(k) {
    if (k === 'flip') { flip = -flip; return; } if (k === 'turn') { C.stop(); A.cam = null; A.enterCam(kind === 'user' ? 'environment' : 'user'); return; }
    if (k === 'hold') { held = !held; if (held) vid.pause(); else vid.play(); C.draw(); return; }
    if (k === 'shot') { A.shot = save; return; }
    C.view = k; A.stopLive(); for (const x in A.layers) A.layers[x] = 0; C.draw(); for (const [p, v] of Object.entries(VIEW[k])) await A.setLayer(p, v, true); A.paint();
  }
  function save() { const c = document.createElement('canvas'); c.width = C.w; c.height = C.h; const g = c.getContext('2d'); if (stage.classList.contains('flip')) { g.translate(C.w, 0); g.scale(-1, 1); } g.filter = 'brightness(.72)'; g.drawImage(src, 0, 0, C.w, C.h); g.filter = 'none'; g.drawImage(R.domElement, 0, 0, C.w, C.h); g.setTransform(1, 0, 0, 1, 0, 0); g.font = `600 ${Math.round(C.h / 34)}px system-ui`; g.fillStyle = '#fff'; g.fillText('ORINNCO Body Lens · teaching model', 14, C.h - 14); c.toBlob(b => { const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'body-lens.jpg'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); }, 'image/jpeg', .9); }
  if (!C.view) act('bones');
  tip(t('Getting ready… the first time takes a little longer.', 'तैयार हो रहा है… पहली बार थोड़ा समय लगता है।'));
  try { await ready('seg'); await ready('pose'); } catch (e) { console.error(e); tip(t('The camera helper could not load. Check the internet and try again.', 'कैमरे का सहायक लोड नहीं हुआ। इंटरनेट देखें और फिर कोशिश करें।')); return; }
  if (dead) return; tip(t('Looking for a body… keep it still and fully in view.', 'शरीर ढूँढ रहा है… स्थिर रखें और पूरा शरीर दिखाएँ।'));
  // ---------- finding
  function doSeg(now) {
    ts = Math.max(ts + 1, now); let m = null; seg.segmentForVideo(src, ts, r => { const k = r.categoryMask; if (k) m = {d: k.getAsUint8Array().slice(), w: k.width, h: k.height}; }); if (!m) return;
    const n = {}; for (let i = 0; i < m.d.length; i++) { const c = m.d[i]; if (CLASS[c]) n[c] = (n[c] || 0) + 1; }
    let best = 0, bn = m.d.length * .012; for (const c in n) { let q = n[c]; if (+c === cls) q *= 1.6; if (C.want && CLASS[c] !== C.want && !(C.want !== 'human' && +c !== 15)) continue; if (q > bn) { bn = q; best = +c; } }
    if (!best) return; okAt = now; if (best !== cls) { cls = best; box = null; } const sp = C.want || CLASS[best]; if (sp !== A.sp) { setSpecies(sp, true).then(() => { C.draw(); drawTop(); }); }
    if (sp === 'human') { need = 'pose'; return; }
    const cx = new Float32Array(m.w), cy = new Float32Array(m.h), top = new Int32Array(m.w).fill(m.h); let tot = 0; const like = c => c === best || c !== 15 && CLASS[c] && C.want; for (let y = 0; y < m.h; y++) for (let x = 0; x < m.w; x++) if (like(m.d[y * m.w + x])) { cx[x]++; cy[y]++; tot++; if (y < top[x]) top[x] = y; }
    const cut = (a, f) => { let s = 0; for (let i = 0; i < a.length; i++) { s += a[i]; if (s > tot * f) return i; } return a.length; }, x0 = cut(cx, .012), x1 = cut(cx, .988) + 1, y0 = cut(cy, .008), y1 = cut(cy, .992) + 1, q = {x0: x0 / m.w * C.w, x1: x1 / m.w * C.w, y0: y0 / m.h * C.h, y1: y1 / m.h * C.h};
    const s = Math.max(1, Math.round((x1 - x0) * .3)), avg = (a, b) => { let k = 0, c = 0; for (let x = a; x < b; x++) if (top[x] < m.h) { k += top[x]; c++; } return c ? k / c : m.h; }, l = avg(x0, x0 + s), r = avg(x1 - s, x1), d = (r - l) / Math.max(1, y1 - y0); face += (Math.max(-1, Math.min(1, -d * 5)) - face) * .25; // the higher end is the head
    const bot = new Int32Array(m.w).fill(-1); for (let y = 0; y < m.h; y++) for (let x = 0; x < m.w; x++) if (like(m.d[y * m.w + x])) bot[x] = y;
    const med = (a, u, bad) => { const c = Math.round(x0 + (x1 - x0) * u), e = Math.max(1, Math.round((x1 - x0) * .05)), v = []; for (let x = Math.max(0, c - e); x <= Math.min(m.w - 1, c + e); x++) if (a[x] !== bad) v.push(a[x]); v.sort((i, j) => i - j); return v.length ? v[v.length >> 1] / m.h * C.h : null; };
    prof = {top: u => med(top, u, m.h), low: (a, b) => { let k = -1; for (let x = Math.round(x0 + (x1 - x0) * a); x < x0 + (x1 - x0) * b; x++) k = Math.max(k, bot[x] ?? -1); return k < 0 ? null : (k + 1) / m.h * C.h; }};
    if (box) for (const k in q) box[k] += (q[k] - box[k]) * .35; else { box = q; face = d > 0 ? -1 : 1; } seen = 'animal';
  }
  function doPose(now) {
    ts = Math.max(ts + 1, now); const r = pose.detectForVideo(src, ts), p = r.landmarks && r.landmarks[0]; if (!p || (p[11].visibility + p[12].visibility) / 2 < .35) { if (now - okAt > 1200) { lm = null; seen = null; if (C.want !== 'human') { need = 'seg'; cls = 0; } } return; }
    okAt = now; const q = p.map(o => ({p: v3(o.x * C.w, (1 - o.y) * C.h, -o.z * C.w * .75), v: o.visibility ?? 1})); if (lm) q.forEach((o, i) => { const e = lm[i], d = e.p.distanceTo(o.p) / C.h, k = Math.min(1, .35 + d * 14); e.p.lerp(o.p, kind === 'photo' ? 1 : k); e.v += (o.v - e.v) * .4; }); else lm = q; seen = 'human';
  }
  // ---------- placing
  const rest = k => v3(...A.J[k]), N = A.BN;
  const basis = (x, y) => { const Y = y.clone().normalize(), Z = x.clone().cross(Y).normalize(), X = Y.clone().cross(Z); return new Matrix4().makeBasis(X, Y, Z); };
  const place = (i, from, to, rot, sx, sy, sz, frameR) => { const F = frameR || new Matrix4(), Fi = F.clone().transpose(); B[i].makeTranslation(to.x, to.y, to.z).multiply(rot).multiply(new Matrix4().makeScale(sx, sy, sz)).multiply(Fi).multiply(new Matrix4().makeTranslation(-from.x, -from.y, -from.z)); };
  function human() {
    const p = i => lm[i].p, sh = mid(p(11), p(12)), hp = mid(p(23), p(24)), rs = mid(rest('shol'), rest('shor')), rh = mid(rest('hipl'), rest('hipr')), up = sh.clone().sub(hp), rl = rs.distanceTo(rh); let L_ = up.length();
    const sw = p(11).distanceTo(p(12)), rw = rest('shol').distanceTo(rest('shor')), side = p(11).clone().sub(p(12)); if (L_ < sw * .5) { up.set(0, sw * 1.35, 0); L_ = sw * 1.35; }
    const g = (L_ / rl + sw / rw) / 2, kx = Math.max(.7 * g, Math.min(1.25 * g, sw / rw)), ky = Math.max(.75 * g, Math.min(1.3 * g, L_ / rl)), T = basis(side, up); C.scale = g;
    const hs = p(23).clone().sub(p(24)), P = basis(hs.length() > sw * .25 ? hs : side, up), low = lm[23].v > .35 || lm[24].v > .35;
    place(N.chest, rs, sh, T, kx, ky, g); place(N.pelvis, rh, low ? hp : sh.clone().sub(up), low ? P : T, Math.max(.8 * g, Math.min(1.2 * g, hs.length() / rest('hipl').distanceTo(rest('hipr')))), ky, g);
    // head
    const e = mid(p(7), p(8)), re = mid(rest('earl'), rest('earr')), ex = p(7).clone().sub(p(8)), fw = p(0).clone().sub(e), rf = rest('nose').sub(re), hsz = Math.max(ex.length() / rest('earl').distanceTo(rest('earr')), fw.length() / rf.length() * .92, g * .8), hz = Math.min(hsz, g * 1.35), Z = fw.clone().normalize(), X = ex.clone().addScaledVector(Z, -ex.dot(Z)).normalize(), Y = Z.clone().cross(X), nod = Math.atan2(rf.y, rf.z), H = new Matrix4().makeBasis(X, Y, Z).multiply(new Matrix4().makeRotationX(nod)); place(N.head, re, e, H, hz, hz, hz);
    const limb = (i, a, b, A_, B_, vis, cross) => { const d0 = rest(b).sub(rest(a)), l0 = d0.length(), d1 = B_.clone().sub(A_), l1 = d1.length(); if (vis < .4 || l1 < 1) { B[i].makeTranslation(A_.x, A_.y, A_.z).multiply(new Matrix4().makeScale(1e-6, 1e-6, 1e-6)); return; } d0.normalize(); d1.normalize(); const w0 = d0.clone().applyMatrix4(new Matrix4().extractRotation(T)), ax = w0.clone().cross(d1), s = ax.length(), an = Math.atan2(s, w0.dot(d1)), Q = s > 1e-5 ? new Matrix4().makeRotationAxis(ax.divideScalar(s), an) : new Matrix4(), rot = Q.multiply(T), k = Math.max(.45, Math.min(1.8, l1 / l0 / g)) * g, st = new Matrix4().set(cross + (k - cross) * d0.x * d0.x, (k - cross) * d0.x * d0.y, (k - cross) * d0.x * d0.z, 0, (k - cross) * d0.x * d0.y, cross + (k - cross) * d0.y * d0.y, (k - cross) * d0.y * d0.z, 0, (k - cross) * d0.x * d0.z, (k - cross) * d0.y * d0.z, cross + (k - cross) * d0.z * d0.z, 0, 0, 0, 0, 1), f = rest(a); B[i].makeTranslation(A_.x, A_.y, A_.z).multiply(rot).multiply(st).multiply(new Matrix4().makeTranslation(-f.x, -f.y, -f.z)); };
    const V = i => lm[i].v; for (const [s, o] of [['l', 0], ['r', 1]]) { const f = mid(p(19 + o), p(17 + o)), hd = f.clone().sub(p(15 + o)).multiplyScalar(1.75).add(p(15 + o)); limb(N['uar' + s], 'sho' + s, 'elb' + s, p(11 + o), p(13 + o), V(13 + o), g); limb(N['far' + s], 'elb' + s, 'wri' + s, p(13 + o), p(15 + o), V(15 + o), g); limb(N['han' + s], 'wri' + s, 'han' + s, p(15 + o), hd, V(15 + o), g * .95); limb(N['thi' + s], 'hip' + s, 'kne' + s, p(23 + o), p(25 + o), V(25 + o), g); limb(N['shi' + s], 'kne' + s, 'ank' + s, p(25 + o), p(27 + o), V(27 + o), g); limb(N['foo' + s], 'ank' + s, 'toe' + s, p(27 + o), p(31 + o), V(31 + o), g); }
  }
  function animal() {
    const b = A.bounds(), s = b.getSize(v3()), c = b.getCenter(v3()), w = box.x1 - box.x0, h = box.y1 - box.y0, k = h / s.y, r = w / h, full = s.x / s.y, thin = s.z / s.y; let yaw = 0; if (r < full * .8) { let lo = 0, hi = 1.25; for (let i = 0; i < 12; i++) { const m = (lo + hi) / 2; full * Math.cos(m) + thin * Math.sin(m) > r ? lo = m : hi = m; } yaw = lo; }
    const f = (face >= 0 ? 1 : -1) * flip, wide = Math.max(.75, Math.min(1.35, r / (full * Math.cos(yaw) + thin * Math.sin(yaw)))); C.scale = k; const M = new Matrix4().makeTranslation((box.x0 + box.x1) / 2, C.h - (box.y0 + box.y1) / 2, 0).multiply(new Matrix4().makeScale(k * wide, k, k)).multiply(new Matrix4().makeRotationY(f > 0 ? -yaw : Math.PI + yaw)).multiply(new Matrix4().makeTranslation(-c.x, -c.y, -c.z)); // bend the model: back line, head and feet follow the outline of the real animal
    const z = A.zone, bend = Math.max(0, 1 - yaw / .9), sx = x => { const u = (x - b.min.x) / s.x; return f > 0 ? u : 1 - u; }, line = tops(), want = [0, 0, 0, 0, 0];
    if (prof && bend > 0) { const lim = x => Math.max(-.32, Math.min(.32, x)) * s.y * bend, dy = (x, rest) => { const y = prof.top(sx(x)); return y === null ? 0 : lim((C.h - y - (C.h - box.y1)) / k / s.y - (rest - b.min.y) / s.y); }; want[0] = dy(z.rx, line(z.rx)); want[1] = dy(z.cx, line(z.cx)); want[2] = dy(z.hx, line(z.hx)) - (z.bird ? 0 : .07 * s.y * bend); const ft = (a, e) => { const y = f > 0 ? prof.low(a, e) : prof.low(1 - e, 1 - a); return y === null ? 0 : lim((box.y1 - y) / k / s.y); }; want[3] = ft(.5, .95); want[4] = ft(.05, .5); }
    off = off.map((o, i) => !Number.isFinite(want[i]) ? o : o + (want[i] - o) * (kind === 'photo' ? .3 : .12)); B.forEach((x, i) => { x.copy(M); if (i < 5) x.multiply(new Matrix4().makeTranslation(0, off[i], 0)); });
  }
  let topsOf = null; const tops = () => { if (topsOf && topsOf.sp === A.sp) return topsOf.f; const bs = A.packs.bones ? A.packs.bones.box : [], f = x => { let y = -9; for (const q of bs) if (q[0] <= x + .01 && q[3] >= x - .01) y = Math.max(y, q[4]); return y > -9 ? y : A.bounds().max.y; }; topsOf = {sp: A.sp, f}; return f; };
  let said = '';
  C.tick = now => {
    if (dead) return; if (kind !== 'photo' && vid.videoWidth && (vid.videoWidth !== C.w || vid.videoHeight !== C.h)) { C.w = vid.videoWidth; C.h = vid.videoHeight; frame(); resize(); lm = null; box = null; }
    if (!held && !busy && (kind === 'photo' || vid.readyState >= 2)) { busy = true; try { if (need === 'pose') { if (now - tPose > (kind === 'photo' ? 400 : 30)) { tPose = now; doPose(now); } } else if (now - tSeg > (seen ? 140 : 260)) { tSeg = now; doSeg(now); } } catch (e) { console.error(e); } busy = false; }
    if (!held && seen === 'animal' && now - okAt > 1500) { seen = null; box = null; cls = 0; } const v = seen === 'human' ? lm && A.sp === 'human' : seen === 'animal' ? box && A.sp !== 'human' : false; if (v) seen === 'human' ? human() : animal(); show(!!v); C.on = !!v;
    const k = v ? 'ok' + A.sp + cls : 'no'; if (k !== said) { said = k; const K = KIND[cls]; tip(v ? A.sp === 'human' ? t('Found a person. Teaching model, not a scan. Tap a part for its name.', 'इंसान मिला। यह सीखने का मॉडल है, स्कैन नहीं। नाम के लिए भाग पर टैप करें।') : K ? t(`Looks like a ${K[0]}. Shown with the horse skeleton, the closest we have.`, `${K[1]} जैसा लगता है। सबसे मिलता-जुलता घोड़े का कंकाल दिखाया है।`) : t('Found. The skeleton is fitted to the outline. If the head is on the wrong side, tap "Turn head".', 'मिल गया। कंकाल शरीर की रूपरेखा पर बैठाया है। सिर उल्टी ओर हो तो "सिर दूसरी ओर" दबाएँ।') : t('Looking for a body… keep it still and fully in view.', 'शरीर ढूँढ रहा है… स्थिर रखें और पूरा शरीर दिखाएँ।'), v ? 7000 : 0); }
  };
}
