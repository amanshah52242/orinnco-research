"""Hands-on simulation for every Laboratory Tools machine (three.js, runs in the browser).

The student does the practical with their own hands:
- chooses the sample or task,
- presses the machine's actions (wear safety gear, switch on, open the lid, load, apply settings, start,
  read, clean ...) in the right order, or clicks the door and the screen on the 3D model,
- sets the machine as the protocol for that sample says (the right setting often depends on the sample,
  for example a water bath at 50 °C to keep agar molten but 65 °C to inactivate an enzyme),
- reads the result on the machine and gets a score.
The tutor checks every action, stops unsafe ones (opening a machine while it runs) and gives hints.
Realistic machine sounds come from core/labsound.py.

The 9 fully custom simulations in core/lab3d.py are still used for their machines.
The protocol settings for each sample are found by trying settings in the machine's own test model
(core/labtools_sim) and keeping the ones that give the best result, so the result shown is the
result the test model gives for those settings.
"""
import json
import re

import numpy as np
import streamlit as st
import streamlit.components.v1 as components

from core import labtools_3d, labtools_sim as sim
from core import labtools_sim2, labtools_sim3  # noqa: F401  (register test kinds)
from core.lab3d import EXTRA_VERSION, HEAD, THREE_VERSION
from core.labdata import BY_ID
from core.labsound import SOUND_JS, profile_for
from core.labtools_practical import conclusion
from core.labtools_tests import tests_for

HEIGHT = 560

# reuse the 3D model builders, actions and animation of the generic machine page
_B = labtools_3d.BODY
JS_BUILD = _B[_B.index("__COMMON__"):_B.index("// ---------- state + actions")]
JS_ACTIONS = _B[_B.index("// ---------- state + actions"):_B.index("const done = CFG.steps.map")]
JS_ANIM = _B[_B.index("// ---------- animation ----------"):_B.rindex("</script>")]


# ---------------------------------------------------------------------------------------------
# protocol settings for each sample
# ---------------------------------------------------------------------------------------------
_LEVEL = {"good": 2, "warn": 1}


def _score(res):
    return _LEVEL.get(res["verdict"][0], 0) - 0.02 * len(res["notes"])


def _decimals(step):
    s = f"{step:.6f}".rstrip("0").rstrip(".")
    return len(s.split(".")[1]) if "." in s else 0


def _snap(v, p):
    lo, hi, step = p["lo"], p["hi"], p["step"] or 1
    v = min(hi, max(lo, lo + round((v - lo) / step) * step))
    d = _decimals(step)
    v = round(float(v), d)
    return int(v) if d == 0 and float(v).is_integer() else v


def _numbers_in(text):
    return [float(x.replace("−", "-")) for x in re.findall(r"[−-]?\d+(?:\.\d+)?", text)]


def _grid(p, sample):
    if p["type"] == "select":
        return list(p["options"])
    lo, hi = p["lo"], p["hi"]
    pts = list(np.linspace(lo, hi, 25)) + [p["default"]] + [x for x in _numbers_in(sample) if lo <= x <= hi]
    if p.get("good"):
        pts += list(np.linspace(p["good"][0], p["good"][1], 5))
    return sorted({_snap(v, p) for v in pts}, key=float)


def _descend(vm, params, sample, vals, best, passes=2):
    """Improve one setting at a time (coordinate search)."""
    for _ in range(passes):
        improved = False
        for p in params:
            for v in _grid(p, sample):
                if v == vals[p["key"]]:
                    continue
                trial = dict(vals, **{p["key"]: v})
                sc = _score(sim.run_test(vm, sample, trial, 1))
                if sc > best + 1e-9:
                    best, vals, improved = sc, trial, True
        if not improved:
            break
    return vals, best


def _refine(vm, params, sample, vals, best):
    """Zoom in on each slider around its best value: the coarse grid can miss a narrow peak (e.g. lambda max 664 nm)."""
    for p in params:
        if p["type"] == "select":
            continue
        span = (p["hi"] - p["lo"]) / 12
        for _ in range(3):
            v0 = float(vals[p["key"]])
            for v in sorted({_snap(x, p) for x in np.linspace(max(p["lo"], v0 - span), min(p["hi"], v0 + span), 25)}, key=float):
                if v == vals[p["key"]]:
                    continue
                trial = dict(vals, **{p["key"]: v})
                sc = _score(sim.run_test(vm, sample, trial, 1))
                if sc > best + 1e-9:
                    best, vals = sc, trial
            span /= 6
    return vals, best


def _target(vm, params, sample):
    """Settings that give the best result for this sample.

    Start from the defaults and improve one setting at a time. Choices that only work together (for example
    the 100x objective needs immersion oil and a new focus) are found by also trying every combination of
    the dropdown settings, each with the sliders re-tuned."""
    vals = {p["key"]: (_snap(p["default"], p) if p["type"] == "slider" else p["default"]) for p in params}
    best = _score(sim.run_test(vm, sample, vals, 1))
    vals, best = _descend(vm, params, sample, vals, best)
    sels = [p for p in params if p["type"] == "select"]
    sliders = [p for p in params if p["type"] != "select"]
    combos = int(np.prod([len(p["options"]) for p in sels])) if sels else 0
    if best < 2 and 1 < combos <= 16:
        import itertools
        for combo in itertools.product(*[p["options"] for p in sels]):
            trial = dict(vals, **{p["key"]: o for p, o in zip(sels, combo)})
            sc = _score(sim.run_test(vm, sample, trial, 1))
            trial, sc = _descend(vm, sliders, sample, trial, sc, passes=1)
            if sc > best + 1e-9:
                best, vals = sc, trial
        vals, best = _descend(vm, params, sample, vals, best, passes=1)
    if best < 2:
        vals, best = _refine(vm, params, sample, vals, best)
    return vals


def _jsonable(x):
    if isinstance(x, dict):
        return {k: _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, np.generic):
        return x.item()
    return x


def _pack(vm, sample, res):
    met = res["metrics"][:4]
    return dict(line1=res["headline"][:22], line2=(str(met[0][1]) if met else "")[:22], headline=res["headline"],
                level=res["verdict"][0], verdict=res["verdict"][1], metrics=[[str(a), str(b)] for a, b in met],
                notes=list(res["notes"])[:3], conclusion=conclusion(vm, sample, res))


@st.cache_data(show_spinner=False, max_entries=400)
def hands_data(mid, ti):
    """Everything the hands-on page needs for one machine and test (cached)."""
    label, vm = tests_for(BY_ID[mid])[ti]
    setup = sim.setup(vm)
    params = [dict(key=p["key"], label=p["label"], type=p["type"], unit=p.get("unit", ""), lo=p.get("lo"), hi=p.get("hi"),
                   step=p.get("step"), options=p.get("options"), help=p.get("help", "")) for p in setup["params"]]
    targets, results = {}, {}
    for smp in setup["samples"]:
        t = _target(vm, setup["params"], smp)
        targets[smp] = t
        results[smp] = _pack(vm, smp, sim.run_test(vm, smp, t, 1))
    acts = [s["act"] for s in setup["steps"]]
    check = -1
    if params:
        for a in ("set", "start", "read"):
            if a in acts:
                check = acts.index(a)
                break
    return _jsonable(dict(test=label, samples=setup["samples"], params=params, targets=targets, results=results, check=check,
                          steps=[dict(text=s["text"], act=s["act"], why=s.get("why", "")) for s in setup["steps"]]))


def variants(m, ti=0):
    """What wrong settings do: for every sample and setting, the test model's result with that setting too low and too high
    (or with each other choice). Only the build tool calls this; the browser loads the saved file when it is needed."""
    vm = tests_for(m)[ti][1]
    data, out = hands_data(m["id"], ti), {}
    for smp in data["samples"]:
        right, per = data["targets"][smp], {}
        for p in data["params"]:
            t = right[p["key"]]
            if p["type"] == "select":
                values = [o for o in p["options"] if o != t][:5]
            else:
                values = [v for v in (_snap((p["lo"] + t) / 2, p), _snap((t + p["hi"]) / 2, p), p["lo"], p["hi"]) if v != t]
            rows = []
            for v in dict.fromkeys(values):
                r = _pack(vm, smp, sim.run_test(vm, smp, dict(right, **{p["key"]: v}), 1))
                rows.append({"v": v, "r": r})
            per[p["key"]] = rows
        out[smp] = per
    return _jsonable(out)


# ---------------------------------------------------------------------------------------------
# page
# ---------------------------------------------------------------------------------------------
CSS = """
<style>
  #ui{width:262px}
  #ui .set{margin-top:6px;font-size:11.5px;color:#a5b4fc;line-height:1.45}
  #ui .status{margin-top:6px;font-size:12px;color:#fde68a}
  #ui .badge{display:inline-block;margin:2px 4px 0 0;padding:1px 7px;border-radius:999px;background:#13203d;border:1px solid #2b3550;font-size:11px}
  #ui .lab{margin-top:10px;font-weight:700;color:#fbbf24;font-size:12px}
  #ui select,#ui input[type=number]{background:#0b1022;color:#e2e8ff;border:1px solid #2b3550;border-radius:6px;padding:3px 4px;font-size:12px}
  #ui select{width:100%;margin-top:3px}
  #ui input[type=number]{width:64px}
  #ui .pv{display:flex;align-items:center;gap:6px}
  #ui .u{color:#64748b;font-size:11px}
  #ui .proto{margin-top:6px;padding:6px 8px;border-radius:8px;background:#0f2a1f;border:1px solid #14532d;color:#bbf7d0;font-size:11.5px}
  #ui .flash{outline:2px solid #f87171;border-radius:6px}
  .acts{display:grid;grid-template-columns:1fr 1fr;gap:4px;margin-top:4px}
  .acts button{margin:0!important;text-align:left;font-size:11.5px!important;padding:6px 7px!important}
  .acts button.hl{animation:pulse 1s infinite;border-color:#fbbf24!important}
  .acts button.ok{border-color:#22c55e!important}
  @keyframes pulse{50%{box-shadow:0 0 0 3px rgba(251,191,36,.55)}}
  #tutor{max-height:280px}
  /* Exam integrity: never show guided demo/auto controls during assessment. */
  body.exam #auto, body.exam #next, body.exam #benchbtn, body.exam #tpractice, body.exam #reset, body.exam #tsubmit{display:none!important}
  body.exam #xbar button{display:none!important}
  #why{margin-top:6px;font-size:11.5px;color:#94a3b8}
  #res{display:none;position:absolute;left:50%;top:12px;transform:translateX(-50%);width:330px;max-height:calc(100% - 40px);overflow:auto;
       background:rgba(15,23,42,.96);border:1px solid #38bdf8;border-radius:12px;padding:10px 12px;font-size:12.5px;z-index:5;box-sizing:border-box}
  #res h4{margin:0 0 6px;color:#7dd3fc;font-size:14px;display:flex;justify-content:space-between}
  #res h4 button{background:none;border:0;color:#94a3b8;cursor:pointer;font-size:14px}
  #res .pill{display:inline-block;padding:2px 8px;border-radius:999px;font-weight:700;font-size:11.5px;margin:4px 0}
  #res .good{background:#064e3b;color:#a7f3d0}#res .warn{background:#78350f;color:#fde68a}#res .bad{background:#7f1d1d;color:#fecaca}
  #res table{width:100%;border-collapse:collapse;margin:6px 0}#res td{padding:2px 4px;border-bottom:1px solid #1e293b;vertical-align:top}
  #res td:first-child{color:#94a3b8}
  #res .score{margin-top:8px;padding:6px 8px;border-radius:8px;background:#13203d;color:#fde68a}
  /* phones: the action buttons come first in the panel so they are visible without scrolling */
  @media (max-width: 640px){ #res{width:auto;left:6px;right:6px;transform:none;top:auto;bottom:calc(27% + 30px);max-height:45%}
    #ui{display:flex;flex-direction:column;max-height:47%} #ui > *{flex:none} #mname{order:-2} #actbox{order:-1} #mcat{display:none}
    #actbox .lab{margin-top:2px} .acts{grid-template-columns:1fr 1fr 1fr} .acts button{font-size:10.5px!important;padding:5px!important}
    #tutor{max-height:27%} }
</style>
"""

BODY = r"""
<div id="wrap"><div id="ui"><h4 id="mname"></h4><div id="mcat" class="set"></div>
 <div class="lab">1 · Sample / task</div><select id="smp"></select>
 <div id="proto" class="proto"></div>
 <div id="params"></div>
 <div id="actbox"><div class="lab">2 · Machine actions</div><div class="acts" id="acts"></div></div>
 <div id="msg"></div><div id="status" class="status"></div><div id="sets" class="set"></div>
 <div class="row"><button id="reset">↺ Restart practical</button></div></div>
 <div id="res"></div>
 <div id="hint">Use the actions on the left, or click the door and the screen on the machine · Drag to rotate · Scroll to zoom</div><div id="err"></div></div>
<script type="module">
__BUILD__
__ACTIONS__
// ---------- hands-on practical ----------
const H = CFG.hands;
const LBL = {ppe: '🥼 Wear safety gear', power: '🔌 Switch on', calibrate: '🎯 Calibrate', tare: '0️⃣ Tare / zero', open: '🚪 Open lid / door',
  close: '🔒 Close lid / door', load: '🧪 Load sample', oil: '💧 Add immersion oil', flame: '🔥 Light the flame', mix: '🔄 Mix',
  set: '🎛️ Apply settings', start: '▶ Start run', wait: '⏳ Wait for the run', read: '📟 Read result', clean: '🧽 Clean / rinse / off'};
const ORDER = ['ppe', 'power', 'calibrate', 'tare', 'open', 'oil', 'flame', 'load', 'close', 'mix', 'set', 'start', 'wait', 'read', 'clean'];
const used = new Set(CFG.steps.map(s => s.act));
if (P.door) { used.add('open'); used.add('close'); }
const done = CFG.steps.map(() => false);
let shown = null, cur = 0, autoOn = false, autoT = 0, mistakes = 0, wrongHere = 0, t0 = 0, started = false, runWas = false;
function doStep() {}
const vals = {};
const smp = $('smp');
H.samples.forEach(s => smp.add(new Option(s, s)));
const fmt = (v, p) => p.type === 'select' ? `“${v}”` : `${v} ${p.unit}`.trim();
const tol = p => Math.max(p.step || 1, (p.hi - p.lo) * 0.015) + 1e-9;
function snap(v, p) { v = clamp(+v, p.lo, p.hi); const s = p.step || 1; v = p.lo + Math.round((v - p.lo) / s) * s; return +v.toFixed(6); }

// settings panel (the machine starts at its lowest setting, so the student has to set it)
$('params').innerHTML = H.params.length ? '<div class="lab">Settings</div>' + H.params.map(p => p.type === 'select'
  ? `<label id="w_${p.key}">${p.label}<select id="p_${p.key}">${p.options.map(o => `<option>${o}</option>`).join('')}</select></label>`
  : `<label id="w_${p.key}">${p.label} <span class="u">${p.lo} to ${p.hi} ${p.unit}</span><span class="pv"><input type="range" id="p_${p.key}" min="${p.lo}" max="${p.hi}" step="${p.step || 1}">`
    + `<input type="number" id="n_${p.key}" min="${p.lo}" max="${p.hi}" step="${p.step || 1}"><span class="u">${p.unit}</span></span></label>`).join('') : '';
function setVal(p, v, quiet) {
  vals[p.key] = p.type === 'select' ? v : snap(v, p);
  $('p_' + p.key).value = vals[p.key]; if (p.type !== 'select') $('n_' + p.key).value = vals[p.key];
  CFG.settings.splice(0, CFG.settings.length, ...H.params.map(q => `${q.label}: ${fmt(vals[q.key], q).replace(/[“”]/g, '')}`));
  if (!quiet) Sound.click();
}
function initVals() { H.params.forEach(p => setVal(p, p.type === 'select' ? p.options[0] : p.lo, true)); }
H.params.forEach(p => {
  $('p_' + p.key).addEventListener('input', e => setVal(p, e.target.value, true));
  $('p_' + p.key).addEventListener('change', e => setVal(p, e.target.value));
  if (p.type !== 'select') $('n_' + p.key).addEventListener('change', e => setVal(p, e.target.value));
});
function protocol() {
  const tg = H.targets[smp.value] || {};
  $('proto').innerHTML = H.params.length
    ? '📋 <b>Protocol for this sample:</b><br>' + H.params.map(p => `${p.label}: <b>${fmt(tg[p.key], p).replace(/[“”]/g, '')}</b>`).join('<br>')
    : '📋 This machine has no settings to change. Follow the steps in order.';
}
smp.onchange = () => { protocol(); Tutor.tip(`Sample: ${smp.value}. Check the protocol card for its settings.`, true); };

// action buttons
$('acts').innerHTML = ORDER.filter(a => used.has(a)).map(a => `<button data-act="${a}">${LBL[a]}</button>`).join('');
document.querySelectorAll('#acts button').forEach(b => b.onclick = () => press(b.dataset.act));
const btn = a => document.querySelector(`#acts button[data-act="${a}"]`);
function unhl() { document.querySelectorAll('#acts button.hl').forEach(b => b.classList.remove('hl')); }

function emitAssessment(payload) {
  if (!CFG.assessment) return;
  try { window.parent.postMessage({type: 'orinnco_lab_event', payload: Object.assign({
    machine: CFG.id, sample: smp.value, settings: Object.assign({}, vals),
    elapsed: t0 ? Math.round((performance.now() - t0) / 1000) : 0
  }, payload)}, '*'); } catch (e) {}
}
function mistake(t) {
  mistakes++; wrongHere++; Tutor.wrong(t);
  emitAssessment({kind: 'mistake', step_index: cur, mistakes, detail: String(t).slice(0, 240)});
  if (!window.__EXAMON && wrongHere >= 2 && cur < CFG.steps.length) { unhl(); const b = btn(CFG.steps[cur].act); if (b) b.classList.add('hl'); }
}
function settingsOk(act) {
  if (XT.real) return true;   // real results mode: the setting is used as it is
  const tg = H.targets[smp.value] || {};
  for (const p of H.params) {
    const v = vals[p.key], want = tg[p.key];
    const ok = p.type === 'select' ? v === want : Math.abs(v - want) <= tol(p);
    if (!ok) {
      if (!window.__EXAMON) { const w = $('w_' + p.key); w.classList.remove('flash'); void w.offsetWidth; w.classList.add('flash'); setTimeout(() => w.classList.remove('flash'), 2500); }
      mistake(`${p.label} is ${fmt(v, p)}. For ${smp.value} the protocol says ${fmt(want, p)}. Change it, then press “${LBL[act]}” again.`);
      return false;
    }
  }
  return true;
}
const SAFETY = {open: 'open the lid or door', load: 'load or remove a sample', clean: 'clean it or switch it off', oil: 'touch the slide', close: 'handle the lid'};
// Assessment: the server does not accept actions that come faster than anybody can work. So the page itself asks the
// student to wait, instead of letting the whole practical fail at the end.
const PACE = 2100; let lastStep = 0, checkedVals = null;
function tooFast(act) {
  if (!CFG.assessment || cur >= CFG.steps.length || act !== CFG.steps[cur].act) return false;
  const now = performance.now(), last = cur === CFG.steps.length - 1;
  const wait = Math.max(lastStep ? lastStep + PACE - now : 0, last ? t0 + Math.max(10, CFG.steps.length * 2) * 1000 + 600 - now : 0);
  if (wait <= 0) return false;
  const f = $('tfb');   // the tutor gives no hints in an assessment, so this line is written directly
  if (f) { f.className = 'hint'; f.textContent = `⏳ Read the step first, then press “${LBL[act]}” again in ${Math.ceil(wait / 1000)} second${wait > 1000 ? 's' : ''}.`; }
  return true;
}
function press(act) {
  if (window.__EXAMON && window.__EXAMFINISHED) return;
  if (!t0) t0 = performance.now();
  if (tooFast(act)) return;
  const expected = cur < CFG.steps.length ? CFG.steps[cur].act : null;
  if (S.running > 0 && SAFETY[act] && act !== expected) { mistake(`Stop! Never ${SAFETY[act]} while the ${CFG.name} is running. Wait until the run finishes.`); return; }
  if (cur >= CFG.steps.length) { (A[act] || A.set)(); Tutor.tip('Practical finished. Press “Restart practical” to do it again, or try another sample.', true); return; }
  const st = CFG.steps[cur];
  if (act !== st.act) {
    if (act === 'read' && S.running > 0) { Tutor.warn('The run is not finished yet. Wait for it to complete.'); return; }
    mistake(`Not yet. First: ${st.text}`); return;
  }
  if (cur === H.check && !settingsOk(act)) return;
  if (cur === H.check) checkedVals = Object.assign({}, vals);   // what the run was done with; a slider moved later changes nothing
  if (act === 'read' && S.running > 0) { Tutor.warn('The run is not finished yet. Wait for it to complete, then read the result.'); return; }
  if (act === 'read') { const r = shown = (XT.result && XT.result(smp.value, vals)) || H.results[smp.value]; CFG.result1 = r.line1; CFG.result2 = r.line2; }
  (A[act] || A.set)();
  if (act === 'start') { started = true; if (XT.onStart) XT.onStart(vals); }
  if (act === 'load') smp.disabled = true;
  const completedIndex = cur; lastStep = performance.now();
  done[cur] = true; cur++; wrongHere = 0; unhl();
  emitAssessment({kind: 'step', step_index: completedIndex, action: act, mistakes});
  const b = btn(act); if (b) { b.classList.add('ok'); setTimeout(() => b.classList.remove('ok'), 900); }
  msg(`<b>Step ${cur}:</b> ${st.text}` + (st.why ? `<div id="why">Why: ${st.why}</div>` : ''));
  if (act === 'read') showResult();
  Tutor.check(st.why ? 'Correct. ' + st.why : undefined);
  if (cur >= CFG.steps.length) finish();
}
function showResult() {
  const r = shown || H.results[smp.value], el = $('res');
  el.innerHTML = `<h4><span>📊 Result: ${smp.value}</span><button id="rx">✕</button></h4><div><b>${r.headline}</b></div>`
    + `<span class="pill ${r.level}">${r.level === 'good' ? '✅ Good' : r.level === 'warn' ? '⚠️ Check' : '❌ Problem'}</span> ${r.verdict}`
    + (r.metrics.length ? '<table>' + r.metrics.map(([a, b]) => `<tr><td>${a}</td><td>${b}</td></tr>`).join('') + '</table>' : '')
    + (r.notes.length ? '<div class="u">' + r.notes.join('<br>') + '</div>' : '')
    + `<div style="margin-top:6px"><b>Conclusion:</b> ${r.conclusion}</div><div id="score"></div>`;
  el.style.display = 'block'; $('rx').onclick = () => { el.style.display = 'none'; };
}
function finish() {
  const secs = Math.round((performance.now() - t0) / 1000), mm = Math.floor(secs / 60), ss = String(secs % 60).padStart(2, '0');
  emitAssessment({kind: 'finish', steps: CFG.steps.length, mistakes, elapsed: secs, settings: checkedVals || Object.assign({}, vals)});
  const off = XT.real && shown && shown !== H.results[smp.value];
  const grade = off ? '🔎 The steps were right, but a setting was not. Read the note above, correct it and repeat.' : mistakes === 0 ? '🏆 Excellent, no mistakes!' : mistakes <= 2 ? '👍 Good, a few mistakes.' : '🔁 Practise again to make fewer mistakes.';
  if (window.__EXAMON) { if (XT.onFinish) XT.onFinish(mistakes); S.power = false; return; }   // exam mode: the tutor shows the exam result
  const html = `<div class="score">🏁 Practical complete: ${CFG.steps.length} steps · ${mistakes} mistake${mistakes === 1 ? '' : 's'} · ${mm}:${ss}<br>${grade}</div>`;
  if ($('score')) $('score').innerHTML = html; else { $('res').innerHTML = html; $('res').style.display = 'block'; }
  if (XT.onFinish) XT.onFinish(mistakes);
  status(grade); S.power = false;   // practical over: the machine is switched off
}
function steps() {
  return CFG.steps.map((s, k) => ({text: s.text, ok: () => done[k],
    hint: (k === H.check ? 'Set the machine as the protocol card says, then ' : '') + `press “${LBL[s.act]}”. ` + (s.why || '')}));
}
function reset() {
  if (window.__EXAMON) return;
  shown = null; if (XT.onReset) XT.onReset();
  done.fill(false); cur = 0; mistakes = 0; wrongHere = 0; t0 = 0; started = false; unhl(); smp.disabled = false;
  Object.assign(S, {power: false, open: false, loaded: false, running: 0, done: false, flame: false, fillT: 0, ppe: false});
  if (P.sample) P.sample.visible = false; if (P.flame) P.flame.visible = false; if (P.bands) P.bands.visible = false; if (P.lamp) P.lamp.emissive.setHex(0); draw('', '', '');
  if (P.doorClosedStart === false) S.open = true;
  $('res').style.display = 'none'; msg(''); status(''); initVals(); protocol();
  Tutor.set(steps(), `This is the ${CFG.name}. ${CFG.intro} Choose the sample, then do every step yourself with the action buttons.`);
}
$('reset').onclick = reset;
// tell the student when the run ends
setInterval(() => {
  const run = S.running > 0;
  if (runWas && !run && cur < CFG.steps.length) Tutor.tip('⏹ The run is complete. Next: ' + CFG.steps[cur].text);
  runWas = run;
}, 250);
// click the machine itself: the door opens or closes, the screen switches on or shows the result
const ray = new THREE.Raycaster(), ptr = new THREE.Vector2(); let downXY = null;
function partAt(e) {
  const r = renderer.domElement.getBoundingClientRect();
  ptr.set((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1); ray.setFromCamera(ptr, camera);
  const hit = ray.intersectObject(root, true)[0]; let o = hit && hit.object;
  while (o && o !== root) { if (P.door && o === P.door) return 'door'; if (P.screen && o === P.screen) return 'screen'; o = o.parent; }
  return null;
}
renderer.domElement.addEventListener('pointerdown', e => { downXY = [e.clientX, e.clientY]; });
renderer.domElement.addEventListener('pointermove', e => { renderer.domElement.style.cursor = partAt(e) ? 'pointer' : ''; });
renderer.domElement.addEventListener('pointerup', e => {
  if (XT.busy || !downXY || Math.hypot(e.clientX - downXY[0], e.clientY - downXY[1]) > 6) return;
  const part = partAt(e);
  if (part === 'door') press(S.open ? 'close' : 'open');
  else if (part === 'screen') press(!S.power && used.has('power') && CFG.steps[cur] && CFG.steps[cur].act === 'power' ? 'power' : 'read');
});
if (P.doorClosedStart === false) S.open = true;
Object.assign(window.__LAB, {H, smp, reset, LBL});
initVals(); protocol();
Tutor.set(steps(), `This is the ${CFG.name}. ${CFG.intro} Choose the sample, then do every step yourself with the action buttons.`);
__ANIM__
</script>
"""


def page(cfg, height=HEIGHT):
    fallback = ("<script>setTimeout(()=>{if(!window.__lab3d_ok){const e=document.getElementById('err');"
                "e.style.display='flex';e.style.background='rgba(11,16,34,.92)';"
                "e.textContent='3D could not load (WebGL or internet blocked). The Use the machine and Tutorial tabs still work.';}},6000);</script>")
    js_build = JS_BUILD.replace("__COMMON__", labtools_3d.BASE_JS + SOUND_JS).replace("__CFG__", json.dumps(cfg))
    body = BODY.replace("__BUILD__", js_build).replace("__ACTIONS__", JS_ACTIONS).replace("__ANIM__", JS_ANIM)
    assessment_flag = "<script>window.__ASSESSMENT = " + ("true" if cfg.get("assessment") else "false") + ";</script>"
    return (HEAD + labtools_3d.EXTRA_CSS + CSS + assessment_flag + body + fallback).replace("__H__", str(height)).replace("__V__", THREE_VERSION).replace("__XV__", EXTRA_VERSION)


def config(m, ti=0, assessment=False):
    """The page settings for one machine and test (also used by the tests)."""
    label, vm = tests_for(m)[ti]
    data = hands_data(m["id"], ti)
    return dict(id=m["id"], key=f"{m['id']}--{ti}", arch=vm["arch"], color=vm.get("color", 0xe2e8f0), name=vm["name"], icon=vm.get("cat_icon", "🧪"), domains=vm["domains"][:4],
                kind=vm["kind"], mode=vm.get("mode"), d=vm.get("d", 0.01), chamber=bool(vm.get("chamber")),
                steps=data["steps"], settings=[], short=vm["name"][:18].upper(), autoplay=False, result1="", result2="",
                runLabel=f"{vm['name']} running…", sound=profile_for(vm), intro=f"Test: {label}.", hands=data,
                assessment=bool(assessment))


def action_labels():
    """{'ppe': '🥼 Wear safety gear', ...}: the texts of the action buttons, read from the page's own code."""
    import re
    return dict(re.findall(r"(\w+): '([^']+)'", BODY[BODY.index("const LBL = {"):].split("};")[0]))


def render(m, prefix, height=HEIGHT, assessment=False):
    """The '🎮 Hands-on simulation' tab for a machine without a custom simulation."""
    tests = tests_for(m)
    ti = 0
    if len(tests) > 1:
        ti = st.radio("Test", range(len(tests)), format_func=lambda i: tests[i][0], key=f"{prefix}_hands_test_{m['id']}",
                      horizontal=True, label_visibility="collapsed")
    st.caption(
        "📝 This practical is checked while you work: the order of the steps, the settings, mistakes and time."
        if assessment else
        "🎮 Practice mode: choose the sample, press the machine's actions in order, set the protocol and read the result."
    )
    if assessment:
        cfg = config(m, ti, assessment=True)
        html = page(cfg, height)
        from core.practical_component import render_assessment
        events = render_assessment(html, key=f"{prefix}_assessment_{m['id']}_{ti}", height=height)
        return {"events": events or [], "test_index": ti}
    url = None
    if height == HEIGHT and hasattr(st, "iframe"):  # COST: the page comes from orinnco.com, not this server
        from core.static_lab import hands_url
        url = hands_url(m["id"], ti)
    if url:
        st.iframe(url, height=height + 4)
        return
    with st.spinner("Preparing the practical…"):
        html = page(config(m, ti, assessment=False), height)
    if hasattr(st, "iframe"):
        st.iframe(html, height=height + 4)
    else:
        components.html(html, height=height + 4)
