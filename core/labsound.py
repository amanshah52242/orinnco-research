"""Realistic machine sounds for the 3D lab machines (Web Audio, made in the browser, no sound files).

Every machine gets a sound profile that matches how the real machine sounds:
- when it is switched on (cooling fans, mains hum, a fridge compressor, a laminar-flow blower ...)
- while a test runs (a centrifuge rotor spinning up to a high whine and spinning down, autoclave steam,
  HPLC pump strokes, a vortex buzz, bubbling water, robotic arms in an analyzer, a turbo pump ...)
- at events (lid latch, door click, tare beep, end-of-run beeps or chime, pressure release ...).

The sounds are synthesised, so they are an approximation of the real machine, not recordings.
Use SOUND_JS after COMMON_JS (it uses the Sound on/off switch from there) and call:
    MachineSound.use(profileName)
    MachineSound.update(dt, {power, run, prog, flame})   // every frame
    MachineSound.event(name)                             // 'latch', 'beep', 'end', 'door', 'load' ...
"""

# ---------------------------------------------------------------------------------------------
# machine -> sound profile
# ---------------------------------------------------------------------------------------------
_BY_KIND = {
    "centrifuge": "centrifuge", "incubate": "incubator", "cold": "fridge", "pcr": "cycler", "qpcr": "cycler", "dpcr": "cycler",
    "gel": "gel", "blot": "gel", "imaging": "imaging", "spectrum": "spectro", "fluor": "spectro", "irspec": "spectro",
    "cd": "spectro", "color": "spectro", "reader": "reader", "washer": "washer", "weigh": "balance", "meter": "meter",
    "flame": "burner", "streak": "burner", "airflow": "hood", "airsample": "airsampler", "colony": "counter",
    "cellcount": "counter", "rheo": "stepper", "texture": "stepper", "seq": "sequencer", "extract": "extractor",
    "desiccate": "quiet", "electroporate": "electroporator", "growth": "incubator", "microid": "analyzer", "nmr": "nmr",
    "glass": "glass", "tlc": "quiet", "ecg": "ecg", "xray": "xray", "vacuum": "vacpump", "mass": "massspec",
}
_BY_ARCH = {
    ("incubate", "shakerinc"): "shakerinc", ("incubate", "glovebox"): "glovebox", ("incubate", "anjar"): "quiet",
    ("sterilize", "autoclave"): "autoclave", ("sterilize", "cabinet"): "oven",
    ("heat", "waterbath"): "waterbath", ("heat", "hotplate"): "hotplate", ("heat", "mantle"): "hotplate",
    ("mix", "vortex"): "vortex", ("mix", "shaker"): "shaker", ("mix", "stirrer"): "stirrer",
    ("lyse", "sonicator"): "sonicator", ("lyse", "homogenizer"): "homogenizer", ("lyse", "bench"): "hpump",
    ("chrom", "lcstack"): "hplc", ("chrom", "gc"): "gc", ("atomic", "massspec"): "massspec", ("atomic", "spectro"): "aas",
    ("clinical", "analyzer"): "analyzer", ("clinical", "bench"): "clinbench", ("clinical", "handheld"): "handheld",
    ("meter", "handheld"): "handheld", ("microscope", "em"): "em", ("microscope", "confocal"): "confocal",
    ("microscope", "afm"): "quiet", ("bioreactor", "airlift"): "airlift", ("bioreactor", "flask"): "shaker",
    ("dryer", "freezedryer"): "freezedryer", ("dryer", "spraydryer"): "spraydryer", ("filter", "tff"): "tff",
    ("filter", "filterunit"): "vacpump", ("filter", "dialysis"): "stirrer", ("food", "furnace"): "oven",
    ("food", "calorimeter"): "calorimeter", ("food", "kjeldahl"): "kjeldahl", ("food", "soxhlet"): "boil",
    ("food", "moisture"): "moisture", ("food", "bench"): "foodbench", ("purify", "still"): "boil", ("purify", "column"): "water",
}


def profile_for(m):
    """Name of the sound profile for a machine (see PROFILES in SOUND_JS)."""
    k, a, mid = m.get("kind", ""), m.get("arch", ""), m.get("id", "")
    if k == "cold" and "ultra" in mid:
        return "ult"
    if k == "chrom" and "-ms" in mid:
        return "lcms"
    if k == "atomic" and "icp-oes" in mid:
        return "icp"
    if k == "microscope" and (k, a) not in _BY_ARCH:
        return "microscope"
    if k == "bioreactor" and (k, a) not in _BY_ARCH:
        return "bioreactor"
    return _BY_ARCH.get((k, a)) or _BY_KIND.get(k) or "generic"


# ---------------------------------------------------------------------------------------------
# the sound engine (JavaScript)
# Layers:  w = when it plays: 'on' (switched on), 'run' (test running), 'flame' (burner lit)
#   hum      mains / transformer hum              f (Hz, default 100)
#   fan      cooling fan / blower (filtered noise) f = brightness
#   motor    electric motor with whine; follows the spin-up / spin-down speed: f0 -> f1 Hz, wh = whine harmonic
#   wind     air noise from a spinning rotor, grows with speed
#   hiss     steam / gas / air flow (high noise)   grow = gets louder as the run goes on
#   rumble   oil or diaphragm vacuum pump          f = stroke rate (Hz)
#   buzz     vibrating motor (vortex, power supply) f, trem = tremolo rate
#   whine    high pure tone (turbo pump, sonicator, Peltier) f0 -> f1 with speed
#   flame    gas flame roar
#   comp     refrigeration compressor
#   orbit    orbital shaker swish                  rate (swishes per second)
#   pulse    piston pump strokes / clicks          rate, k = 'thump' | 'click'
#   bubble   bubbling liquid                       rate
#   stepper  stepper motors / robotic arm moves    rate
#   tick     thermostat relay clicks               every (s)
#   drip     condensate drips                      rate
#   chuff    helium compressor (NMR)               rate
#   beat     heart-beat beep (ECG)                 rate
# ---------------------------------------------------------------------------------------------
SOUND_JS = r"""
// ---------- realistic machine sounds (synthesised with Web Audio) ----------
const MachineSound = (() => {
  const PROFILES = {
    generic:     {L: [{t:'hum', v:.10, w:'on'}, {t:'fan', v:.12, f:600, w:'on'}, {t:'motor', v:.25, f0:30, f1:90, wh:4, lp:1200, w:'run'}], end:'beep3'},
    quiet:       {L: [], end:'beep'},
    centrifuge:  {L: [{t:'hum', v:.08, w:'on'}, {t:'fan', v:.10, f:500, w:'on'},
                      {t:'motor', v:.55, f0:14, f1:155, wh:7, lp:3400, up:4, dn:5, w:'run'}, {t:'wind', v:.40, f:700, w:'run'}],
                  start:'latch', end:'beep3'},
    incubator:   {L: [{t:'fan', v:.14, f:520, w:'on'}, {t:'hum', v:.05, w:'on'}, {t:'tick', every:7, v:.5, w:'on'}], end:'beep'},
    shakerinc:   {L: [{t:'fan', v:.14, f:520, w:'on'}, {t:'orbit', v:.22, rate:3, f:600, w:'run'}, {t:'motor', v:.12, f0:20, f1:50, wh:3, lp:500, w:'run'},
                      {t:'tick', every:7, v:.4, w:'on'}], end:'beep'},
    glovebox:    {L: [{t:'fan', v:.12, f:480, w:'on'}, {t:'rumble', v:.15, f:22, w:'run'}, {t:'hiss', v:.06, f:2500, w:'run'}], end:'beep'},
    autoclave:   {L: [{t:'hum', v:.08, w:'on'}, {t:'hiss', v:.30, f:2600, grow:1, w:'run'}, {t:'bubble', rate:5, v:.25, w:'run'},
                      {t:'tick', every:5, v:.35, w:'run'}], start:'latch', end:'release'},
    oven:        {L: [{t:'fan', v:.20, f:450, w:'on'}, {t:'hum', v:.10, f:100, w:'on'}, {t:'tick', every:6, v:.5, w:'run'}], end:'ding'},
    fridge:      {L: [{t:'comp', v:.22, w:'on'}, {t:'fan', v:.08, f:400, w:'on'}], end:'beep'},
    ult:         {L: [{t:'comp', v:.32, w:'on'}, {t:'fan', v:.16, f:450, w:'on'}, {t:'hum', v:.06, w:'on'}], end:'beep'},
    waterbath:   {L: [{t:'hum', v:.06, w:'on'}, {t:'tick', every:5, v:.4, w:'on'}, {t:'bubble', rate:3, v:.22, w:'run'},
                      {t:'motor', v:.10, f0:40, f1:48, wh:3, lp:400, w:'run'}], end:'beep'},
    hotplate:    {L: [{t:'tick', every:4, v:.45, w:'on'}, {t:'bubble', rate:2, v:.12, w:'run'}, {t:'motor', v:.10, f0:15, f1:35, wh:3, lp:350, w:'run'}], end:'beep'},
    boil:        {L: [{t:'tick', every:5, v:.4, w:'on'}, {t:'bubble', rate:7, v:.28, w:'run'}, {t:'drip', rate:.8, v:.25, w:'run'}], end:'beep'},
    vortex:      {L: [{t:'buzz', v:.26, f:46, trem:9, w:'run'}, {t:'motor', v:.18, f0:30, f1:46, wh:5, lp:1500, up:.3, dn:.6, w:'run'}], end:''},
    shaker:      {L: [{t:'orbit', v:.26, rate:2.8, f:550, w:'run'}, {t:'motor', v:.15, f0:20, f1:45, wh:3, lp:500, w:'run'}], end:'beep'},
    stirrer:     {L: [{t:'motor', v:.14, f0:10, f1:28, wh:4, lp:420, up:1.5, dn:2, w:'run'}, {t:'orbit', v:.08, rate:6, f:900, w:'run'}], end:''},
    sonicator:   {L: [{t:'fan', v:.08, f:500, w:'on'}, {t:'whine', v:.10, f0:7800, f1:8200, w:'run'}, {t:'hiss', v:.16, f:4000, w:'run'},
                      {t:'pulse', rate:1, k:'click', v:.4, w:'run'}], end:'beep'},
    homogenizer: {L: [{t:'motor', v:.45, f0:60, f1:420, wh:5, lp:5000, up:1.5, dn:2.5, w:'run'}, {t:'wind', v:.22, f:1800, w:'run'}], end:''},
    hpump:       {L: [{t:'hum', v:.10, w:'on'}, {t:'pulse', rate:2.2, k:'thump', v:.55, w:'run'}, {t:'hiss', v:.10, f:3000, w:'run'}], end:'beep3'},
    hplc:        {L: [{t:'fan', v:.10, f:550, w:'on'}, {t:'hum', v:.05, w:'on'}, {t:'pulse', rate:1.6, k:'click', v:.35, w:'run'},
                      {t:'stepper', rate:.25, v:.18, w:'run'}], start:'stepper', end:'beep3'},
    lcms:        {L: [{t:'fan', v:.12, f:550, w:'on'}, {t:'whine', v:.05, f0:300, f1:1000, up:6, w:'on'}, {t:'rumble', v:.08, f:24, w:'on'},
                      {t:'pulse', rate:1.6, k:'click', v:.30, w:'run'}, {t:'stepper', rate:.25, v:.15, w:'run'}], start:'stepper', end:'beep3'},
    gc:          {L: [{t:'fan', v:.26, f:420, w:'on'}, {t:'tick', every:3, v:.35, w:'run'}, {t:'hiss', v:.05, f:5000, w:'run'}], end:'beep3'},
    massspec:    {L: [{t:'rumble', v:.14, f:24, w:'on'}, {t:'whine', v:.06, f0:300, f1:1000, up:6, w:'on'}, {t:'fan', v:.12, f:600, w:'on'},
                      {t:'hiss', v:.06, f:3500, w:'run'}], end:'beep3'},
    aas:         {L: [{t:'fan', v:.12, f:550, w:'on'}, {t:'flame', v:.30, w:'run'}, {t:'hiss', v:.06, f:3000, w:'run'}, {t:'stepper', rate:.3, v:.12, w:'run'}],
                  start:'ignite', end:'beep'},
    icp:         {L: [{t:'fan', v:.18, f:500, w:'on'}, {t:'hum', v:.12, f:120, w:'run'}, {t:'hiss', v:.18, f:2200, w:'run'}, {t:'pulse', rate:1.2, k:'click', v:.25, w:'run'}],
                  start:'ignite', end:'beep'},
    spectro:     {L: [{t:'fan', v:.10, f:650, w:'on'}, {t:'hum', v:.05, f:100, w:'on'}, {t:'stepper', rate:.9, v:.16, w:'run'}], end:'beep'},
    reader:      {L: [{t:'fan', v:.10, f:650, w:'on'}, {t:'pulse', rate:6, k:'click', v:.22, w:'run'}, {t:'stepper', rate:.4, v:.14, w:'run'}], end:'beep3'},
    washer:      {L: [{t:'fan', v:.08, f:600, w:'on'}, {t:'pulse', rate:1.4, k:'thump', v:.30, w:'run'}, {t:'hiss', v:.10, f:1800, w:'run'}, {t:'stepper', rate:.5, v:.12, w:'run'}], end:'beep3'},
    analyzer:    {L: [{t:'fan', v:.16, f:550, w:'on'}, {t:'hum', v:.05, w:'on'}, {t:'stepper', rate:1.4, v:.20, w:'run'}, {t:'pulse', rate:2, k:'click', v:.22, w:'run'},
                      {t:'hiss', v:.04, f:2500, w:'run'}], end:'chime'},
    clinbench:   {L: [{t:'fan', v:.10, f:600, w:'on'}, {t:'pulse', rate:1.5, k:'thump', v:.25, w:'run'}, {t:'stepper', rate:.4, v:.12, w:'run'}], end:'chime'},
    handheld:    {L: [{t:'beat', rate:1, v:.25, w:'run'}], end:'beep3'},
    meter:       {L: [{t:'hum', v:.03, w:'on'}], end:'beep'},
    balance:     {L: [], end:'beep'},
    cycler:      {L: [{t:'fan', v:.20, f:620, w:'on', mod:6}, {t:'whine', v:.03, f0:1900, f1:2100, w:'run'}, {t:'hum', v:.04, w:'on'}], start:'latch', end:'chime'},
    gel:         {L: [{t:'buzz', v:.05, f:100, trem:0, w:'run'}, {t:'bubble', rate:4, v:.10, w:'run'}], start:'beep', end:'beep3'},
    imaging:     {L: [{t:'fan', v:.10, f:600, w:'on'}, {t:'hum', v:.12, f:120, w:'run'}], end:'shutter'},
    microscope:  {L: [{t:'hum', v:.04, f:100, w:'on'}], end:''},
    confocal:    {L: [{t:'fan', v:.16, f:600, w:'on'}, {t:'stepper', rate:1.5, v:.10, w:'run'}], end:'beep'},
    em:          {L: [{t:'rumble', v:.16, f:24, w:'on'}, {t:'whine', v:.06, f0:300, f1:1000, up:6, w:'on'}, {t:'fan', v:.12, f:600, w:'on'}, {t:'hum', v:.08, f:100, w:'run'}], end:'beep'},
    bioreactor:  {L: [{t:'hum', v:.06, w:'on'}, {t:'motor', v:.18, f0:15, f1:40, wh:4, lp:600, up:2, dn:3, w:'run'}, {t:'bubble', rate:5, v:.18, w:'run'},
                      {t:'pulse', rate:.5, k:'thump', v:.18, w:'run'}], end:'beep'},
    airlift:     {L: [{t:'hum', v:.06, w:'on'}, {t:'bubble', rate:11, v:.22, w:'run'}, {t:'hiss', v:.10, f:1500, w:'run'}], end:'beep'},
    freezedryer: {L: [{t:'comp', v:.24, w:'on'}, {t:'rumble', v:.22, f:25, w:'run'}], end:'beep3'},
    spraydryer:  {L: [{t:'fan', v:.34, f:700, w:'on'}, {t:'hum', v:.10, w:'on'}, {t:'hiss', v:.14, f:2500, w:'run'}, {t:'pulse', rate:1.2, k:'thump', v:.15, w:'run'}], end:'beep3'},
    tff:         {L: [{t:'pulse', rate:3, k:'thump', v:.30, w:'run'}, {t:'motor', v:.14, f0:20, f1:50, wh:3, lp:500, w:'run'}, {t:'hiss', v:.05, f:1500, w:'run'}], end:'beep'},
    vacpump:     {L: [{t:'rumble', v:.40, f:24, w:'run'}, {t:'hiss', v:.06, f:2000, w:'run'}], start:'latch', end:''},
    burner:      {L: [{t:'flame', v:.40, w:'flame'}, {t:'hiss', v:.06, f:3000, w:'flame'}], end:''},
    hood:        {L: [{t:'fan', v:.36, f:850, w:'on'}, {t:'hum', v:.05, f:100, w:'on'}], end:''},
    airsampler:  {L: [{t:'fan', v:.22, f:1100, w:'run'}, {t:'whine', v:.03, f0:500, f1:900, up:1, w:'run'}], end:'beep3'},
    counter:     {L: [{t:'pulse', rate:7, k:'click', v:.30, w:'run'}], end:'beep'},
    stepper:     {L: [{t:'motor', v:.10, f0:80, f1:240, wh:2, lp:1600, w:'run'}, {t:'fan', v:.06, f:600, w:'on'}], end:'beep'},
    sequencer:   {L: [{t:'fan', v:.20, f:620, w:'on'}, {t:'stepper', rate:.6, v:.14, w:'run'}, {t:'whine', v:.02, f0:2400, f1:2400, w:'run'}], end:'chime'},
    extractor:   {L: [{t:'fan', v:.12, f:600, w:'on'}, {t:'stepper', rate:1.1, v:.18, w:'run'}, {t:'orbit', v:.10, rate:5, f:800, w:'run'}], end:'chime'},
    electroporator: {L: [{t:'whine', v:.06, f0:1500, f1:6000, up:2, w:'run'}], end:'pop'},
    nmr:         {L: [{t:'chuff', rate:1.1, v:.30, w:'on'}, {t:'fan', v:.08, f:500, w:'on'}], end:'beep'},
    calorimeter: {L: [{t:'motor', v:.10, f0:15, f1:30, wh:3, lp:400, w:'run'}, {t:'fan', v:.06, f:600, w:'on'}], start:'ignite', end:'beep3'},
    kjeldahl:    {L: [{t:'tick', every:4, v:.4, w:'on'}, {t:'bubble', rate:6, v:.24, w:'run'}, {t:'fan', v:.22, f:500, w:'run'}], end:'beep3'},
    moisture:    {L: [{t:'hum', v:.08, f:100, w:'run'}, {t:'fan', v:.06, f:600, w:'on'}], end:'beep3'},
    foodbench:   {L: [{t:'fan', v:.12, f:550, w:'on'}, {t:'bubble', rate:4, v:.18, w:'run'}, {t:'pulse', rate:.8, k:'thump', v:.15, w:'run'}], end:'beep3'},
    water:       {L: [{t:'hiss', v:.12, f:900, w:'run'}, {t:'drip', rate:1.5, v:.20, w:'run'}], end:''},
    glass:       {L: [], end:'', load:'clink'},
    ecg:         {L: [{t:'beat', rate:1.2, v:.25, w:'run'}, {t:'hum', v:.03, w:'on'}], end:'beep'},
    xray:        {L: [{t:'whine', v:.10, f0:200, f1:2400, up:1.5, dn:4, w:'run'}, {t:'hum', v:.10, f:150, w:'run'}], start:'latch', end:'beep'},
  };

  let c = null, out = null, mute = null, armed = false, noiseBuf = null, prof = PROFILES.generic, name = 'generic';
  let layers = [], spd = 0, wasRun = false, pwr = false, tAcc = 0, analyser = null;
  addEventListener('pointerdown', () => { armed = true; ctx(); if (c.state !== 'running') c.resume(); build(); }, {capture: true});
  function ctx() {
    if (c) return c;
    c = new (window.AudioContext || window.webkitAudioContext)();
    const comp = c.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 6;
    mute = c.createGain(); out = c.createGain(); out.gain.value = 0.85; analyser = c.createAnalyser(); analyser.fftSize = 512;
    out.connect(mute).connect(comp).connect(analyser).connect(c.destination);
    return c;
  }
  const now = () => c.currentTime;
  function nbuf() {
    if (!noiseBuf) { noiseBuf = c.createBuffer(1, c.sampleRate * 2, c.sampleRate); const d = noiseBuf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; }
    return noiseBuf;
  }
  function noiseSrc() { const s = c.createBufferSource(); s.buffer = nbuf(); s.loop = true; s.start(0, Math.random()); return s; }
  const osc = (type, f) => { const o = c.createOscillator(); o.type = type; o.frequency.value = f; o.start(); return o; };
  const gainN = (v=0) => { const g = c.createGain(); g.gain.value = v; return g; };
  const filt = (type, f, q=0.7) => { const b = c.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q; return b; };
  function lfo(rate, depth, target) { const o = osc('sine', rate), g = gainN(depth); o.connect(g).connect(target); return o; }

  // ---- continuous layers: each returns {g: GainNode, f(speed)} ----
  function make(L) {
    const g = gainN(0); g.connect(out); const n = {L, g, cur: 0, acc: 0};
    switch (L.t) {
      case 'hum': { const f = L.f || 100; [[f, 1], [f * 2, .45], [f / 2, .3]].forEach(([ff, a]) => { const o = osc('sine', ff), gg = gainN(a); o.connect(gg).connect(g); }); break; }
      case 'fan': { const lp = filt('lowpass', L.f || 600), am = gainN(1); noiseSrc().connect(lp).connect(am).connect(g); lfo(0.23, 0.12, am.gain);
                    const bp = osc('sine', (L.f || 600) / 5), bg = gainN(0.05); bp.connect(bg).connect(g); break; }
      case 'motor': { const lp = filt('lowpass', L.lp || 1500, 1.2); n.oscs = [[osc('sawtooth', L.f0), 1, .55], [osc('sine', L.f0 * (L.wh || 4)), L.wh || 4, .35], [osc('square', L.f0 * 2), 2, .08]];
                      n.oscs.forEach(([o, , a]) => { const gg = gainN(a); o.connect(gg).connect(lp); }); lp.connect(g); n.lp = lp; break; }
      case 'wind': { const bp = filt('bandpass', L.f || 800, 0.8); noiseSrc().connect(bp).connect(g); n.bp = bp; break; }
      case 'hiss': { const hp = filt('highpass', L.f || 2500); const am = gainN(1); noiseSrc().connect(hp).connect(am).connect(g); lfo(0.4, 0.15, am.gain); break; }
      case 'rumble': { const lp = filt('lowpass', 260, 1), am = gainN(.6); osc('sawtooth', (L.f || 24) * 2).connect(lp); lp.connect(am).connect(g);
                       lfo(L.f || 24, 0.4, am.gain); const nz = filt('lowpass', 500), ng = gainN(.25); noiseSrc().connect(nz).connect(ng).connect(g); break; }
      case 'buzz': { const lp = filt('lowpass', 900), am = gainN(1); osc('square', L.f || 50).connect(lp); const o2 = osc('sawtooth', (L.f || 50) * 2), g2 = gainN(.5); o2.connect(g2).connect(lp);
                     lp.connect(am).connect(g); if (L.trem) lfo(L.trem, 0.3, am.gain); break; }
      case 'whine': { n.oscs = [[osc('sine', L.f0), 1, 1], [osc('sine', L.f0 * 2), 2, .2]]; n.oscs.forEach(([o, , a]) => { const gg = gainN(a); o.connect(gg).connect(g); }); break; }
      case 'flame': { const lp = filt('lowpass', 420, 0.9), am = gainN(1); noiseSrc().connect(lp).connect(am).connect(g); n.am = am;
                      const hp = filt('bandpass', 1800, 0.6), hg = gainN(.15); noiseSrc().connect(hp).connect(hg).connect(g); break; }
      case 'comp': { const lp = filt('lowpass', 190, 1.5), am = gainN(1); osc('sawtooth', 50).connect(lp); const o2 = osc('sine', 100), g2 = gainN(.4); o2.connect(g2).connect(g);
                     lp.connect(am).connect(g); lfo(0.15, 0.15, am.gain); break; }
      case 'orbit': { const bp = filt('bandpass', L.f || 600, 1.2), am = gainN(.5); noiseSrc().connect(bp).connect(am).connect(g); lfo(L.rate || 3, 0.5, am.gain); break; }
      default: break;   // periodic layers are played in tick()
    }
    return n;
  }
  function build() {
    if (!c || layers.length || !prof) return;
    layers = prof.L.map(make);
  }

  // ---- one-shot sounds ----
  function tone(f, d, type='sine', v=.1, at=0, f2=null) {
    const t = now() + at, o = c.createOscillator(), g = gainN(0); o.type = type; o.frequency.setValueAtTime(f, t);
    if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + d);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(v, t + 0.005); g.gain.exponentialRampToValueAtTime(0.0001, t + d);
    o.connect(g).connect(out); o.start(t); o.stop(t + d + 0.05);
  }
  function burst(d, type, f, v, at=0, q=0.8) {
    const t = now() + at, s = c.createBufferSource(); s.buffer = nbuf(); const b = filt(type, f, q), g = gainN(0);
    g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(0.0001, t + d); s.connect(b).connect(g).connect(out); s.start(t, Math.random()); s.stop(t + d + 0.05);
  }
  const ONE = {
    click: () => burst(0.025, 'highpass', 2500, .35),
    relay: () => { burst(0.02, 'bandpass', 1800, .5); tone(140, 0.05, 'square', .05); },
    latch: () => { tone(110, 0.14, 'sine', .35, 0, 70); burst(0.03, 'bandpass', 2200, .35, 0.02); },
    door: () => { burst(0.05, 'bandpass', 900, .3); tone(180, 0.08, 'sine', .15); },
    beep: () => tone(2700, 0.12, 'square', .045),
    beep3: () => [0, .22, .44].forEach(a => tone(2600, 0.14, 'square', .045, a)),
    chime: () => [880, 1109, 1319].forEach((f, k) => tone(f, 0.35, 'triangle', .12, k * .16)),
    ding: () => { tone(1568, 1.2, 'sine', .18); tone(3136, 0.8, 'sine', .05); },
    release: () => { burst(2.6, 'highpass', 1800, .35); [0, .3, .6].forEach(a => tone(2600, 0.14, 'square', .04, 2.7 + a)); },
    shutter: () => { burst(0.02, 'highpass', 3000, .4); burst(0.03, 'bandpass', 1500, .35, 0.09); },
    pop: () => { burst(0.08, 'lowpass', 3000, .7); tone(2600, 0.14, 'square', .04, .3); },
    ignite: () => { [0, .12, .24].forEach(a => burst(0.015, 'highpass', 4000, .5, a)); burst(0.5, 'lowpass', 500, .45, 0.35); },
    stepper: () => tone(420, 0.35, 'square', .03, 0, 900),
    clink: () => [2100, 3480, 5230].forEach((f, k) => tone(f, 0.5 - k * .1, 'sine', .07 / (k + 1))),
    pour: () => burst(0.9, 'bandpass', 1200, .18, 0, 2),
    thump: (v=.4) => tone(85, 0.1, 'sine', v, 0, 45),
    bubble: (v=.2) => tone(350 + Math.random() * 700, 0.05 + Math.random() * .04, 'sine', v * (.5 + Math.random() * .5), 0, 900 + Math.random() * 900),
    drip: (v=.2) => tone(1200 + Math.random() * 700, 0.15, 'sine', v, 0, 700),
    servo: (v=.15) => { const f = 180 + Math.random() * 320, d = .15 + Math.random() * .3; tone(f, d, 'square', v * .2, 0, f * (1.3 + Math.random())); },
    chuff: (v=.3) => burst(0.28, 'lowpass', 650, v),
    heart: (v=.25) => tone(1000, 0.08, 'sine', v),
  };

  // ---- periodic layers, run 20 times a second ----
  function periodic(n, on, dt) {
    if (!on) { n.acc = 0; return; }
    const L = n.L; n.acc += dt;
    if (L.t === 'tick') { if (n.acc >= L.every) { n.acc = 0; ONE.relay(); } return; }
    if (L.t === 'pulse') { if (n.acc >= 1 / L.rate) { n.acc = 0; L.k === 'thump' ? ONE.thump(L.v) : burst(0.02, 'highpass', 2000, L.v); } return; }
    if (L.t === 'beat') { if (n.acc >= 1 / L.rate) { n.acc = 0; ONE.heart(L.v); } return; }
    if (L.t === 'chuff') { if (n.acc >= 1 / L.rate) { n.acc = 0; ONE.chuff(L.v); } return; }
    const p = (L.rate || 1) * dt;   // random events (Poisson)
    if (Math.random() < p) ({bubble: ONE.bubble, drip: ONE.drip, stepper: ONE.servo})[L.t]?.(L.v);
  }

  let last = 0;
  const api = {
    use(p) { if (PROFILES[p]) { prof = PROFILES[p]; name = p; } },
    get profile() { return name; },
    get level() { if (!analyser) return 0; const a = new Float32Array(analyser.fftSize); analyser.getFloatTimeDomainData(a); let s = 0; for (const x of a) s += x * x; return Math.sqrt(s / a.length); },
    event(e) {
      if (!c || !armed || !Sound.on) return;
      if (e === 'start') { ONE[prof.start || 'relay']?.(); return; }
      if (e === 'end') { if (prof.end) ONE[prof.end]?.(); return; }
      if (e === 'load' && prof.load) { ONE[prof.load](); return; }
      if (e === 'power') { ONE.relay(); return; }
      ONE[e]?.();
    },
    // call every frame
    update(dt, s) {
      if (!c || !armed) return;
      build();
      const t = now();
      mute.gain.setTargetAtTime(Sound.on ? 1 : 0, t, 0.05);
      if (s.power && !pwr) api.event('power'); pwr = !!s.power;
      if (s.run && !wasRun) api.event('start');
      if (!s.run && wasRun) api.event('end');
      wasRun = !!s.run;
      // spin-up / spin-down speed shared by motor, wind and whine layers
      const up = prof.L.find(L => L.up)?.up || 2.5, dn = prof.L.find(L => L.dn)?.dn || 2.5;
      spd = s.run ? Math.min(1, spd + dt / up) : Math.max(0, spd - dt / dn);
      tAcc += dt; const tickNow = tAcc >= 0.05; const tdt = tAcc; if (tickNow) tAcc = 0;
      for (const n of layers) {
        const L = n.L, on = L.w === 'on' ? !!s.power || !!s.run : L.w === 'flame' ? !!s.flame : !!s.run;
        if (['tick', 'pulse', 'bubble', 'stepper', 'drip', 'chuff', 'beat'].includes(L.t)) { if (tickNow) periodic(n, on, tdt); continue; }
        let v = 0;
        if (L.t === 'motor' || L.t === 'wind' || (L.t === 'whine' && L.w === 'run')) {
          const sp = spd;
          if (L.t === 'motor') { const f = L.f0 + (L.f1 - L.f0) * sp; n.oscs.forEach(([o, k]) => o.frequency.setTargetAtTime(f * k, t, 0.08));
                                 n.lp.frequency.setTargetAtTime((L.lp || 1500) * (0.35 + 0.65 * sp), t, 0.1); v = sp > 0.003 ? L.v * Math.min(1, 0.25 + sp) : 0; }
          else if (L.t === 'wind') { n.bp.frequency.setTargetAtTime((L.f || 800) * (0.4 + sp), t, 0.1); v = L.v * sp * sp; }
          else { const f = L.f0 + (L.f1 - L.f0) * sp; n.oscs.forEach(([o, k]) => o.frequency.setTargetAtTime(f * k, t, 0.1)); v = L.v * Math.min(1, sp * 3); }
        } else {
          v = on ? L.v : 0;
          if (L.grow) v *= 0.25 + 0.75 * clamp(s.prog || 0, 0, 1);
          if (L.mod) v *= 0.6 + 0.4 * Math.sin(t * 2 * Math.PI / L.mod);
          if (L.t === 'whine' && on) { n.su = Math.min(1, (n.su || 0) + dt / (L.up || 1)); const f = L.f0 + (L.f1 - L.f0) * n.su; n.oscs.forEach(([o, k]) => o.frequency.setTargetAtTime(f * k, t, 0.2)); }
          if (L.t === 'whine' && !on) n.su = Math.max(0, (n.su || 0) - dt / 3);
          if (L.t === 'flame' && on && n.am) n.am.gain.setTargetAtTime(0.75 + Math.random() * 0.5, t, 0.03);
        }
        n.g.gain.setTargetAtTime(v, t, v > n.cur ? 0.35 : 0.5); n.cur = v;
      }
    },
  };
  window.__machineSound = api;   // lets automated tests check that sound is playing
  return api;
})();
"""
