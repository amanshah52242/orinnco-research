// ORINNCO 3D lab extras: look inside, tap a part, part quiz, find the fault, molecule view, real results, daily care,
// teacher's own practical, full experiments, room view and languages.
// Everything here runs in the student's browser. The app server is never asked for anything. If this file cannot
// load, the 3D machine works exactly as before.
import {machine, faults} from './parts.js';
import {LANGS} from './lang.js';
const Q = new URL(import.meta.url).search, BASE = new URL('./', import.meta.url).href;
const store = {get(k) { try { return localStorage.getItem('orn_' + k); } catch (e) { return null; } }, set(k, v) { try { localStorage.setItem('orn_' + k, v); } catch (e) { /* private mode */ } }};
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const shuffle = a => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

const CSS = `
#xbar{position:absolute;z-index:6;top:10px;left:288px;right:12px;display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;padding-bottom:2px}
#xbar::-webkit-scrollbar{display:none}
body.exam #xbar button{display:none!important}
#xbar button,#xbar select{flex:none;white-space:nowrap;padding:7px 10px;border-radius:9px;border:1px solid #2b3550;background:rgba(15,23,42,.92);color:#e2e8ff;font:600 12px system-ui,sans-serif;cursor:pointer}
#xbar button.on{background:#38bdf8;color:#04111f;border-color:#38bdf8}#xbar select{width:104px}
body.sim #xbar{top:auto;bottom:10px;left:16px;right:314px}body.sim #ui{max-height:calc(100% - 74px)}body.sim #hint{display:none}body.sim #bench{padding-bottom:62px}
#xp{position:absolute;z-index:7;left:12px;top:12px;width:268px;max-height:calc(100% - 24px);overflow:auto;display:none;box-sizing:border-box;background:rgba(15,23,42,.96);border:1px solid #38bdf8;border-radius:12px;padding:11px 13px;font-size:13px;line-height:1.45}
#xp.wide{width:430px}#xp h4{margin:0 0 6px;color:#7dd3fc;font-size:15px;padding-right:36px;min-height:30px}#xp p{margin:6px 0}
#xp .x{position:absolute;right:8px;top:8px}#xp button{margin:5px 5px 0 0;padding:7px 10px;border-radius:8px;border:1px solid #38bdf8;background:#13203d;color:#e2e8ff;font-size:12.5px;cursor:pointer;text-align:left}
#xp button.sel{background:#38bdf8;color:#04111f}#xp button.good{background:#064e3b;border-color:#22c55e}#xp button.bad{background:#7f1d1d;border-color:#f87171}#xp button.full{display:block;width:100%}
#xp .info{padding:8px 10px;border-radius:8px;background:#13203d;margin-top:8px}#xp .info.good{background:#064e3b}#xp .info.bad{background:#7f1d1d}#xp .sm{color:#94a3b8;font-size:11.5px}
#xp input,#xp select,#xp textarea{width:100%;box-sizing:border-box;margin-top:3px;background:#0b1022;color:#e2e8ff;border:1px solid #2b3550;border-radius:7px;padding:7px;font:13px system-ui,sans-serif}#xp input[type=range]{padding:0}
#xp label{display:block;margin-top:8px}#xp canvas{position:static;width:100%;border-radius:9px;background:#060a1a;display:block}
body.x-on #ui,body.x-on #res{visibility:hidden}body.x-on.sim #bench,body.x-on.sim #benchbtn{visibility:hidden}
#xjob{position:absolute;z-index:6;left:50%;transform:translateX(-50%);top:56px;max-width:440px;background:#2a1f05;border:1px solid #fbbf24;color:#fde68a;border-radius:10px;padding:8px 12px;font:13px system-ui,sans-serif}
#xjob button{margin-left:6px;padding:6px 10px;border-radius:8px;border:0;background:#fbbf24;color:#1c1303;font-weight:700;cursor:pointer}
#xalert{position:absolute;z-index:5;left:50%;top:104px;transform:translateX(-50%);display:none;padding:7px 14px;border-radius:9px;background:#7f1d1d;color:#fff;font:700 13px system-ui,sans-serif;animation:xblink 1s infinite}
@keyframes xblink{50%{opacity:.45}}canvas.xshake{animation:xshake .12s infinite}@keyframes xshake{25%{transform:translate(4px,-2px)}75%{transform:translate(-4px,2px)}}canvas.xdark{filter:brightness(.35)}
#res{top:54px!important;max-height:calc(100% - 84px)!important}
@media (prefers-reduced-motion:reduce){#xalert,canvas.xshake{animation:none}}
@media (max-width:640px){#xbar,body.sim #xbar{top:auto;bottom:calc(27% + 25px);left:6px;right:6px}body.sim #xbar{bottom:calc(30% + 25px)}#xbar button,#xbar select{padding:9px 11px}
 #hint{display:none!important}#view{bottom:calc(30% + 72px)!important}body.sim #ui{max-height:36%}#res{top:auto!important;bottom:calc(27% + 70px)!important;max-height:58%!important;z-index:8!important}
 #bench{padding:14px 14px 130px!important}#bench .chip{padding:9px 12px;font-size:14px}#bench .card{padding:10px 12px}#bench button{padding:11px 14px;font-size:14px}
 body.sim:has(#bench:not([style*="none"])) #xbar,body.sim:has(#bench:not([style*="none"])) #tutor>*:not(#tfb){display:none!important}#benchbtn{top:auto!important;bottom:calc(30% + 72px)}
 #xp,#xp.wide{left:6px;right:6px;width:auto;top:auto;bottom:8px;max-height:52%}body.x-on #tutor,body.x-on #xbar{visibility:hidden}#xjob{top:auto;bottom:calc(30% + 72px);width:88%;box-sizing:border-box}
 body.x-on #xjob{display:none}#xalert{top:12px;width:80%;text-align:center}}
`;
// main body of machines that have other things beside them: centre x,y,z and half size x,y,z
const MB = {lcstack: [0, .72, 0, .45, .74, .4], gc: [0, .45, 0, .6, .45, .4], em: [-.3, 1.2, 0, .3, .95, .3], nmr: [0, .85, 0, .5, .8, .5], bioreactor: [0, .5, 0, .32, .48, .32], airlift: [0, .5, 0, .32, .48, .32], packedbed: [0, .5, 0, .32, .48, .32],
  membranebr: [0, .5, 0, .32, .48, .32], confocal: [0, .52, 0, .25, .5, .3], digital: [0, .52, 0, .25, .5, .3], nanodrop: [0, .3, 0, .25, .3, .3], afm: [0, .42, 0, .32, .34, .32], analyzer: [0, .5, 0, 1, .48, .5], ecg: [0, .7, 0, .36, .6, .3],
  xray: [-.4, 1.6, 0, .3, .5, .3], sonicator: [0, .55, 0, .25, .5, .25], geltank: [0, .16, 0, .58, .2, .3], vgel: [0, .28, 0, .3, .26, .2], pump: [0, .22, 0, .42, .2, .2], filterunit: [0, .5, 0, .26, .48, .26], texture: [0, .55, 0, .3, .5, .25],
  tff: [0, .5, 0, .5, .45, .3], burner: [0, .4, 0, .12, .42, .12], loop: [0, .4, 0, .12, .42, .12], needle: [0, .4, 0, .12, .42, .12], spraydryer: [0, .8, 0, .4, .75, .3], glovebox: [0, .95, 0, .95, .85, .42], still: [0, .45, 0, .35, .45, .2]};
const SB = {microscope: [0, 1.65, -.1, .5, 1.5, .5], centrifuge: [0, .75, 0, 1.3, .75, 1.3], spectrophotometer: [0, .62, 0, 1.2, .5, .75], micropipette: [0, 1.3, 0, .35, 1.1, .35], autoclave: [0, 1, 0, .85, .95, .85], gel: [0, .4, 0, 1.7, .4, .8],
  pcr: [0, .62, 0, 1.05, .6, .8], ecg: [1.6, 1.1, -.25, .5, .6, .35], xray: [0, 1.45, 2.4, .35, .55, .35]};
const T = {   // screen words: English, Hindi
  inside: ['🔍 Look inside', '🔍 अंदर देखें'], quiz: ['🧩 Part quiz', '🧩 पार्ट क्विज़'], fault: ['🛠️ Find the fault', '🛠️ खराबी ढूँढें'], mol: ['🧬 Molecule view', '🧬 अणु देखें'], real: ['🔥 Real results', '🔥 असली परिणाम'],
  care: ['🧽 Daily care', '🧽 रोज़ की देखभाल'], teach: ['👩‍🏫 Teacher', '👩‍🏫 टीचर'], exp: ['🧪 Full experiment', '🧪 पूरा प्रयोग'], room: ['📷 In my room', '📷 मेरे कमरे में'], full: ['⛶ Big screen', '⛶ बड़ी स्क्रीन'],
  tap: ['Tap a numbered part, on the machine or in the list.', 'नंबर वाले भाग पर टैप करें, मशीन पर या सूची में।'], spread: ['Pull the parts apart', 'भागों को अलग करें'], note: ['Arranged for learning. Not to scale.', 'सीखने के लिए सजाया गया है, असली माप में नहीं।'],
  viva: ['Viva question', 'वाइवा का सवाल'], vq: ['What is the work of the', 'इसका क्या काम है:'], show: ['Show answer', 'उत्तर देखें'], which: ['Which part does this?', 'यह काम कौन सा भाग करता है?'], right: ['Correct!', 'सही!'], wrong: ['Not this one. It is', 'यह नहीं। सही भाग है'],
  next: ['Next', 'आगे'], again: ['Play again', 'फिर खेलें'], score: ['Your score', 'आपका स्कोर'], problem: ['The machine has a problem', 'मशीन में खराबी है'], tapbad: ['Which part is the cause? Tap it.', 'खराबी किस भाग में है? उस पर टैप करें।'],
  fixq: ['What will you do?', 'आप क्या करेंगे?'], fixed: ['Repaired. Well done!', 'ठीक हो गया। बहुत बढ़िया!'], notfix: ['That can harm you or the machine. Try again.', 'इससे आपको या मशीन को नुकसान हो सकता है। फिर कोशिश करें।'], another: ['Another fault', 'दूसरी खराबी'],
  order: ['Tap the steps in the right order.', 'कदमों को सही क्रम में टैप करें।'], early: ['Something else comes first.', 'इससे पहले कुछ और करना है।'], cdone: ['Machine cared for. This keeps results correct.', 'देखभाल पूरी हुई। इससे परिणाम सही रहते हैं।'],
  cal: ['Calibration practice', 'कैलिब्रेशन का अभ्यास'], calh: ['Move zero and slope until every reading matches its standard.', 'शून्य और स्लोप को तब तक बदलें जब तक हर रीडिंग स्टैंडर्ड से न मिले।'], zero: ['Zero', 'शून्य'], slope: ['Slope', 'स्लोप'], std: ['Standard', 'स्टैंडर्ड'], shows: ['shows', 'दिखाता है'],
  calok: ['Calibrated. All standards match.', 'कैलिब्रेट हो गया। सब स्टैंडर्ड मिल गए।'], close: ['Close', 'बंद करें'],
};
const JOURNEYS = [
  {id: 'dna', name: ['DNA test, from sample to band', 'डीएनए जाँच, सैंपल से बैंड तक'], steps: [['automated-dna-extractor--0', 'Take DNA out of the cells', 'कोशिका से डीएनए निकालें'], ['nanodrop-spectrophotometer--0', 'Check how much DNA you have and how pure it is', 'डीएनए की मात्रा और शुद्धता जाँचें'],
    ['sim/pcr', 'Copy the wanted piece of DNA', 'चाहे गए टुकड़े की नकलें बनाएँ'], ['sim/gel', 'Separate the copies by size', 'नकलों को आकार से अलग करें'], ['gel-documentation-system--0', 'Photograph the bands and give the result', 'बैंड की फ़ोटो लें और परिणाम दें']]},
  {id: 'blood', name: ['Blood sample to report', 'खून के सैंपल से रिपोर्ट तक'], steps: [['clinical-centrifuge--0', 'Separate serum from the blood cells', 'खून से सीरम अलग करें'], ['semi-automatic-biochemistry-analyzer--0', 'Measure a test in the serum', 'सीरम में जाँच करें'], ['electrolyte-analyzer--0', 'Measure sodium and potassium', 'सोडियम और पोटैशियम मापें']]},
  {id: 'bact', name: ['Find the bacteria', 'बैक्टीरिया पहचानें'], steps: [['sim/autoclave', 'Sterilise the medium', 'मीडियम को स्टेराइल करें'], ['inoculation-loop--0', 'Streak the sample on a plate', 'सैंपल को प्लेट पर स्ट्रीक करें'], ['bacterial-incubator--0', 'Let the colonies grow', 'कॉलोनी बढ़ने दें'],
    ['colony-counter--0', 'Count the colonies', 'कॉलोनी गिनें'], ['sim/microscope', 'Look at a Gram stain', 'ग्राम स्टेन देखें']]},
  {id: 'prot', name: ['Protein: extract, measure, identify', 'प्रोटीन: निकालें, मापें, पहचानें'], steps: [['homogenizer--0', 'Break the tissue', 'ऊतक को तोड़ें'], ['refrigerated-centrifuge--0', 'Remove the debris, keep it cold', 'कचरा हटाएँ, ठंडा रखें'], ['sim/spectrophotometer', 'Measure the concentration', 'सांद्रता मापें'],
    ['sds-page-apparatus--0', 'Separate the proteins by size', 'प्रोटीन को आकार से अलग करें'], ['western-blotting-system--0', 'Find one protein with an antibody', 'एंटीबॉडी से एक प्रोटीन पहचानें']]},
  {id: 'food', name: ['Food sample: full analysis', 'खाने के सैंपल की पूरी जाँच'], steps: [['analytical-balance--0', 'Weigh the sample', 'सैंपल तौलें'], ['moisture-analyzer--0', 'Measure moisture', 'नमी मापें'], ['kjeldahl-apparatus--0', 'Measure protein', 'प्रोटीन मापें'], ['soxhlet-extraction-apparatus--0', 'Measure fat', 'वसा मापें'], ['muffle-furnace--0', 'Measure ash', 'राख मापें']]},
];

export function start(L) {
  if (!L || !L.scene || document.getElementById('xbar')) return;
  const {THREE, scene, camera, renderer, controls, wrap, Tutor, Sound, X} = L, CFG = L.CFG, H = L.H, P = L.P || {}, sim = L.sim;
  const info = sim ? machine('sim:' + sim) : machine(CFG.id, CFG.kind, CFG.mode); if (!info) return;
  const cv = renderer.domElement, el = (t, id, html = '') => { const e = document.createElement(t); if (id) e.id = id; e.innerHTML = html; return e; };
  wrap.append(el('style', '', CSS)); if (sim) document.body.classList.add('sim');
  if (window.top === window || /[?&]app=1/.test(location.search)) { wrap.style.height = '100vh'; window.dispatchEvent(new Event('resize')); }
  const bar = el('div', 'xbar'), xp = el('div', 'xp'), alertBox = el('div', 'xalert'); wrap.append(bar, xp, alertBox);

  // ---------- language ----------
  let lang = store.get('lang') || 'en', HI = null;
  if (lang !== 'en' && !LANGS[lang]) lang = 'en';
  const t = k => T[k][lang === 'hi' ? 1 : 0], hi = () => lang === 'hi', nm = p => hi() ? p.hi : p.en, fn = p => hi() ? p.fhi : p.fen;
  const actOf = {}; if (CFG) CFG.steps.forEach(s => { actOf[s.text] = s.act; });
  function core(s, voice) {   // one English tutor sentence -> the chosen language, or null
    const D = LANGS[lang]; if (HI && HI[s]) return HI[s];
    if (hi()) {
      let m = s.match(/^Switch on the (.+) and let it finish its self-check\.$/); if (m) return `${m[1]} चालू करें और सेल्फ़-चेक पूरा होने दें।`;
      m = s.match(/^Collect the sample in the correct tube: (.+)$/); if (m) return `सही ट्यूब में सैंपल लें: ${m[1]}`;
      m = s.match(/^Set the speed to about (\S+) RPM/); if (m) return `स्पीड लगभग ${m[1]} RPM रखें।`; m = s.match(/^Set the volume to (\S+) µL/); if (m) return `मात्रा ${m[1]} µL रखें।`; m = s.match(/^Set the wavelength to about (\S+) nm/); if (m) return `तरंगदैर्ध्य लगभग ${m[1]} nm रखें।`;
    }
    const a = actOf[s]; return a && D[a] ? (voice || hi() ? D[a] : `${D[a]} \u2068(${s})\u2069`) : null;
  }
  function tr(s, voice) {
    if (lang === 'en' || !s) return s; const D = LANGS[lang]; let m;
    const c = core(s, voice); if (c) return c;
    if ((m = s.match(/^Step (\d+) of (\d+): ([\s\S]+)$/))) return `${D.step} ${m[1]}/${m[2]}: ${tr(m[3], voice)}`;
    if ((m = s.match(/^(✅ )?([\s\S]*?) ?Next: ([\s\S]+)$/)) && core(m[3], voice)) return `${m[1] || ''}${D.correct} ${hi() && HI && HI[m[2].replace(/^Correct\. /, '')] || ''} ${D.next} ${core(m[3], voice)}`;
    if ((m = s.match(/^(❌ )?Not yet\. First: ([\s\S]+)$/))) return `${m[1] || ''}${D.first} ${tr(m[2], voice)}`;
    if ((m = s.match(/^(💡 )?Hint[:.] /))) { const st = CFG && CFG.steps[Tutor.step]; if (st) return `${m[1] || ''}${D.hint} ${core(st.text, voice) || ''}`; return `${m[1] || ''}${D.hint} ${s.slice(m[0].length)}`; }
    if (/You completed every step|All steps done|Practical finished/.test(s)) return (/^(✅|🎉|💡)/.exec(s) || [''])[0] + ' ' + D.done;
    if (/^(❌ )?Stop! Never /.test(s)) return D.stop; if (/For .+ the protocol says/.test(s)) return D.badset + (voice ? '' : ' ' + s.replace(/^❌ /, ''));
    if ((m = s.match(/The run is complete\. Next: ([\s\S]+)$/))) return `${D.runend} ${D.next} ${tr(m[1], voice)}`;
    if (CFG && /^(👋 )?This is the /.test(s)) { const f = CFG.steps[0].text, h0 = hi() ? `यह ${CFG.name} है। पहले सैंपल चुनें, फिर बटनों से हर कदम खुद करें।` : CFG.name + '.'; return `${s.startsWith('👋') ? '👋 ' : ''}${h0}${/Step 1\. /.test(s) || !hi() ? ` ${D.step} 1: ${core(f, voice) || f}` : ''}`; }
    if (/Step 1\. /.test(s)) { const q = s.split('Step 1. ')[1]; return `${D.step} 1: ${tr(q, voice)}`; }
    return s;
  }
  window.__tr = s => tr(s, false).trim();
  window.__say = s => { const r = tr(s, true); return r === s || lang === 'en' ? {t: s, lang: 'en-IN'} : {t: r.trim(), lang: LANGS[lang].voice}; };
  async function setLang(l) {
    lang = l; store.set('lang', l); if (l === 'hi' && !HI) { try { HI = (await import('./hi.js' + Q)).HI; } catch (e) { HI = {}; } }
    if (L.LBL) document.querySelectorAll('#acts button').forEach(b => { const a = b.dataset.act, en = L.LBL[a]; b.textContent = l === 'en' ? en : en.split(' ')[0] + ' ' + LANGS[l][a]; });
    const tu = document.getElementById('tutor'); if (tu) tu.dir = l === 'ur' || l === 'ar' ? 'rtl' : 'ltr';
    Tutor.refresh(); drawBar(); if (mode) open(mode, true);
  }

  // ---------- inside view ----------
  const bx = sim ? SB[sim] : MB[CFG.arch] || (() => { const b = new THREE.Box3(); L.roots.forEach(r => b.expandByObject(r)); const c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3()).multiplyScalar(.5), mx = Math.max(s.x, s.y, s.z) * .28; return [c.x, Math.max(c.y, mx), c.z, Math.max(s.x, mx), Math.max(s.y, mx), Math.max(s.z, mx)]; })();
  const [cx, cy, cz, hx, hy, hz] = bx, big = Math.max(hx, hy, hz), n = info.parts.length;
  const roots = () => sim ? scene.children.filter(o => !o.isLight && !L.ground.includes(o) && o !== inner && o !== fx) : L.roots;
  const inner = new THREE.Group(), fx = new THREE.Group(); inner.position.set(cx, cy, cz); inner.visible = false; scene.add(inner, fx);
  const ghost = new THREE.MeshBasicMaterial({color: 0x7dd3fc, transparent: true, opacity: .07, depthWrite: false}), saved = new Map();
  function badge(i) {
    const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); g.fillStyle = '#fbbf24'; g.beginPath(); g.arc(32, 32, 29, 0, 7); g.fill(); g.fillStyle = '#1c1303'; g.font = 'bold 36px system-ui'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(i + 1, 32, 35);
    const s = new THREE.Sprite(new THREE.SpriteMaterial({map: new THREE.CanvasTexture(c), depthTest: false})); s.scale.setScalar(big * .17); s.renderOrder = 9; return s;
  }
  let nodes = null, dot = null, spread = 0;
  function buildInner() {
    if (nodes) return; const v = info.layout === 'v', tall = hy > hx * .7, w = Math.min(hx, hz) * .78;
    nodes = info.parts.map((p, i) => {
      const g = new THREE.Group(), m = new THREE.MeshStandardMaterial({color: parseInt(p.color, 16), roughness: .45, metalness: .15, emissive: 0x000000});
      const s = v ? Math.min(2 * hy / n * .74, w * 1.5) : info.layout === 'r' ? Math.min(hx, hy) * .5 : Math.min(2 * hx / n * (tall ? 1.35 : .8), hy * 1.3), W = v ? w : s * .5;
      const geo = {b: () => new THREE.BoxGeometry(v ? W * 1.15 : s * .8, s * (v ? .7 : 1), v ? W * .9 : s * .8), c: () => new THREE.CylinderGeometry(v ? W * .55 : s * .36, v ? W * .55 : s * .36, s, 28), h: () => new THREE.CylinderGeometry(s * .3, s * .3, v ? W * 2 : s * 1.15, 24).rotateZ(Math.PI / 2),
        s: () => new THREE.SphereGeometry(Math.min(s * .5, v ? W : s), 28, 18), t: () => v ? new THREE.TorusGeometry(W * .85, s * .2, 12, 40).rotateX(Math.PI / 2) : new THREE.TorusGeometry(s * .42, s * .12, 12, 36).rotateY(Math.PI / 2), d: () => v ? new THREE.CylinderGeometry(W, W, s * .4, 36) : new THREE.CylinderGeometry(s * .5, s * .5, s * .18, 32).rotateZ(Math.PI / 2)}[p.shape]();
      const mesh = new THREE.Mesh(geo, m); mesh.userData.i = i; const b = badge(i); b.position.set(v ? W * 1.15 : 0, v ? 0 : s * .85, v ? W * .6 : s * .3); g.add(mesh, b); g.userData = {mesh, m}; inner.add(g); return g;
    });
    if (info.layout === 'p') { dot = new THREE.Mesh(new THREE.SphereGeometry(big * .035, 14, 10), new THREE.MeshBasicMaterial({color: 0xfde047, depthTest: false})); dot.renderOrder = 8; inner.add(dot); }
    place();
  }
  function place() {
    const e = spread / 100; nodes.forEach((g, i) => { const f = n > 1 ? i / (n - 1) * 2 - 1 : 0;
      if (info.layout === 'v') g.position.set((i % 2 ? 1 : -1) * e * hx * .5, f * hy * (1 - 1 / n) * (1 + e * .45), 0);
      else if (info.layout === 'r') { const a = i / n * 6.283 + .5; g.position.set(Math.cos(a) * hx * .62 * (1 + e), Math.sin(a) * hy * .62 * (1 + e * .4), 0); }
      else g.position.set(f * hx * (1 - 1 / n) * (1 + e * .25), (i % 2 ? 1 : -1) * (e * Math.min(hy, hx) * .7 + (hy > hx * .7 ? hy * .2 : 0)), 0); });
  }
  let cam0 = null;
  function xray(on) {
    if (on) { buildInner(); roots().forEach(r => r.traverse(o => { if ((o.isMesh || o.isPoints) && !saved.has(o)) { saved.set(o, o.material); o.material = ghost; } })); }
    else { saved.forEach((m, o) => { o.material = m; }); saved.clear(); }
    if (on && !cam0) { cam0 = [camera.position.clone(), controls.target.clone()]; const d = big * (innerWidth < 640 ? 5.2 : 4.4), lift = innerWidth < 640 ? -big * .9 : 0, off = innerWidth < 640 ? 0 : -big * .45;
      controls.target.set(cx + off, cy + lift, cz); camera.position.set(cx + off + d * .28, cy + lift + d * .3, cz + d * .9); }
    if (!on && cam0) { camera.position.copy(cam0[0]); controls.target.copy(cam0[1]); cam0 = null; }
    inner.visible = on; if (!on) light(-1);
  }
  function light(i, c = 0x2563eb) { nodes && nodes.forEach((g, k) => g.userData.m.emissive.setHex(k === i ? c : 0)); }
  const ray = new THREE.Raycaster(), ptr = new THREE.Vector2(); let down = null, onPart = null;
  cv.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
  cv.addEventListener('pointerup', e => {
    if (!inner.visible || !onPart || !down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 7) return;
    const r = cv.getBoundingClientRect(); ptr.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); ray.setFromCamera(ptr, camera);
    const hit = ray.intersectObjects(nodes.map(g => g.userData.mesh))[0]; if (hit) onPart(hit.object.userData.i);
  });

  // ---------- effects ----------
  let smoke = null, smokeT = 0;
  function effect(kind, text) {
    stopFx(); if (kind === 'shake') cv.classList.add('xshake'); if (kind === 'dark') cv.classList.add('xdark');
    if (kind === 'smoke' || kind === 'leak') { const c = kind === 'smoke' ? 0x9ca3af : 0x38bdf8; smoke = {kind, items: Array.from({length: 22}, () => { const m = new THREE.Mesh(new THREE.SphereGeometry(big * (kind === 'smoke' ? .09 : .03), 8, 6), new THREE.MeshBasicMaterial({color: c, transparent: true, opacity: .4})); m.userData = {t: Math.random(), a: Math.random() * 6.28, r: Math.random()}; fx.add(m); return m; })}; }
    if (text) { alertBox.textContent = '⚠️ ' + text; alertBox.style.display = 'block'; } Sound.alarm();
  }
  function stopFx() { cv.classList.remove('xshake', 'xdark'); alertBox.style.display = 'none'; if (smoke) { smoke.items.forEach(m => { fx.remove(m); m.geometry.dispose(); m.material.dispose(); }); smoke = null; } }
  let last = 0, mol = null;
  function frame(now) {
    requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000); last = now;
    if (dot && inner.visible) { const k = now / 700 % n, a = nodes[Math.floor(k)].position, b = nodes[Math.min(n - 1, Math.floor(k) + 1)].position; dot.position.lerpVectors(a, b, k % 1); }
    if (smoke) smoke.items.forEach(m => { const u = m.userData; u.t = (u.t + dt * .5) % 1; const up = smoke.kind === 'smoke'; m.position.set(cx + Math.cos(u.a) * hx * u.r * (up ? .5 + u.t : 1), up ? cy + hy * (.6 + u.t * 1.6) : cy - hy * .2 - u.t * hy * .8, cz + Math.sin(u.a) * hz * u.r + (up ? 0 : hz)); m.material.opacity = .45 * (1 - u.t); });
    if (mol) mol(now / 1000);
  }
  requestAnimationFrame(frame);

  // ---------- panel ----------
  let mode = null;
  const say = s => { if (hi() || lang === 'en') Tutor.say(s, hi() ? 'hi-IN' : 'en-IN'); };
  function show(html, wide) { xp.className = wide ? 'wide' : ''; xp.innerHTML = `<button class="x" aria-label="${t('close')}">✕</button>` + html; xp.style.display = 'block'; xp.querySelector('.x').onclick = close; document.body.classList.add('x-on'); X.busy = true; }
  function close() { mode = null; mol = null; onPart = null; xp.style.display = 'none'; document.body.classList.remove('x-on'); X.busy = false; stopFx(); xray(false); drawBar(); }
  const listHtml = names => info.parts.map((p, i) => `<button data-p="${i}">${i + 1}${names ? '. ' + nm(p) : ''}</button>`).join('');
  const wire = cb => { onPart = cb; xp.querySelectorAll('[data-p]').forEach(b => { b.onclick = () => cb(+b.dataset.p); }); };
  const pages = {
    inside() {
      xray(true); show(`<h4>${t('inside')}</h4><p>${t('tap')}</p><div>${listHtml(true)}</div><div id="xi"></div><label>${t('spread')}<input type="range" id="xs" min="0" max="100" value="${spread}"></label><p class="sm">${t('note')}</p>`);
      document.getElementById('xs').oninput = e => { spread = +e.target.value; place(); };
      wire(i => { const p = info.parts[i]; light(i); Sound.click(); xp.querySelectorAll('[data-p]').forEach((b, k) => b.classList.toggle('sel', k === i));
        const box = document.getElementById('xi'); box.innerHTML = `<div class="info"><b>${nm(p)}</b><br>${fn(p)}.</div><p class="sm">${t('viva')}: ${t('vq')} ${nm(p)}?</p>`; box.scrollIntoView({block: 'nearest'}); say(`${nm(p)}. ${fn(p)}`); });
    },
    quiz() {
      xray(true); const qs = shuffle(info.parts.map((p, i) => i)).slice(0, 5); let k = 0, ok = 0;
      const ask = () => {
        light(-1); if (k >= qs.length) { show(`<h4>${t('quiz')}</h4><div class="info good"><b>${t('score')}: ${ok} / ${qs.length}</b></div><button id="xa">${t('again')}</button>`); document.getElementById('xa').onclick = () => pages.quiz(); onPart = null; ok === qs.length ? Sound.done() : Sound.ok(); return; }
        const p = info.parts[qs[k]]; show(`<h4>${t('quiz')} ${k + 1}/${qs.length}</h4><p>${t('which')}</p><div class="info"><b>${fn(p)}</b></div><div>${listHtml(false)}</div><div id="xi"></div>`); say(`${t('which')} ${fn(p)}`);
        wire(i => { onPart = null; const good = i === qs[k]; if (good) ok++; light(qs[k], 0x16a34a); good ? Sound.ok() : Sound.err();
          xp.querySelectorAll('[data-p]').forEach((b, j) => { b.onclick = null; if (j === qs[k]) b.classList.add('good'); else if (j === i) b.classList.add('bad'); });
          document.getElementById('xi').innerHTML = `<div class="info ${good ? 'good' : 'bad'}">${good ? t('right') : t('wrong')} <b>${nm(p)}</b></div><button id="xn">${t('next')} ▶</button>`; document.getElementById('xn').onclick = () => { k++; ask(); }; });
      }; ask();
    },
    fault() {
      const can = info.parts.map((p, i) => i).filter(i => faults[info.parts[i].id]);
      // Every machine gets a fault-finding activity. If no component-specific fault is
      // authored yet, use a safe generic instrument-level diagnostic rather than hiding the tool.
      const fallbackPart = info.parts.find(p => /control|display|power|motor/i.test((p.id || '') + ' ' + (p.en || ''))) || info.parts[0];
      if (!fallbackPart) {
        show(`<h4>${t('fault')}</h4><div class="info">${hi() ? 'इस मशीन के लिए अभी पार्ट डेटा उपलब्ध नहीं है।' : 'Part data for this machine is not available yet.'}</div>`);
        return;
      }
      const fallbackIndex = info.parts.indexOf(fallbackPart);
      const useGeneric = can.length === 0;
      let left = pages.fault.left && pages.fault.left.length ? pages.fault.left : shuffle(can.length ? can : [fallbackIndex]);
      const i = left.pop(); pages.fault.left = left;
      const p = info.parts[i], f = faults[p.id] || {
        id: 'generic-instrument-check', fx: 'alarm',
        en: 'The machine does not start or shows an unexpected error.',
        hi: 'मशीन चालू नहीं हो रही है या अनपेक्षित त्रुटि दिखा रही है।',
        fixen: 'Stop the run. Check the power supply and visible connections, then follow the manufacturer\'s troubleshooting guide or contact a trained technician.',
        fixhi: 'रन रोकें। बिजली की सप्लाई और दिखाई देने वाले कनेक्शन जाँचें। निर्माता की ट्रबलशूटिंग गाइड का पालन करें या प्रशिक्षित तकनीशियन से संपर्क करें.'
      };
      const tx = hi() ? f.hi : f.en; let miss = 0;
      xray(true); effect(f.fx, tx); show(`<h4>${t('fault')}</h4><p>${t('problem')}:</p><div class="info bad"><b>${tx}</b></div><p>${t('tapbad')}</p><div>${listHtml(true)}</div><div id="xi"></div>`); say(tx + '. ' + t('tapbad'));
      wire(j => {
        if (j !== i) { miss++; light(j, 0xb91c1c); Sound.err(); xp.querySelector(`[data-p="${j}"]`).classList.add('bad'); document.getElementById('xi').innerHTML = `<div class="info">${nm(info.parts[j])}: ${fn(info.parts[j])}.</div>`; return; }
        onPart = null; light(i, 0x16a34a); Sound.ok(); const other = shuffle(Object.values(faults).filter(q => q.id !== p.id)).slice(0, 1).map(q => hi() ? q.fixhi : q.fixen);
        const fix = hi() ? f.fixhi : f.fixen, opts = shuffle([fix, ...other, hi() ? 'इसे अनदेखा करके रन पूरा करें' : 'Ignore it and finish the run']);
        show(`<h4>${t('fault')}</h4><div class="info good">${nm(p)}</div><p>${t('fixq')}</p>${opts.map((o, k) => `<button class="full" data-o="${k}">${o}</button>`).join('')}<div id="xi"></div>`);
        xp.querySelectorAll('[data-o]').forEach(b => { b.onclick = () => { if (opts[+b.dataset.o] !== fix) { miss++; b.classList.add('bad'); Sound.err(); document.getElementById('xi').innerHTML = `<div class="info bad">${t('notfix')}</div>`; return; }
          b.classList.add('good'); stopFx(); Sound.done(); document.getElementById('xi').innerHTML = `<div class="info good">${t('fixed')} ${'⭐'.repeat(Math.max(1, 3 - miss))}</div><button id="xn">${t('another')} ▶</button>`; document.getElementById('xn').onclick = () => pages.fault(); }; });
      });
    },
    mol() {
      xray(false); const M = MOL[MOL_OF[info.tpl]]; show(`<h4>${t('mol')}</h4><canvas id="xc" width="800" height="440"></canvas><label>${M.s[hi() ? 1 : 0]}<input type="range" id="xv" min="0" max="100" value="50"></label><p>${M.c[hi() ? 1 : 0]}</p><p class="sm">${t('note')}</p>`, true);
      const c = document.getElementById('xc').getContext('2d'), v = document.getElementById('xv'), st = {}; let p0 = 0; mol = s => { const dt = p0 ? Math.min(.05, s - p0) : 0; p0 = s; c.clearRect(0, 0, 800, 440); M.d(c, s, +v.value / 100, st, dt); };
    },
    care() {
      xray(false); const right = info.care.map(x => x[hi() ? 1 : 0]), mix = shuffle(right.map((_, i) => i)); let k = 0;
      show(`<h4>${t('care')}</h4><p>${t('order')}</p>${mix.map(i => `<button class="full" data-o="${i}">${right[i]}</button>`).join('')}<div id="xi"></div>${info.cal ? `<button id="xk">🎯 ${t('cal')}</button>` : ''}`);
      xp.querySelectorAll('[data-o]').forEach(b => { b.onclick = () => { if (b.classList.contains('good')) return; if (+b.dataset.o !== k) { Sound.err(); document.getElementById('xi').innerHTML = `<div class="info bad">${t('early')}</div>`; return; }
        k++; b.classList.add('good'); b.textContent = `${k}. ${right[k - 1]}`; Sound.ok(); document.getElementById('xi').innerHTML = k === right.length ? `<div class="info good">${t('cdone')}</div>` : ''; if (k === right.length) Sound.done(); }; });
      if (info.cal) document.getElementById('xk').onclick = calib;
    },
    teach() {
      xray(false); if (!H) { show(`<h4>${t('teach')}</h4><p>${hi() ? 'इस मशीन का अपना तय प्रयोग है। टीचर का प्रैक्टिकल बाकी मशीनों पर बनाया जा सकता है।' : 'This machine has its own fixed experiments. A teacher’s practical can be made on the other machines.'}</p>`); return; }
      const s0 = H.samples[0], field = p => p.type === 'select' ? `<label>${esc(p.label)}<select data-k="${esc(p.key)}">${p.options.map(o => `<option>${esc(o)}</option>`).join('')}</select></label>` : `<label>${esc(p.label)} (${p.lo} - ${p.hi} ${esc(p.unit)})<input type="number" data-k="${esc(p.key)}" min="${p.lo}" max="${p.hi}" step="${p.step || 1}"></label>`;
      show(`<h4>${t('teach')}</h4><p><b>${hi() ? 'विद्यार्थी: टीचर का कोड यहाँ डालें' : 'Student: paste your teacher’s code'}</b></p><input id="xin" placeholder="ORN3D...."><button id="xuse">${hi() ? 'प्रैक्टिकल खोलें' : 'Open the practical'}</button><div id="xi"></div>
        <p style="margin-top:14px"><b>${hi() ? 'टीचर: अपना प्रैक्टिकल बनाएँ' : 'Teacher: make your own practical'}</b></p><label>${hi() ? 'सैंपल' : 'Sample'}<select id="xsmp">${H.samples.map(s => `<option>${esc(s)}</option>`).join('')}</select></label>${H.params.map(field).join('')}
        <label>${hi() ? 'विद्यार्थियों के लिए निर्देश' : 'Instruction for the class'}<textarea id="xnote" rows="2" maxlength="300"></textarea></label><button id="xmake">${hi() ? 'कोड बनाएँ' : 'Make the code'}</button><div id="xo"></div>`);
      const fill = () => H.params.forEach(p => { xp.querySelector(`[data-k="${CSS_esc(p.key)}"]`).value = (X.orig[document.getElementById('xsmp').value] || {})[p.key]; }); document.getElementById('xsmp').value = s0; fill(); document.getElementById('xsmp').onchange = fill;
      document.getElementById('xmake').onclick = () => {
        const tg = {}; for (const p of H.params) { const e = xp.querySelector(`[data-k="${CSS_esc(p.key)}"]`); if (p.type === 'select') tg[p.key] = e.value; else { const v = +e.value; if (e.value === '' || !(v >= p.lo && v <= p.hi)) { e.focus(); document.getElementById('xo').innerHTML = `<div class="info bad">${esc(p.label)}: ${p.lo} - ${p.hi}</div>`; return; } tg[p.key] = v; } }
        const code = 'ORN3D.' + b64(JSON.stringify({k: CFG.key, m: CFG.name, s: document.getElementById('xsmp').value, t: tg, n: document.getElementById('xnote').value.trim()}));
        document.getElementById('xo').innerHTML = `<p>${hi() ? 'यह कोड होमवर्क में भेजें:' : 'Send this code in the homework:'}</p><textarea id="xcode" rows="4" readonly>${code}</textarea>`; const c = document.getElementById('xcode'); c.focus(); c.select(); try { navigator.clipboard.writeText(code); } catch (e) { /* copy by hand */ } };
      document.getElementById('xuse').onclick = () => useCode(document.getElementById('xin').value);
    },
    exp() {
      xray(false); show(`<h4>${t('exp')}</h4><p>${hi() ? 'एक सैंपल को कई मशीनों से गुज़ारें। हर मशीन पूरी होने पर अगली खुलेगी।' : 'Take one sample through several machines. When you finish one, the next opens.'}</p>${JOURNEYS.map(j => `<button class="full" data-j="${j.id}"><b>${j.name[hi() ? 1 : 0]}</b><br><span class="sm">${j.steps.map(s => s[hi() ? 2 : 1]).join(' → ')}</span></button>`).join('')}`);
      xp.querySelectorAll('[data-j]').forEach(b => { b.onclick = () => go(b.dataset.j, 0, 0); });
    },
  };
  const CSS_esc = s => s.replace(/["\\]/g, '\\$&');
  const b64 = s => btoa(String.fromCharCode(...new TextEncoder().encode(s))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  function useCode(raw) {
    const box = document.getElementById('xi'), bad = m => { box.innerHTML = `<div class="info bad">${m}</div>`; Sound.err(); }; let d;
    try { const s = raw.trim().replace(/^ORN3D\./, '').replace(/-/g, '+').replace(/_/g, '/'); d = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(s), c => c.charCodeAt(0)))); } catch (e) { return bad(hi() ? 'यह कोड सही नहीं है। पूरा कोड कॉपी करें।' : 'This code is not valid. Copy the whole code.'); }
    if (!d || d.k !== CFG.key) return bad((hi() ? 'यह कोड इस मशीन का है: ' : 'This code is for: ') + esc(d && d.m));
    const okT = d.t && H.params.every(p => p.type === 'select' ? p.options.includes(d.t[p.key]) : typeof d.t[p.key] === 'number' && d.t[p.key] >= p.lo && d.t[p.key] <= p.hi);
    if (!H.samples.includes(d.s) || !okT) return bad(hi() ? 'यह कोड पुराना है। टीचर से नया कोड लें।' : 'This code is out of date. Ask for a new one.');
    H.targets[d.s] = d.t; loadVar(); L.smp.value = d.s; X.locked = d.s; L.reset(); close(); L.smp.disabled = true;
    job(`👩‍🏫 ${esc(String(d.n || '').slice(0, 300)) || (hi() ? 'टीचर का प्रैक्टिकल शुरू' : 'Your teacher’s practical')}`); Sound.done();
  }
  function calib() {
    const [unit, std, dp, tol] = info.cal, span = Math.max(...std) || 1, z0 = (Math.random() < .5 ? -1 : 1) * span * (.04 + Math.random() * .05), g0 = 1 + (Math.random() < .5 ? -1 : 1) * (.05 + Math.random() * .06), gmid = std.length > 1 ? 0 : 1;
    show(`<h4>🎯 ${t('cal')}</h4><p>${t('calh')}</p><div id="xt"></div><label>${t('zero')}<input type="range" id="xz" min="-100" max="100" step="0.5" value="0"></label><label>${t('slope')}<input type="range" id="xg" min="-100" max="100" step="0.5" value="0"></label><div id="xi"></div>`);
    let won = false; const upd = () => { const z = +document.getElementById('xz').value / 100 * span * .12, g = 1 + +document.getElementById('xg').value / 100 * .15; let all = true;
      document.getElementById('xt').innerHTML = std.map(s => { const r = (s * g0 + z0) * g + z, ok = Math.abs(r - s) <= tol; all = all && ok; return `<div class="info ${ok ? 'good' : ''}">${t('std')} ${s} ${unit} ${t('shows')} <b>${r.toFixed(dp)}</b> ${ok ? '✅' : ''}</div>`; }).join('');
      if (all && !won) { won = true; Sound.done(); document.getElementById('xi').innerHTML = `<div class="info good">${t('calok')}</div>`; } }; void gmid;
    document.getElementById('xz').oninput = upd; document.getElementById('xg').oninput = upd; upd();
  }

  // ---------- real results: a wrong setting is allowed and shows what it does ----------
  let VAR = null; if (H) X.orig = JSON.parse(JSON.stringify(H.targets));
  async function loadVar() { if (VAR || !H) return; try { VAR = await (await fetch(BASE + 'var/' + encodeURIComponent(CFG.key) + '.json' + Q)).json(); } catch (e) { VAR = {}; } }
  function worst(smp, vals) {
    let w = null; for (const p of H.params) { const a = vals[p.key], b = X.orig[smp][p.key]; const d = p.type === 'select' ? (a === b ? 0 : .5) : Math.abs(a - b) / ((p.hi - p.lo) || 1); const tol = p.type === 'select' ? 0 : Math.max(p.step || 1, (p.hi - p.lo) * .015) / ((p.hi - p.lo) || 1) + 1e-9; if (d > tol && (!w || d > w.d)) w = {p, a, b, d, hi: a > b}; } return w;
  }
  if (H) {
    X.result = (smp, vals) => { const w = worst(smp, vals); if (!w) return null; const list = VAR && VAR[smp] && VAR[smp][w.p.key]; if (!list || !list.length) return null;
      const v = w.p.type === 'select' ? list.find(x => x.v === w.a) || list[0] : list.reduce((m, x) => Math.abs(x.v - w.a) < Math.abs(m.v - w.a) ? x : m); const u = w.p.unit ? ' ' + w.p.unit : '';
      return {...v.r, notes: [`${esc(w.p.label)}: ${hi() ? 'आपने रखा' : 'you used'} ${esc(w.a)}${esc(u)}, ${hi() ? 'सही है' : 'the right value is'} ${esc(w.b)}${esc(u)}.`, v.v !== w.a ? `${hi() ? 'यह परिणाम लगभग इस मान का है' : 'This result is worked out for about'} ${esc(v.v)}${esc(u)}.` : '', ...(v.r.notes || [])].filter(Boolean)}; };
    X.onStart = vals => { if (!X.real) return; const w = worst(L.smp.value, vals); if (!w) return; const l = w.p.label.toLowerCase(), hot = /temp|volt|power|amplitude|current|heat|°c/.test(l + w.p.unit.toLowerCase()), fast = /speed|rpm|shak|stir|× ?g/.test(l + w.p.unit.toLowerCase());
      effect(hot && w.hi ? 'smoke' : fast && w.hi ? 'shake' : 'alarm', `${w.p.label}: ${w.a} ${w.p.unit}`); setTimeout(stopFx, 3500);
      if (hot && w.hi && P.sample) P.sample.traverse(o => { if (o.isMesh && o.material.color && !burnt.has(o)) { burnt.set(o, o.material.color.getHex()); o.material.color.lerp(new THREE.Color(0x3b1d0a), .75); } }); };
  }
  const burnt = new Map();
  X.onReset = () => { burnt.forEach((c, o) => o.material.color.setHex(c)); burnt.clear(); stopFx(); if (X.locked) { L.smp.value = X.locked; setTimeout(() => { L.smp.disabled = true; }, 0); } };

  // ---------- full experiments ----------
  let jobBox = null;
  function job(html) { if (jobBox) jobBox.remove(); jobBox = el('div', 'xjob', html); wrap.append(jobBox); return jobBox; }
  const go = (id, k, m) => { const j = JOURNEYS.find(x => x.id === id), key = j.steps[k][0]; location.href = BASE + (key.startsWith('sim/') ? key + '.html' : 'hands.html?c=' + key) + `#x=${id}.${k}.${m}`; if (key === (sim ? 'sim/' + sim : CFG.key)) setTimeout(() => location.reload(), 30); };
  const J = /^#x=([a-z]+)\.(\d+)\.(\d+)$/.exec(location.hash), jr = J && JOURNEYS.find(x => x.id === J[1]);
  if (jr && jr.steps[+J[2]]) {
    const k = +J[2], sofar = +J[3], s = jr.steps[k], i = () => hi() ? 1 : 0; const head = () => `🧪 <b>${jr.name[i()]}</b> ${k + 1}/${jr.steps.length}: ${s[1 + i()]}`; job(head()); let over = false;
    const end = m => { if (over) return; over = true; const tot = sofar + (m || 0); if (k + 1 < jr.steps.length) { job(`✅ ${head()} <button>${t('next')}: ${jr.steps[k + 1][1 + i()]} ▶</button>`).querySelector('button').onclick = () => go(jr.id, k + 1, tot); }
      else { job(`🏆 ${jr.name[i()]}: ${hi() ? 'पूरा प्रयोग सफल! गलतियाँ' : 'whole experiment complete! Mistakes'}: ${tot}`); Sound.done(); } };
    if (H) X.onFinish = end; else setInterval(() => { if (Tutor.finished && L.ready && L.ready()) end(0); }, 800);
  }

  // ---------- room view and big screen ----------
  let video = null; const bg0 = scene.background;
  async function room() {
    if (video) { video.srcObject.getTracks().forEach(x => x.stop()); video = null; scene.background = bg0; L.ground.forEach(o => { o.visible = true; }); drawBar(); return; }
    try { const s = await navigator.mediaDevices.getUserMedia({video: {facingMode: 'environment'}, audio: false}); video = document.createElement('video'); video.srcObject = s; video.playsInline = true; video.muted = true; await video.play();
      const tx = new THREE.VideoTexture(video); tx.colorSpace = THREE.SRGBColorSpace; const fit = () => { const a = wrap.clientWidth / wrap.clientHeight, b = video.videoWidth / video.videoHeight || 1; tx.repeat.set(Math.min(1, a / b), Math.min(1, b / a)); tx.offset.set((1 - tx.repeat.x) / 2, (1 - tx.repeat.y) / 2); }; fit(); addEventListener('resize', fit); scene.background = tx; L.ground.forEach(o => { o.visible = false; }); drawBar();
    } catch (e) { video = null; show(`<h4>${t('room')}</h4><p>${hi() ? 'कैमरा नहीं खुला। कैमरे की अनुमति दें, या मशीन को नई टैब में खोलकर फिर कोशिश करें। वीडियो केवल आपके फ़ोन में रहता है।' : 'The camera did not open. Allow the camera, or open the machine in a new tab and try again. The video stays on your phone.'}</p><button id="xw">${hi() ? 'नई टैब में खोलें' : 'Open in a new tab'} ↗</button>`); document.getElementById('xw').onclick = tab; }
  }
  const tab = () => window.open(BASE + (sim || CFG.simpage ? `sim/${sim || CFG.simpage}.html` : 'hands.html?c=' + CFG.key), '_blank', 'noopener');
  function full() { if (document.fullscreenElement) { document.exitFullscreen(); return; } const f = wrap.requestFullscreen; if (!f) { tab(); return; } f.call(wrap).then(() => { wrap.style.height = '100vh'; dispatchEvent(new Event('resize')); }).catch(tab); }
  const h0 = wrap.clientHeight; document.addEventListener('fullscreenchange', () => { if (!document.fullscreenElement && window.top !== window) { wrap.style.height = h0 + 'px'; } setTimeout(() => dispatchEvent(new Event('resize')), 60); });

  // ---------- toolbar ----------
  function open(m, keep) { if (mode === m && !keep) { close(); return; } if (m !== mode) { stopFx(); mol = null; onPart = null; } mode = m; mol = null; pages[m](); drawBar(); }
  function drawBar() {
    const list = ['inside', 'quiz', 'fault', ...(MOL_OF[info.tpl] ? ['mol'] : []), ...(H && H.params.length ? ['real'] : []), 'care', ...(H && H.params.length ? ['teach'] : []), 'exp', 'room', 'full'];
    const on = {real: X.real, room: !!video}, sc = bar.scrollLeft;
    bar.innerHTML = `<select aria-label="Language">${[['en', 'English'], ...Object.entries(LANGS).map(([k, v]) => [k, v.name])].map(([k, v]) => `<option value="${k}" ${k === lang ? 'selected' : ''}>🌐 ${v}</option>`).join('')}</select>` + list.map(k => `<button data-m="${k}" class="${mode === k || on[k] ? 'on' : ''}">${t(k)}</button>`).join('');
    bar.scrollLeft = sc; bar.querySelector('select').onchange = e => setLang(e.target.value);
    bar.querySelectorAll('[data-m]').forEach(b => { b.onclick = () => { const k = b.dataset.m; Sound.click(); if (k === 'room') room(); else if (k === 'full') full();
      else if (k === 'real') { X.real = !X.real; if (X.real) loadVar(); Tutor.tip(X.real ? (hi() ? 'असली परिणाम चालू: अब गलत सेटिंग भी चलेगी और उसका असर दिखेगा।' : 'Real results on: wrong settings are now allowed, and you will see what they do.') : (hi() ? 'असली परिणाम बंद: ट्यूटर गलत सेटिंग रोकेगा।' : 'Real results off: the tutor stops wrong settings.'), true); drawBar(); } else open(k); }; });
  }
  drawBar(); if (lang !== 'en') setLang(lang);
  window.__xready = true;
}

// ---------- molecule view: small drawings on a 800 x 440 canvas ----------
const circ = (c, x, y, r, f) => { c.fillStyle = f; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); };
const line = (c, x1, y1, x2, y2, s, w = 3) => { c.strokeStyle = s; c.lineWidth = w; c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke(); };
const txt = (c, s, x, y, f = '#cbd5e1', z = 22) => { c.fillStyle = f; c.font = `600 ${z}px system-ui,sans-serif`; c.fillText(s, x, y); };
const swarm = (st, n, mk) => st.a || (st.a = Array.from({length: n}, (_, i) => ({x: Math.random() * 760 + 20, y: Math.random() * 380 + 30, vx: Math.random() * 2 - 1, vy: Math.random() * 2 - 1, r: Math.random(), i, ...(mk ? mk(i) : {})})));
const drift = (p, k, dt, x0 = 10, x1 = 790, y0 = 10, y1 = 430) => { p.x += p.vx * k * dt; p.y += p.vy * k * dt; if (p.x < x0) { p.x = x0; p.vx = Math.abs(p.vx); } if (p.x > x1) { p.x = x1; p.vx = -Math.abs(p.vx); } if (p.y < y0) { p.y = y0; p.vy = Math.abs(p.vy); } if (p.y > y1) { p.y = y1; p.vy = -Math.abs(p.vy); } };
const MOL = {
  pcr: {s: ['Temperature: 40 to 100 °C', 'तापमान: 40 से 100 °C'], c: ['About 95 °C opens the two strands. Near 55 °C primers attach. At 72 °C Taq builds the new strands.', 'लगभग 95 °C पर दोनों धागे खुलते हैं। 55 °C के पास प्राइमर जुड़ते हैं। 72 °C पर Taq नए धागे बनाता है।'],
    d(c, s, v) { const T = 40 + v * 60, open = Math.max(0, Math.min(1, (T - 84) / 8)), ann = T < 67, ext = T >= 67 && T < 80, col = ['#ef4444', '#3b82f6', '#22c55e', '#eab308'], gap = 26 + (open || T < 80 && 1 ? 78 : 0) * (T < 80 ? 1 : open);
      for (let i = 0; i < 26; i++) { const x = 60 + i * 27, a = i * 7 % 4; line(c, x, 220 - gap, x, 220 - gap + 22, col[a], 7); line(c, x, 220 + gap, x, 220 + gap - 22, col[(a + 2) % 4], 7); }
      line(c, 50, 220 - gap, 745, 220 - gap, '#e2e8f0', 6); line(c, 50, 220 + gap, 745, 220 + gap, '#e2e8f0', 6); if (ann || ext) { const L = ext ? 130 + (s * 90 % 540) : 130; line(c, 50, 220 - gap + 30, 50 + L, 220 - gap + 30, '#f472b6', 9); line(c, 745, 220 + gap - 30, 745 - L, 220 + gap - 30, '#f472b6', 9); if (ext) { circ(c, 50 + L, 220 - gap + 24, 24, '#a78bfa'); circ(c, 745 - L, 220 + gap - 24, 24, '#a78bfa'); } }
      txt(c, `${Math.round(T)} °C  ${T >= 88 ? 'Denaturation' : ext ? 'Extension (Taq)' : ann ? 'Annealing (primers)' : 'Between steps'}`, 24, 40, '#fde047', 26); }},
  gel: {s: ['Voltage', 'वोल्टेज'], c: ['DNA is negative, so it moves to the red electrode. Short pieces pass the gel net faster.', 'डीएनए ऋण आवेश वाला है, इसलिए लाल इलेक्ट्रोड की ओर जाता है। छोटे टुकड़े जाली से तेज़ निकलते हैं।'],
    d(c, s, v, st, dt) { c.fillStyle = '#0f172a'; for (let i = 0; i < 150; i++) circ(c, i * 97 % 760 + 20, i * 53 % 360 + 50, 7, '#1e3a5f'); const a = st.a || (st.a = [40, 40, 90, 90, 170, 170].map((L, i) => ({x: 30, y: 85 + i * 58, L}))); a.forEach(p => { p.x += dt * (20 + v * 420) * (30 / (p.L + 20)); if (p.x > 790) a.forEach(q => { q.x = 30; }); c.strokeStyle = p.L < 50 ? '#22c55e' : p.L < 100 ? '#fbbf24' : '#f472b6'; c.lineWidth = 7; c.beginPath(); for (let k = 0; k <= p.L; k += 5) c.lineTo(p.x - k, p.y + Math.sin(k / 9 + s * 6) * 9); c.stroke(); }); txt(c, '−', 8, 36, '#94a3b8', 36); txt(c, '+', 765, 36, '#ef4444', 36); }},
  sed: {s: ['Speed (× g)', 'स्पीड (× g)'], c: ['Spinning pushes everything outward. Heavy, dense particles reach the bottom first and form the pellet.', 'घूमने से सब बाहर की ओर जाता है। भारी कण पहले तले पर पहुँचकर पेलेट बनाते हैं।'],
    d(c, s, v, st, dt) { line(c, 240, 20, 240, 330, '#7dd3fc', 5); line(c, 560, 20, 560, 330, '#7dd3fc', 5); line(c, 240, 330, 400, 430, '#7dd3fc', 5); line(c, 560, 330, 400, 430, '#7dd3fc', 5); swarm(st, 70, i => ({x: 255 + Math.random() * 290, y: 30 + Math.random() * 260, z: i % 3})).forEach(p => { const lim = 418 - (p.i % 9) * 7 - p.z * 34; p.y = Math.min(lim, p.y + dt * v * v * [260, 60, 4][p.z]); const w = p.y > 330 ? 145 * (430 - p.y) / 100 : 145; p.x += (Math.random() - .5) * 1.4; p.x = Math.max(400 - w, Math.min(400 + w, p.x)); circ(c, p.x, p.y, [11, 7, 4][p.z], ['#ef4444', '#fbbf24', '#93c5fd'][p.z]); }); txt(c, 'large', 600, 80, '#ef4444'); txt(c, 'medium', 600, 115, '#fbbf24'); txt(c, 'small', 600, 150, '#93c5fd'); if (v < .02) st.a = null; }},
  light: {s: ['Concentration', 'सांद्रता'], c: ['More molecules absorb more light, so less light reaches the detector. This is the Beer-Lambert law.', 'ज़्यादा अणु ज़्यादा रोशनी सोखते हैं, इसलिए डिटेक्टर तक कम रोशनी पहुँचती है। यही बीयर-लैम्बर्ट नियम है।'],
    d(c, s, v) { const A = v * 1.5, T = 10 ** -A; c.fillStyle = 'rgba(167,139,250,.14)'; c.fillRect(300, 60, 200, 320); c.strokeStyle = '#7dd3fc'; c.lineWidth = 4; c.strokeRect(300, 60, 200, 320); for (let i = 0; i < v * 70; i++) circ(c, 315 + i * 71 % 170, 78 + i * 47 % 285, 7, '#a78bfa'); circ(c, 60, 220, 34, '#fde047'); c.fillStyle = '#ef4444'; c.fillRect(700, 170, 40, 100);
      for (let i = 0; i < 26; i++) { const x = (s * 260 + i * 31) % 600 + 95, y = 130 + i * 43 % 180, stop = i / 26 > T ? 300 + i * 29 % 190 : 700; if (x < stop) circ(c, x, y, 6, '#fde047'); } txt(c, `A = ${A.toFixed(2)}   T = ${(T * 100).toFixed(0)}%`, 24, 36, '#fde047', 26); }},
  glow: {s: ['Exciting light', 'उत्तेजित करने वाली रोशनी'], c: ['A molecule absorbs one colour and gives back light of a longer wavelength.', 'अणु एक रंग सोखता है और ज़्यादा तरंगदैर्ध्य वाली रोशनी वापस देता है।'],
    d(c, s, v) { for (let i = 0; i < 12; i++) { const x = 300 + i % 4 * 75, y = 100 + Math.floor(i / 4) * 110, on = Math.sin(s * 3 + i * 2) > 1 - v * 2; circ(c, x, y, on ? 24 : 15, on ? '#4ade80' : '#334155'); if (on) { const r = (s * 160 + i * 20) % 150; c.strokeStyle = `rgba(74,222,128,${1 - r / 150})`; c.lineWidth = 3; c.beginPath(); c.arc(x, y, 24 + r, 0, 7); c.stroke(); } } for (let i = 0; i < v * 26; i++) circ(c, (s * 300 + i * 37) % 290, 70 + i * 61 % 310, 6, '#3b82f6'); }},
  col: {s: ['Flow or solvent strength', 'बहाव या सॉल्वेंट की ताकत'], c: ['Molecules that stick more to the column come out later. That is how a mixture separates.', 'जो अणु कॉलम से ज़्यादा चिपकते हैं वे देर से निकलते हैं। इसी से मिश्रण अलग होता है।'],
    d(c, s, v, st, dt) { c.fillStyle = '#0f1b33'; c.fillRect(60, 130, 680, 180); for (let i = 0; i < 90; i++) circ(c, 75 + i * 67 % 655, 145 + i * 41 % 155, 12, '#24385f'); const a = swarm(st, 48, i => ({x: 60 + Math.random() * 30, y: 150 + Math.random() * 140, z: i % 3})); a.forEach(p => { p.x += dt * (40 + v * 260) * [1, .62, .36][p.z] * (.8 + p.r * .4); circ(c, p.x, p.y, 8, ['#22c55e', '#fbbf24', '#f472b6'][p.z]); }); if (a.every(p => p.x > 820)) st.a = null; }},
  grow: {s: ['Temperature: 5 to 65 °C', 'तापमान: 5 से 65 °C'], c: ['Many body bacteria divide fastest near 37 °C. In the cold they are slow; too hot kills them.', 'शरीर के कई बैक्टीरिया 37 °C के पास सबसे तेज़ बढ़ते हैं। ठंड में धीमे होते हैं; ज़्यादा गर्मी मार देती है।'],
    d(c, s, v, st, dt) { const T = 5 + v * 60, rate = T > 46 ? 0 : Math.max(0, 1 - Math.abs(T - 37) / 30), a = st.a || (st.a = [{x: 400, y: 220, r: 0, a: 0}]); st.n = (st.n || 0) + dt * rate * a.length * .5; while (st.n > 1 && a.length < 170) { st.n--; const p = a[Math.floor(Math.random() * a.length)], q = Math.random() * 6.28; a.push({x: Math.max(20, Math.min(780, p.x + Math.cos(q) * 30)), y: Math.max(55, Math.min(420, p.y + Math.sin(q) * 24)), a: q}); } if (a.length >= 170 && rate) st.a = null;
      a.forEach(p => { c.save(); c.translate(p.x, p.y); c.rotate(p.a + Math.sin(s * 2 + p.x) * .1 * rate); c.fillStyle = T > 50 ? '#6b7280' : '#4ade80'; c.beginPath(); c.roundRect(-13, -6, 26, 12, 6); c.fill(); c.restore(); }); txt(c, `${Math.round(T)} °C   ${a.length} cells`, 24, 36, '#fde047', 26); }},
  kill: {s: ['Temperature: 20 to 140 °C', 'तापमान: 20 से 140 °C'], c: ['Moist heat at 121 °C unfolds the proteins, so microbes and even spores die.', '121 °C की नम गर्मी प्रोटीन को खोल देती है, जिससे रोगाणु और स्पोर भी मर जाते हैं।'],
    d(c, s, v) { const T = 20 + v * 120, u = Math.max(0, Math.min(1, (T - 60) / 61)); for (let k = 0; k < 3; k++) { c.strokeStyle = u > .95 ? '#6b7280' : '#4ade80'; c.lineWidth = 9; c.beginPath(); for (let i = 0; i < 60; i++) { const a = i * .55, r = 62 - i * .6, X0 = 150 + k * 250, x = X0 + Math.cos(a) * r * (1 - u) + (i * 3.6 - 105) * u, y = 235 + Math.sin(a) * r * (1 - u) + Math.sin(i * .8 + s * 5 + k) * 28 * u; i ? c.lineTo(x, y) : c.moveTo(x, y); } c.stroke(); } txt(c, `${Math.round(T)} °C  ${u > .95 ? 'proteins unfolded' : u > 0 ? 'unfolding' : 'folded, alive'}`, 24, 36, '#fde047', 26); }},
  ion: {s: ['More ions', 'ज़्यादा आयन'], c: ['Ions carry charge to the electrode. More ions change the voltage or current that the meter reads.', 'आयन इलेक्ट्रोड तक आवेश ले जाते हैं। ज़्यादा आयन होने पर मीटर का वोल्टेज या करंट बदलता है।'],
    d(c, s, v, st, dt) { c.fillStyle = 'rgba(56,189,248,.12)'; c.fillRect(0, 90, 800, 350); c.fillStyle = '#94a3b8'; c.fillRect(370, 0, 60, 250); circ(c, 400, 265, 52, '#bae6fd'); const m = Math.round(8 + v * 60); swarm(st, 70).slice(0, m).forEach(p => { drift(p, 90, dt, 15, 785, 105, 425); const neg = p.i % 2; circ(c, p.x, p.y, 13, neg ? '#3b82f6' : '#ef4444'); txt(c, neg ? '−' : '+', p.x - 7, p.y + 7, '#fff', 22); }); }},
  filter: {s: ['Pore size', 'छेद का आकार'], c: ['Particles bigger than the pores stay behind. Smaller ones and the liquid pass.', 'छेद से बड़े कण रुक जाते हैं। छोटे कण और तरल निकल जाते हैं।'],
    d(c, s, v, st, dt) { const gap = 12 + v * 44; for (let x = 0; x < 800; x += 80) { c.fillStyle = '#e2e8f0'; c.fillRect(x + gap / 2, 220, 80 - gap, 16); } swarm(st, 46, i => ({z: [6, 14, 24][i % 3], y: Math.random() * 190})).forEach(p => { const fit = p.z * 2 < gap, slot = Math.round(p.x / 80) * 80; if (fit && p.y > 130 && p.y < 240) p.x += (slot - p.x) * .12; p.y += dt * 90; if (!fit && p.y > 218 - p.z && p.y < 260) p.y = 218 - p.z - (p.i % 5) * 9; if (p.y > 450) { p.y = -10; p.x = Math.random() * 780 + 10; } circ(c, p.x, p.y, p.z, ['#93c5fd', '#fbbf24', '#ef4444'][p.i % 3]); }); }},
  lyse: {s: ['Force', 'बल'], c: ['Strong force tears the cell wall and the contents come out. Too much force also makes heat.', 'तेज़ बल कोशिका की दीवार फाड़ता है और अंदर की चीज़ें बाहर आती हैं। ज़्यादा बल गर्मी भी बनाता है।'],
    d(c, s, v) { for (let k = 0; k < 6; k++) { const x = 140 + k % 3 * 260, y = 130 + Math.floor(k / 3) * 190, br = Math.max(0, v * 1.5 - .3 - k * .1), j = v * 5; c.strokeStyle = br > 0 ? '#f87171' : '#4ade80'; c.lineWidth = 8; for (let i = 0; i < 8; i++) { const a = i * .785, o = br * 46; c.beginPath(); c.arc(x + Math.cos(a + .39) * o + Math.sin(s * 40 + i) * j, y + Math.sin(a + .39) * o, 58, a, a + .7); c.stroke(); } for (let i = 0; i < 10; i++) { const a = i * 2.4, r = (12 + i * 3) * (1 + br * 2.6); circ(c, x + Math.cos(a + s * .4) * r, y + Math.sin(a + s * .4) * r, 7, ['#fbbf24', '#a78bfa', '#38bdf8'][i % 3]); } } }},
  mass: {s: ['Field strength', 'क्षेत्र की ताकत'], c: ['Ions fly through a field. Light ions bend more than heavy ones, so they are sorted by m/z.', 'आयन क्षेत्र से गुज़रते हैं। हल्के आयन भारी से ज़्यादा मुड़ते हैं, इसलिए m/z से अलग होते हैं।'],
    d(c, s, v) { c.fillStyle = 'rgba(167,139,250,.13)'; c.fillRect(200, 40, 330, 360); [1, 2, 4].forEach((m, k) => { const col = ['#22c55e', '#fbbf24', '#ef4444'][k]; for (let i = 0; i < 9; i++) { const q = (s * .35 + i / 9) % 1, x = 30 + q * 740, u = Math.max(0, x - 200), y = 90 + Math.min(330, u * u / 330 * v * 1.1 / m); circ(c, x, y, 6 + k * 4, col); } }); txt(c, 'light', 20, 420, '#22c55e'); txt(c, 'medium', 100, 420, '#fbbf24'); txt(c, 'heavy', 215, 420, '#ef4444'); }},
  motion: {s: ['Temperature', 'तापमान'], c: ['Heat makes molecules move faster. In the cold they slow down, so samples keep longer.', 'गर्मी से अणु तेज़ चलते हैं। ठंड में धीमे हो जाते हैं, इसलिए सैंपल ज़्यादा दिन चलते हैं।'],
    d(c, s, v, st, dt) { swarm(st, 60).forEach(p => { drift(p, 15 + v * 520, dt); const r = 11; circ(c, p.x, p.y, r, v > .7 ? '#f87171' : v < .25 ? '#60a5fa' : '#38bdf8'); circ(c, p.x - 10, p.y + 8, 6, '#e2e8f0'); circ(c, p.x + 10, p.y + 8, 6, '#e2e8f0'); }); }},
  nmr: {s: ['Radio pulse', 'रेडियो पल्स'], c: ['Nuclei act like small magnets. A radio pulse tips them, and they give a signal as they return.', 'नाभिक छोटे चुंबक जैसे हैं। रेडियो पल्स उन्हें झुकाता है और लौटते समय वे सिग्नल देते हैं।'],
    d(c, s, v) { for (let k = 0; k < 10; k++) { const x = 90 + k % 5 * 155, y = 140 + Math.floor(k / 5) * 170, a = -1.571 + v * 1.5 * Math.cos(s * 4 + k * .3); circ(c, x, y, 22, '#a78bfa'); line(c, x - Math.cos(a) * 52, y - Math.sin(a) * 52, x + Math.cos(a) * 52, y + Math.sin(a) * 52, '#fde047', 6); circ(c, x + Math.cos(a) * 55, y + Math.sin(a) * 55, 9, '#ef4444'); } txt(c, 'B₀ ↑', 24, 40, '#7dd3fc', 28); }},
  xr: {s: ['Tube voltage (kVp)', 'ट्यूब वोल्टेज (kVp)'], c: ['Fast electrons hit tungsten. About 1% of their energy becomes X-rays, the rest becomes heat.', 'तेज़ इलेक्ट्रॉन टंगस्टन से टकराते हैं। लगभग 1% ऊर्जा एक्स-रे बनती है, बाकी गर्मी।'],
    d(c, s, v) { c.fillStyle = '#f97316'; c.fillRect(40, 130, 26, 80); c.fillStyle = '#94a3b8'; c.beginPath(); c.moveTo(600, 80); c.lineTo(690, 80); c.lineTo(690, 260); c.lineTo(540, 260); c.fill(); for (let i = 0; i < 18; i++) { const q = (s * (.4 + v) + i / 18) % 1; circ(c, 66 + q * 500, 150 + i % 5 * 11, 6, '#38bdf8'); } for (let i = 0; i < 3 + v * 9; i++) { const q = (s * .8 + i / 12) % 1; circ(c, 565 - q * (80 + i * 14 - 60), 200 + q * 230, 6, '#fde047'); } txt(c, 'e⁻', 260, 120, '#38bdf8', 26); txt(c, 'X-ray', 390, 400, '#fde047', 26); txt(c, `${Math.round(40 + v * 85)} kVp`, 24, 40, '#fde047', 26); }},
};
const MOL_OF = {}; Object.entries({pcr: 'cycler', gel: 'gel blot', sed: 'spin', light: 'spectro nano reader chem coag cuvet scatter ftir cd flameatom', glow: 'fluor immuno geldoc illum seq raman', col: 'lc gc cartridge tlc deion', grow: 'heatcab shakeheat bio airlift packed mbr growth petri anjar glovebox shake airs colony ident',
  kill: 'autoclave furnace burner loop', ion: 'ph cond isean gluco count', filter: 'vfilter tff dial hood funnel fume', lyse: 'homog hph sonic epor', mass: 'ms', motion: 'fridge bath hot mantle freeze desic spray moist stir calor soxhlet kjel fibre still osmo aw visc', nmr: 'nmr', xr: 'xray'}).forEach(([m, l]) => l.split(' ').forEach(x => { MOL_OF[x] = m; }));
export const _test = {MOL, MOL_OF, JOURNEYS, T};
