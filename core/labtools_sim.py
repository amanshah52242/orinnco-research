"""Virtual tests for every Laboratory Tools machine.

Each machine has a "kind" (see core/labdata). A kind gives:
  setup(m) -> {"samples": [...], "params": [...], "steps": [...]}
  run(m, sample, values, rng) -> result dict
A result dict has: headline, verdict (level, text), metrics [(label, value)], table (list of dicts),
chart {"kind": "line"|"bar", "data": DataFrame, "title"}, svg (str), notes [str], explain (str).
The numbers come from simple, realistic models so that wrong settings give wrong results,
the same way they would in a real lab. They are for learning, not for real diagnosis.
"""
import hashlib
import math

import numpy as np
import pandas as pd

from core import labtools_svg as svg

KINDS = {}


def kind(name):
    def deco(cls):
        KINDS[name] = cls
        return cls
    return deco


# ---------- settings helpers ----------
def P(key, label, lo, hi, default, step=1, unit="", good=None, help=""):
    return dict(type="slider", key=key, label=label, lo=lo, hi=hi, default=default, step=step, unit=unit, good=good, help=help)


def S(key, label, options, default=0, good=None, help=""):
    return dict(type="select", key=key, label=label, options=options, default=options[default] if isinstance(default, int) else default,
                good=good, help=help)


def ST(text, act, why=""):
    return dict(text=text, act=act, why=why)


PPE = ST("Wear a lab coat, gloves and safety goggles, and tie back long hair.", "ppe",
         "Protects you from spills, splashes and samples.")


def power(name):
    return ST(f"Switch on the {name} and let it finish its self-check.", "power", "Most machines need a short warm-up to give stable readings.")


CLEAN = ST("Remove your samples, clean the machine, switch off and record the result in your notebook.", "clean",
           "A clean machine and a written record are part of good lab practice (GLP).")


def in_good(p, v):
    g = p.get("good")
    if g is None:
        return True
    if p["type"] == "select":
        return v in g
    return g[0] <= v <= g[1]


def check_settings(params, values):
    """Notes for settings outside the recommended range."""
    notes = []
    for p in params:
        v = values.get(p["key"], p["default"])
        if not in_good(p, v):
            if p["type"] == "select":
                notes.append(f"{p['label']}: '{v}' is not right here. Recommended: {', '.join(p['good'])}.")
            else:
                notes.append(f"{p['label']}: {v} {p['unit']} is outside the recommended {p['good'][0]} to {p['good'][1]} {p['unit']}.")
    return notes


def seed_for(*parts):
    return int(hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()[:8], 16)


def verdict(notes, good_text, bad_text=None, level=None):
    if level:
        return (level, bad_text or good_text)
    return ("good", good_text) if not notes else ("warn", bad_text or "Result obtained, but some settings were not ideal. See the notes.")


def result(headline, verdict_, metrics=(), table=None, chart=None, svg_=None, notes=(), explain=""):
    return dict(headline=headline, verdict=verdict_, metrics=list(metrics), table=table, chart=chart, svg=svg_,
                notes=list(notes), explain=explain)


def line(df, title, kind_="line"):
    return dict(kind=kind_, data=df, title=title)


def fmt(v, d=2):
    if isinstance(v, str):
        return v
    if abs(v) >= 1e5 or (0 < abs(v) < 1e-3):
        return f"{v:.2e}"
    return f"{v:,.{d}f}"


class Kind:
    """Base class. Subclasses fill samples(), params(), steps() and run()."""
    def __init__(self, m):
        self.m = m

    def samples(self):
        return ["Sample"]

    def params(self):
        return []

    def steps(self):
        return [PPE, power(self.m["name"]), ST("Load your sample.", "load"), ST("Set the conditions.", "set"),
                ST("Start the test and wait for it to finish.", "start"), ST("Read and record the result.", "read"), CLEAN]

    def run(self, sample, v, rng):
        return result("Done", ("good", "Test complete."))


def get_kind(m):
    return KINDS.get(m["kind"], Kind)(m)


def setup(m):
    k = get_kind(m)
    return dict(samples=k.samples(), params=k.params(), steps=k.steps())


def run_test(m, sample, values, run_no=0):
    k = get_kind(m)
    rng = np.random.default_rng(seed_for(m["id"], sample, sorted(values.items()), run_no))
    res = k.run(sample, values, rng)
    res["notes"] = check_settings(k.params(), values) + [n for n in res["notes"]]
    # de-duplicate notes, keep order
    res["notes"] = list(dict.fromkeys(res["notes"]))
    if res["notes"] and res["verdict"][0] == "good":
        res["verdict"] = ("warn", res["verdict"][1] + " Some settings were not ideal, see the notes.")
    return res


# =====================================================================
# General equipment
# =====================================================================
ORGS = {  # optimum °C, max OD600, aerobic need: 'aer', 'fac', 'ana'
    "E. coli culture": (37, 2.0, "fac"), "Staphylococcus aureus": (37, 1.6, "fac"),
    "Yeast (Saccharomyces cerevisiae)": (30, 1.8, "fac"), "Clostridium (strict anaerobe)": (37, 1.2, "ana"),
    "Pseudomonas (strict aerobe)": (30, 1.7, "aer"), "Bacillus subtilis": (35, 1.9, "aer"),
}


@kind("incubate")
class Incubate(Kind):
    def samples(self):
        return list(ORGS)

    def params(self):
        t = self.m.get("tdef", 37)
        ps = [P("temp", "Temperature", 4, 70, t, 0.5, "°C", (t - 2, t + 2), "Most pathogens grow best near body temperature, 37 °C."),
              P("time", "Incubation time", 2, 72, 24, 1, "h", (16, 48))]
        if self.m.get("shake"):
            ps.append(P("rpm", "Shaking speed", 0, 300, 180, 10, "rpm", (150, 250), "Shaking adds oxygen to the broth."))
        return ps

    def steps(self):
        ana = self.m.get("anaerobic")
        return [PPE, power(self.m["name"]),
                ST("Set the temperature and wait until the display is stable.", "set", "Putting cultures in before the temperature is stable slows growth."),
                ST("Place a gas pack and indicator strip, then seal the lid tightly." if ana else "Open the door and place plates upside down (lid down) on the shelf.", "open",
                   "Gas pack removes oxygen." if ana else "Upside down stops water drops falling on colonies."),
                ST("Close the door/lid and note the start time.", "close"), ST("Incubate for the set time.", "start"),
                ST("Take out the cultures and check growth.", "read"), CLEAN]

    def run(self, s, v, rng):
        topt, odmax, need = ORGS[s]
        T, hours = v["temp"], v["time"]
        ana = bool(self.m.get("anaerobic"))
        f = math.exp(-((T - topt) / 7.0) ** 2) if T < 50 else 0.0
        notes = []
        if need == "ana" and not ana:
            f, notes = 0.02, ["Strict anaerobes die in oxygen. Use an anaerobic jar or chamber."]
        if need == "aer" and ana:
            f, notes = 0.03, ["Strict aerobes need oxygen and will not grow in an anaerobic jar."]
        cap = odmax * (1.0 if not self.m.get("shake") else 1.0 + 0.6 * min(v.get("rpm", 0), 250) / 250)
        if not self.m.get("shake") and need != "ana":
            cap *= 0.6
        rate = 0.9 * f
        lag = 2 + 4 * (1 - f)
        ts = np.arange(0, hours + 0.5, 0.5)
        od = [0.05 + (cap - 0.05) / (1 + math.exp(-rate * (t - lag - 4))) if f > 0.05 else 0.05 + 0.002 * t for t in ts]
        od = np.array(od) + rng.normal(0, 0.01, len(ts))
        final = float(max(0.0, od[-1]))
        cfu = final * 8e8
        if T > 45:
            notes.append("Above 45 °C most bacteria are killed.")
        lvl = "good" if final > 0.6 * cap and not notes else ("bad" if final < 0.2 else "warn")
        return result(f"Final growth: OD600 = {final:.2f}", (lvl, {"good": "Good growth. The culture is ready to use.",
                       "warn": "Growth is weaker than expected.", "bad": "Little or no growth."}[lvl]),
                      [("Final OD600", f"{final:.2f}"), ("Estimated cells", f"{cfu:.1e} cells/mL"),
                       ("Growth at this temperature", f"{f * 100:.0f}% of best"), ("Best temperature", f"{topt} °C")],
                      chart=line(pd.DataFrame({"OD600": od}, index=pd.Index(ts, name="Time (h)")), "Growth curve"),
                      notes=notes, explain="OD600 is how cloudy the broth is. The S-shaped curve has lag, log (fast growth) and stationary phases.")


@kind("sterilize")
class Sterilize(Kind):
    def samples(self):
        if self.m.get("mode") == "dry":
            return ["Glass petri dishes and pipettes", "Metal instruments (forceps, scalpels)", "Liquid culture media (wrong!)", "Powders and oils"]
        return ["Culture media bottles", "Pipette tips and tubes", "Biohazard waste bag", "Powders and oils (wrong!)"]

    def params(self):
        if self.m.get("mode") == "dry":
            return [P("temp", "Temperature", 100, 250, 160, 5, "°C", (160, 180)), P("time", "Holding time", 10, 240, 120, 5, "min", (60, 180),
                    "160 °C needs 2 hours, 170 °C 1 hour, 180 °C 30 minutes.")]
        return [P("temp", "Temperature", 100, 134, 121, 1, "°C", (121, 134), "At 15 psi steam reaches 121 °C."),
                P("time", "Holding time", 5, 60, 15, 1, "min", (15, 30)),
                S("vent", "Air removed before sealing?", ["Yes, let steam flow 5 min first", "No"], 0, ["Yes, let steam flow 5 min first"],
                  "Trapped air keeps the temperature below 121 °C.")]

    def steps(self):
        if self.m.get("mode") == "dry":
            return [PPE, ST("Wrap glassware in foil or paper and load it with space between items.", "load", "Hot air must circulate."),
                    ST("Close the door and set 160 °C for 2 hours (or 180 °C for 30 min).", "set"), ST("Start; time only after the set temperature is reached.", "start"),
                    ST("Let the oven cool below 60 °C before opening (hot glass can crack).", "wait"), ST("Check the indicator and unload with heat gloves.", "read"), CLEAN]
        return [PPE, ST("Check the water level; add distilled water to the mark.", "open", "No water means no steam and a burnt heater."),
                ST("Load bottles with loose caps and add autoclave tape.", "load", "Tight caps can burst under pressure."),
                ST("Close the lid and tighten the clamps evenly.", "close"), ST("Let steam flow for 5 minutes to push out air, then close the vent.", "set"),
                ST("Hold at 121 °C (15 psi) for 15 to 20 minutes.", "start"), ST("Turn off and wait until pressure is zero before opening.", "wait",
                   "Opening under pressure can cause severe burns."), ST("Check the tape (stripes turn black) and unload.", "read"), CLEAN]

    def run(self, s, v, rng):
        dry = self.m.get("mode") == "dry"
        T, hold = v["temp"], v["time"]
        if not dry and v.get("vent", "").startswith("No"):
            T -= 8
        heat = 20 if not dry else 40
        ts = np.arange(0, heat + hold + 30, 1.0)
        prof = [min(T, 25 + (T - 25) * t / heat) if t < heat else (T if t < heat + hold else T - (T - 40) * (1 - math.exp(-(t - heat - hold) / 12))) for t in ts]
        prof = np.array(prof) + rng.normal(0, 0.3, len(ts))
        if dry:
            # dry heat lethality: 160 °C, 120 min reference, z = 20 °C
            lethal = hold * 10 ** ((T - 160) / 20) / 120
        else:
            lethal = hold * 10 ** ((T - 121) / 10) / 15   # F0 / 15
        notes = []
        wrong = "wrong" in s
        if wrong:
            notes.append("Liquids cannot be sterilised by dry heat: water boils away and the heat does not get in." if dry
                         else "Steam cannot reach into oils and powders. Use a hot air oven for these.")
        ok = lethal >= 1 and not wrong
        log_red = 12 * lethal
        psi = max(0.0, (T - 100) * 0.68) if not dry else 0
        mets = [("Hold temperature reached", f"{T:.0f} °C"), ("Lethality (F/required)", f"{lethal:.2f}"),
                ("Spore kill (log reduction)", f"{min(log_red, 30):.0f} log"), ("Biological indicator", "No growth (sterile) ✅" if ok else "Growth (NOT sterile) ❌")]
        if not dry:
            mets.insert(1, ("Pressure", f"{psi:.0f} psi"))
        return result("Sterilisation successful" if ok else "Sterilisation failed",
                      ("good", "Load is sterile.") if ok else ("bad", "Load is not sterile. Repeat with correct settings."),
                      mets, chart=line(pd.DataFrame({"Chamber temperature (°C)": prof}, index=pd.Index(ts, name="Time (min)")), "Cycle record"),
                      notes=notes, explain="Sterile means 'a 12 log reduction' of the most heat-resistant spores (Geobacillus for steam, Bacillus atrophaeus for dry heat).")


HEAT_TASKS = {
    "water-bath": {"Enzyme assay at 37 °C": 37, "Keep agar molten (50 °C)": 50, "Heat shock transformation (42 °C)": 42, "Inactivate enzyme (65 °C)": 65},
    "hot-plate": {"Dissolve agar medium (boil, 100 °C)": 100, "Warm buffer to 60 °C": 60, "Evaporate ethanol (80 °C)": 80},
    "heating-mantle": {"Reflux ethanol (78 °C)": 78, "Distil water (100 °C)": 100, "Soxhlet with petroleum ether (60 °C)": 60},
}


@kind("heat")
class Heat(Kind):
    def tasks(self):
        return HEAT_TASKS.get(self.m["id"], HEAT_TASKS["water-bath"])

    def samples(self):
        return list(self.tasks())

    def params(self):
        return [P("temp", "Set temperature", 20, self.m.get("tmax", 99), self.m.get("tdef", 37), 1, "°C"),
                P("time", "Time", 1, 120, 20, 1, "min", (5, 60))]

    def steps(self):
        prep = "Fill the bath with distilled water above the sample level." if self.m["id"] == "water-bath" else \
            "Place the vessel on the plate/mantle; use a stir bar and never heat a closed vessel."
        return [PPE, ST(prep, "open", "Tap water leaves scale; closed vessels can explode."), power(self.m["name"]),
                ST("Set the temperature and wait until it is reached.", "set"), ST("Put in your sample and start timing.", "load"),
                ST("Heat for the set time, checking it does not boil dry.", "start"), ST("Remove the sample with tongs or heat gloves.", "read"), CLEAN]

    def run(self, s, v, rng):
        target = self.tasks()[s]
        T, t = v["temp"], v["time"]
        ts = np.arange(0, t + 10, 0.5)
        tau = 3.0 if self.m["id"] == "water-bath" else 1.5
        prof = 25 + (T - 25) * (1 - np.exp(-ts / tau)) + (T - 25) * 0.04 * np.exp(-((ts - 3 * tau) / tau) ** 2) + rng.normal(0, 0.15, len(ts))
        err = T - target
        notes = []
        if abs(err) > 3:
            notes.append(f"This task needs about {target} °C; you set {T} °C.")
        if "Enzyme" in s:
            act = math.exp(-((T - 37) / 9) ** 2) * (1 if T < 55 else 0.1)
            mets = [("Enzyme activity", f"{act * 100:.0f}% of maximum")]
        elif "Heat shock" in s:
            eff = math.exp(-((T - 42) / 2.5) ** 2)
            mets = [("Transformation efficiency", f"{eff * 1e6:.1e} transformants/µg")]
        elif "molten" in s:
            mets = [("Agar state", "Molten and ready to pour" if 45 <= T <= 60 else ("Set solid (too cold)" if T < 45 else "Too hot, kills cells added to it"))]
        else:
            mets = [("Task", "Done" if abs(err) <= 3 else "Not done correctly")]
        lvl = "good" if abs(err) <= 3 else "warn" if abs(err) <= 10 else "bad"
        return result(f"Sample held at {T} °C for {t} min", (lvl, {"good": "Correct temperature for this task.", "warn": "Temperature a bit off.",
                                                                    "bad": "Wrong temperature for this task."}[lvl]),
                      [("Target", f"{target} °C"), ("Set", f"{T} °C")] + mets,
                      chart=line(pd.DataFrame({"Temperature (°C)": prof}, index=pd.Index(ts, name="Time (min)")), "Temperature record"),
                      notes=notes, explain="Each task has a correct temperature. Enzymes lose activity above their optimum, and agar sets below about 42 °C.")


COLD_ITEMS = {"Antibodies and kits (store 2 to 8 °C)": (2, 8), "Enzymes like Taq (store −20 °C)": (-25, -15),
              "RNA samples (store −80 °C)": (-86, -70), "Prepared agar plates (store 2 to 8 °C)": (2, 8),
              "Bacterial glycerol stocks (store −80 °C)": (-86, -70)}


@kind("cold")
class Cold(Kind):
    def samples(self):
        sp = self.m.get("setpoint", 4)
        return sorted(COLD_ITEMS, key=lambda k: not (COLD_ITEMS[k][0] <= sp <= COLD_ITEMS[k][1]))

    def params(self):
        sp = self.m.get("setpoint", 4)
        lo = {4: 0, -20: -40, -80: -86}.get(sp, -86)
        hi = {4: 15, -20: -10, -80: -50}.get(sp, 15)
        return [P("set", "Set temperature", lo, hi, sp, 1, "°C"), P("doors", "Door openings in 24 h", 0, 40, 6, 1, "", (0, 12),
                "Every opening lets warm air in.")]

    def steps(self):
        return [
                PPE, ST("Check the display and alarm are working.", "power"), ST("Set the storage temperature.", "set"),
                ST("Open the door briefly and place labelled boxes on the right shelf.", "open", "Short openings keep the temperature stable."),
                ST("Close the door firmly.", "close"), ST("Watch the 24-hour temperature log.", "start"),
                ST("Check for alarms and record min/max temperature.", "read"), CLEAN]

    def run(self, s, v, rng):
        lo, hi = COLD_ITEMS[s]
        sp, doors = v["set"], int(v["doors"])
        ts = np.arange(0, 24.01, 0.1)
        temp = sp + rng.normal(0, 0.3, len(ts))
        for d in rng.uniform(0.5, 23.5, doors):
            temp += 4.0 * np.exp(-np.clip(ts - d, 0, None) / 0.15) * (ts >= d)
        tmax, tmin = float(temp.max()), float(temp.min())
        inrange = lo <= sp <= hi
        exc = float(((temp > hi) | (temp < lo)).mean() * 24)
        notes = [] if inrange else [f"This item must be kept between {lo} and {hi} °C."]
        lvl = "good" if inrange and exc < 0.5 else ("warn" if inrange else "bad")
        return result(f"24 h log: min {tmin:.1f} °C, max {tmax:.1f} °C",
                      (lvl, {"good": "Storage is correct and stable.", "warn": "Correct setting, but door openings caused temperature spikes.",
                             "bad": "Wrong storage temperature for this item; it may spoil."}[lvl]),
                      [("Required range", f"{lo} to {hi} °C"), ("Time out of range", f"{exc:.1f} h"), ("Alarm", "Triggered ⚠️" if exc > 0.2 else "No alarm")],
                      chart=line(pd.DataFrame({"Cabinet temperature (°C)": temp}, index=pd.Index(ts, name="Hour")), "Temperature log"),
                      notes=notes, explain="Spikes come from opening the door. Keep openings short and few.")


CHEMS = {"Sodium chloride (NaCl)": 58.44, "Glucose": 180.16, "Tris base": 121.14, "Copper sulphate (CuSO₄·5H₂O)": 249.69, "Nutrient agar powder": None}


@kind("weigh")
class Weigh(Kind):
    def samples(self):
        return list(CHEMS)

    def params(self):
        d = self.m.get("d", 0.01)
        return [P("target", "Amount to weigh", round(d * 10, 4), self.m.get("cap", 220) * 1.2, 0.5844 if d < 0.001 else 28.0,
                  d * 10 if d < 0.001 else 0.1, "g"),
                S("tare", "Tared with the weighing boat?", ["Yes", "No"], 0, ["Yes"]),
                S("door", "Draft shield / surroundings", ["Doors closed, no draught", "Door open, fan on"], 0, ["Doors closed, no draught"]),
                S("level", "Bubble level centred?", ["Yes", "No"], 0, ["Yes"])]

    def steps(self):
        return [PPE, ST("Check the level bubble and switch on; let it warm up 30 minutes.", "power"),
                ST("Calibrate with the internal or a standard weight.", "calibrate"), ST("Place the weighing boat and press TARE (zero).", "tare"),
                ST("Add the chemical slowly with a clean spatula.", "load"), ST("Close the doors and wait for the stable sign.", "close"),
                ST("Record the mass.", "read"), ST("Clean any spill with a brush and close the balance.", "clean")]

    def run(self, s, v, rng):
        d, cap = self.m.get("d", 0.01), self.m.get("cap", 220)
        tgt = v["target"]
        if tgt > cap:
            return result("OVERLOAD", ("bad", f"Over the capacity of {cap} g. The sensor can be damaged."), [("Capacity", f"{cap} g")])
        noise = d * (1 if v["door"].startswith("Doors") else 25) * (1 if v["level"] == "Yes" else 3)
        boat = 0.0 if v["tare"] == "Yes" else 1.2534
        actual = tgt + rng.normal(0, d * 2)
        ts = np.arange(0, 10, 0.25)
        reading = actual + boat + noise * np.exp(-ts / 2.5) * np.sin(ts * 3) * 4 + rng.normal(0, noise, len(ts))
        final = round(float(reading[-1]) / d) * d
        err = final - tgt
        notes = []
        if tgt < d * 100:
            notes.append(f"Below the minimum weight (about {d * 100:g} g) the relative error is large. Weigh more and dilute.")
        if boat:
            notes.append("You did not tare: the reading includes the weighing boat.")
        mw = CHEMS[s]
        mets = [("Reading", f"{final:.{max(0, -int(math.log10(d)))}f} g"), ("Error", f"{err:+.{max(0, -int(math.log10(d)))}f} g"),
                ("Relative error", f"{abs(err) / tgt * 100:.2f}%")]
        if mw:
            mets.append(("Molarity if dissolved to 100 mL", f"{actual / mw / 0.1:.4f} M"))
        lvl = "good" if abs(err) / tgt < 0.005 else "warn" if abs(err) / tgt < 0.05 else "bad"
        return result(f"Mass = {final:.{max(0, -int(math.log10(d)))}f} g", (lvl, {"good": "Accurate weighing.", "warn": "Small error.", "bad": "Large error."}[lvl]),
                      mets, chart=line(pd.DataFrame({"Display (g)": reading}, index=pd.Index(ts, name="Seconds")), "Display reading until stable"),
                      notes=notes, explain="Wait for the stable sign. Air currents, a tilted balance and skipping tare all cause error.")


MIX_TASKS = {"Dissolve NaCl in water (100 mL)": 1.0, "Resuspend a cell pellet": 1.5, "Dissolve agar powder in cold water": 4.0, "Mix two buffers": 0.5}


@kind("mix")
class Mix(Kind):
    def samples(self):
        return list(MIX_TASKS)

    def params(self):
        if self.m.get("fast"):
            return [P("rpm", "Speed", 0, 3000, 2000, 100, "rpm", (1000, 2800)), P("time", "Time", 1, 60, 10, 1, "s", (3, 30))]
        return [P("rpm", "Speed", 0, 1500 if self.m["id"] == "magnetic-stirrer" else 300, 400 if self.m["id"] == "magnetic-stirrer" else 150,
                  10, "rpm", (200, 900) if self.m["id"] == "magnetic-stirrer" else (80, 220)),
                P("time", "Time", 1, 60, 10, 1, "min", (3, 40))]

    def run(self, s, v, rng):
        hard = MIX_TASKS[s]
        fast = self.m.get("fast")
        scale = 1 / 60 if fast else 1
        k = v["rpm"] / (2000 if fast else 400) / hard * (6 if fast else 0.35)
        ts = np.linspace(0, v["time"], 40)
        hom = 100 * (1 - np.exp(-k * ts * (60 if fast else 1) * scale * (1 if fast else 1)))
        final = float(hom[-1])
        notes = []
        maxrpm = 3000 if fast else (1500 if self.m["id"] == "magnetic-stirrer" else 300)
        if v["rpm"] > 0.9 * maxrpm:
            notes.append("Very high speed: the stir bar can jump or liquid can splash out.")
        if "agar" in s and not fast:
            notes.append("Agar dissolves only on heating to boiling. Mixing alone is not enough.")
            final = min(final, 30)
        lvl = "good" if final > 95 and not notes else "warn" if final > 60 else "bad"
        return result(f"Mixed: {final:.0f}% uniform", (lvl, {"good": "Fully mixed.", "warn": "Partly mixed.", "bad": "Not mixed."}[lvl]),
                      [("Uniformity", f"{final:.0f}%")], chart=line(pd.DataFrame({"Uniformity (%)": hom}, index=pd.Index(ts, name="Time (s)" if fast else "Time (min)")), "Mixing"),
                      notes=notes, explain="Uniformity rises fast at first, then slowly. Harder tasks need more time or heat.")


CF_SAMPLES = {  # needed g, needed min, separates into
    "Whole blood (get serum)": (1000, 10, "serum"), "Bacterial culture (pellet cells)": (4000, 10, "cells"),
    "DNA after ethanol precipitation": (12000, 15, "dna"), "Cell lysate (clear debris)": (10000, 20, "debris"),
    "Mitochondria from liver homogenate": (10000, 15, "organelle"), "Virus particles": (100000, 60, "virus"),
    "Exosomes from cell medium": (100000, 70, "virus"), "Ribosomes": (150000, 120, "virus"),
}


@kind("centrifuge")
class Centrifuge(Kind):
    def samples(self):
        mx = self.rcf(self.m.get("rpm_max", 6000))
        if self.m.get("hct"):
            return ["Blood in capillary (healthy adult)", "Blood in capillary (anaemic patient)", "Blood in capillary (dehydrated patient)"]
        if self.m.get("cyto"):
            return ["CSF sample", "Pleural fluid", "Urine sample"]
        return [k for k, (g, t, _) in CF_SAMPLES.items() if g <= mx * 1.05] or list(CF_SAMPLES)[:2]

    def rcf(self, rpm):
        return 1.118e-5 * self.m.get("radius", 10) * rpm ** 2

    def params(self):
        mx = self.m.get("rpm_max", 6000)
        hct = bool(self.m.get("hct"))
        ps = [P("rpm", "Speed", 500, mx, mx if hct else min(mx, 3000 if mx <= 6000 else mx // 2), max(100, mx // 100), "rpm"),
              P("time", "Time", 1, 180 if mx > 20000 else 60, 5 if hct else 10, 1, "min"),
              S("balance", "Tubes balanced opposite each other?", ["Yes, equal mass opposite", "No, one tube alone"], 0, ["Yes, equal mass opposite"])]
        if self.m.get("cold"):
            ps.append(P("temp", "Temperature", -10, 40, 4, 1, "°C", (2, 8), "Cold protects proteins and RNA."))
        return ps

    def steps(self):
        return [PPE, ST("Close tube caps and check tubes for cracks.", "load"),
                ST("Place tubes opposite each other with equal mass (balance them).", "load", "Unbalanced rotors shake and can break the machine."),
                ST("Close the lid until it locks.", "close"), ST("Set speed (rpm or × g) and time.", "set"),
                ST("Start; do not open until the rotor stops completely.", "start"),
                ST("Take out the tubes gently without shaking the pellet.", "read"), CLEAN]

    def run(self, s, v, rng):
        rpm, t = v["rpm"], v["time"]
        g = self.rcf(rpm)
        if v["balance"].startswith("No"):
            return result("Run stopped: imbalance!", ("bad", "The rotor was unbalanced. The machine shook and stopped. Always balance tubes."),
                          [("RCF", f"{g:,.0f} × g")], notes=["Put a tube with the same mass of water opposite your sample."])
        if self.m.get("hct"):
            pcv = {"healthy": 44, "anaemic": 28, "dehydrated": 55}[next(k for k in ["healthy", "anaemic", "dehydrated"] if k in s)]
            packed = min(1.0, g * t / (10000 * 5))
            read = pcv + (1 - packed) * 12 + rng.normal(0, 0.5)
            return result(f"PCV (hematocrit) = {read:.0f}%", ("good" if packed > 0.95 else "warn",
                          "Cells fully packed." if packed > 0.95 else "Spin longer or faster: cells are not fully packed, so PCV reads too high."),
                          [("RCF", f"{g:,.0f} × g"), ("Normal range", "Men 40 to 54%, women 36 to 48%")],
                          svg_=svg.tube([(1 - read / 100, "#fde68a", "plasma"), (0.02, "#f8fafc", "buffy coat"), (read / 100 - 0.02, "#b91c1c", "red cells")], "Capillary tube"),
                          explain="Low PCV suggests anaemia; high PCV suggests dehydration or polycythaemia.")
        if self.m.get("cyto"):
            frac = min(1.0, g * t / (800 * 5))
            return result(f"Cells on slide: {frac * 100:.0f}% recovered", ("good" if frac > 0.8 else "warn", "Good thin cell spot, ready for staining." if frac > 0.8 else "Few cells reached the slide. Spin a bit longer."),
                          [("RCF", f"{g:,.0f} × g"), ("Cell recovery", f"{frac * 100:.0f}%")])
        need_g, need_t, what = CF_SAMPLES[s]
        done = 1 - math.exp(-3 * (g * t) / (need_g * need_t))
        notes = []
        if g > need_g * 4 and what == "cells":
            notes.append("Very high force can damage cells and make the pellet hard to resuspend.")
        if self.m.get("cold") and v.get("temp", 4) > 10 and what in ("dna", "debris", "organelle", "virus"):
            notes.append("Warm temperature lets enzymes degrade your sample. Use 4 °C.")
        if what == "serum":
            layers = [(0.45 * done + 0.05, "#fde68a", "serum"), (0.03 * done, "#f8fafc", "buffy coat" if done > 0.5 else ""),
                      (1 - 0.48 * done - 0.05, "#991b1b", "red cells" if done > 0.5 else "mixed blood")]
            pic = svg.tube(layers, "After spinning")
        else:
            cloud = "#e5e7eb" if done > 0.9 else "#d6d3d1"
            pic = svg.tube([(1.0, cloud, "clear supernatant" if done > 0.9 else "still cloudy")], "After spinning", pellet=done,
                           pellet_colour={"cells": "#fef3c7", "dna": "#f8fafc", "debris": "#78716c", "organelle": "#a16207", "virus": "#e2e8f0"}[what])
        ts = np.linspace(0, t, 30)
        prog = 100 * (1 - np.exp(-3 * g * ts / (need_g * need_t)))
        lvl = "good" if done > 0.95 and not notes else "warn" if done > 0.6 else "bad"
        return result(f"{done * 100:.0f}% separated at {g:,.0f} × g", (lvl, {"good": "Complete separation.", "warn": "Separation not complete or conditions not ideal.",
                                                                             "bad": "Poor separation. Use more force or time."}[lvl]),
                      [("RCF", f"{g:,.0f} × g"), ("Needed", f"about {need_g:,} × g for {need_t} min"), ("Separation", f"{done * 100:.0f}%")],
                      chart=line(pd.DataFrame({"Separated (%)": prog}, index=pd.Index(ts, name="Time (min)")), "Sedimentation"), svg_=pic, notes=notes,
                      explain="RCF (× g) = 1.118 × 10⁻⁵ × radius (cm) × rpm². Protocols give × g because rpm alone depends on the rotor size.")


@kind("meter")
class Meter(Kind):
    def samples(self):
        return list(self.m["samples"])

    def params(self):
        ps = [P("temp", "Sample temperature", 5, 60, 25, 1, "°C", (20, 30))]
        if self.m.get("calib") or self.m["arch"] in ("meter",):
            ps.insert(0, S("cal", "Calibrated today with standards?", ["Yes (2-point / 3-point)", "No"], 0, ["Yes (2-point / 3-point)"],
                           "Electrodes drift; calibrate every day."))
        ps.append(S("rinse", "Probe rinsed with distilled water between samples?", ["Yes", "No"], 0, ["Yes"]))
        return ps

    def steps(self):
        return [PPE, power(self.m["name"]), ST("Calibrate with standard solutions (e.g. pH 4, 7, 10).", "calibrate", "Calibration links the signal to true values."),
                ST("Rinse the probe with distilled water and blot gently.", "clean"), ST("Dip the probe in the sample (or place drops on the prism).", "load"),
                ST("Wait for a stable reading.", "start"), ST("Record the value with temperature.", "read"),
                ST("Rinse the probe and store it in its storage solution.", "clean")]

    def run(self, s, v, rng):
        name, unit, dec, lo, hi = self.m["q"]
        true = self.m["samples"][s]
        bias = 0.0
        notes = []
        if v.get("cal", "Yes").startswith("No"):
            bias = (0.35 if unit == "" else 0.08 * max(abs(true), 1)) * (1 if rng.random() > 0.5 else -1)
            notes.append("Without calibration the reading has a hidden error.")
        if v.get("rinse") == "No":
            bias += 0.04 * (hi - lo) * 0.05
            notes.append("Carry-over from the last sample changes the reading.")
        if unit == "µS/cm":
            bias += true * 0.02 * (v["temp"] - 25)   # ~2%/°C
        sd = 10 ** (-dec) * 1.5
        ts = np.arange(0, 30, 0.5)
        val = true + bias
        trace = val + (val * 0.15 + (hi - lo) * 0.02) * np.exp(-ts / 4) + rng.normal(0, sd, len(ts))
        final = float(np.clip(trace[-1], lo, hi))
        interp = ""
        if name == "pH":
            interp = "Acidic" if final < 6.5 else "Basic (alkaline)" if final > 7.5 else "About neutral"
        elif unit == "µS/cm":
            interp = "Very pure water" if final < 5 else "Drinking-water range" if final < 1500 else "High salt content"
        elif unit == "NTU":
            interp = "Meets drinking-water limit (below 1 NTU)" if final < 1 else "Cloudy, not drinkable without treatment" if final > 5 else "Acceptable (1 to 5 NTU)"
        elif unit == "aw":
            interp = "Safe from most microbes (below 0.6)" if final < 0.6 else "Moulds can grow" if final < 0.9 else "Bacteria can grow, short shelf life"
        lvl = "good" if not notes else "warn"
        return result(f"{name}: {final:.{dec}f} {unit}", (lvl, "Stable, reliable reading." if lvl == "good" else "Reading taken, but technique errors may affect it."),
                      [(name, f"{final:.{dec}f} {unit}"), ("Meaning", interp or "Recorded"), ("Temperature", f"{v['temp']} °C")],
                      chart=line(pd.DataFrame({f"{name} {unit}".strip(): trace}, index=pd.Index(ts, name="Seconds")), "Reading settling"),
                      notes=notes, explain="Always wait for the reading to settle and note the temperature, because many readings change with temperature.")


@kind("purify")
class Purify(Kind):
    def samples(self):
        return ["Tap water (450 µS/cm)", "Hard bore-well water (900 µS/cm)", "RO water (20 µS/cm)"]

    def params(self):
        if self.m.get("mode") == "deionise":
            return [P("used", "Resin used up", 0, 100, 20, 5, "%", (0, 70), "Replace the cartridge before it is exhausted."),
                    P("flow", "Flow rate", 1, 60, 10, 1, "L/h", (2, 30))]
        return [P("hours", "Run time", 0.5, 8, 2, 0.5, "h"), S("first", "Discard the first 10 minutes of output?", ["Yes", "No"], 0, ["Yes"]),
                S("clean", "Boiler descaled this month?", ["Yes", "No"], 0, ["Yes"])]

    def run(self, s, v, rng):
        feed = float(s.split("(")[1].split()[0])
        if self.m.get("mode") == "deionise":
            exhausted = v["used"] / 100 * (feed / 450)
            res = 18.2 * max(0.02, 1 - exhausted ** 3) / (1 + v["flow"] / 80)
            cond = 1 / res
            lvl = "good" if res > 10 else "warn" if res > 1 else "bad"
            return result(f"Output: {res:.1f} MΩ·cm", (lvl, {"good": "Ultrapure water, fine for HPLC and PCR.", "warn": "Usable for general work only.",
                                                             "bad": "Resin exhausted. Replace the cartridge."}[lvl]),
                          [("Resistivity", f"{res:.2f} MΩ·cm"), ("Conductivity", f"{cond:.3f} µS/cm"), ("Type", "Type 1" if res > 10 else "Type 2/3")],
                          explain="Resistivity of perfect water is 18.2 MΩ·cm. As the resin fills with ions, quality drops.")
        cond = 1.5 + feed * 0.002 + (2.5 if v["first"] == "No" else 0) + (1.5 if v["clean"] == "No" else 0) + rng.normal(0, 0.1)
        vol = v["hours"] * 4 * (0.85 if v["clean"] == "No" else 1)
        return result(f"Produced {vol:.1f} L, {cond:.1f} µS/cm", ("good" if cond < 3 else "warn", "Good distilled water." if cond < 3 else "Quality below normal distilled water."),
                      [("Volume", f"{vol:.1f} L"), ("Conductivity", f"{cond:.2f} µS/cm"), ("pH", f"{5.6 + rng.normal(0, 0.1):.1f} (CO₂ from air)")],
                      explain="Distilled water is slightly acidic because it absorbs CO₂ from air. Conductivity below 3 µS/cm is normal.")


AIR_TASKS = {
    "fume": {"Diluting concentrated HCl": "chem", "Using chloroform for DNA extraction": "chem", "Handling TB sputum (wrong cabinet!)": "bio"},
    "bsc": {"Handling TB sputum": "bio", "Animal cell culture": "sterile", "Using lots of volatile solvent (wrong cabinet!)": "chem"},
    "laf": {"Pouring agar plates": "sterile", "Plant tissue culture": "sterile", "Handling a pathogen (wrong cabinet!)": "bio"},
}


@kind("airflow")
class Airflow(Kind):
    def samples(self):
        return list(AIR_TASKS[self.m.get("mode", "fume")])

    def params(self):
        ps = [P("fan", "Fan speed", 0, 100, 80, 5, "%", (60, 100))]
        if self.m.get("mode") in ("fume", "bsc"):
            ps.append(P("sash", "Sash (front glass) height", 10, 60, 30, 1, "cm", (20, 35) if self.m.get("mode") == "bsc" else (25, 45)))
        ps.append(P("pre", "Run blower before work", 0, 30, 15, 1, "min", (10, 30)))
        ps.append(S("grille", "Front grille clear of items?", ["Yes", "No, notebook on the grille"], 0, ["Yes"]))
        return ps

    def steps(self):
        uv = self.m.get("mode") in ("bsc", "laf")
        return [PPE, ST("Switch on the blower (and UV for 15 min with the sash closed)." if uv else "Switch on the exhaust fan and check the airflow alarm.", "power"),
                ST("Wipe the work surface with 70% ethanol.", "clean"), ST("Set the sash to the marked working height.", "set"),
                ST("Place only needed items inside, at least 15 cm from the front.", "load", "Items near the front disturb the air curtain."),
                ST("Work slowly with calm arm movements.", "start"), ST("Check the airflow reading and record it.", "read"), CLEAN]

    def run(self, s, v, rng):
        mode = self.m.get("mode", "fume")
        need = AIR_TASKS[mode][s]
        sash = v.get("sash", 30)
        vel = 0.5 * v["fan"] / 80 * (30 / sash if mode != "laf" else 1) * (0.8 if v["grille"].startswith("No") else 1)
        notes = []
        wrong = "wrong" in s
        if wrong:
            notes.append({"fume": "A fume hood protects you from chemicals only; samples are not sterile and infectious aerosols are not filtered.",
                          "bsc": "A biosafety cabinet recirculates air; large solvent amounts can build up. Use a fume hood.",
                          "laf": "A laminar flow cabinet blows air toward your face. Never use it with pathogens; use a biosafety cabinet."}[mode])
        lo, hi = (0.4, 0.6) if mode == "fume" else (0.38, 0.55)
        ok = lo <= vel <= hi * 1.3 and not wrong
        particles = int(max(0, 3520 * (1 - min(1, v["pre"] / 15)) * 3 + rng.normal(10, 5))) if mode != "fume" else None
        mets = [("Air velocity", f"{vel:.2f} m/s"), ("Target", f"{lo} to {hi} m/s")]
        if particles is not None:
            mets.append(("Particles ≥0.5 µm per m³", f"{particles:,}"))
            mets.append(("Clean-air class", "ISO 5 (Grade A) ✅" if particles <= 3520 else "Not ISO 5 ❌"))
            if particles > 3520:
                notes.append("Run the blower at least 10 to 15 minutes before work to purge particles.")
        return result("Containment OK" if ok else "Containment NOT OK", ("good", "Safe to work.") if ok else ("bad", "Not safe for this task."),
                      mets, notes=notes, explain="Face velocity or downflow must stay in range. Too low lets fumes or aerosols escape; too high makes eddies.")


@kind("vacuum")
class Vacuum(Kind):
    def samples(self):
        return ["Vacuum filtration of 500 mL medium", "Evacuating a vacuum desiccator", "Rotary evaporator (remove ethanol)"]

    def params(self):
        return [P("time", "Pump time", 1, 30, 5, 1, "min"), S("trap", "Trap flask between pump and sample?", ["Yes", "No"], 0, ["Yes"]),
                S("seal", "All joints greased and sealed?", ["Yes", "Leaky tubing"], 0, ["Yes"])]

    def run(self, s, v, rng):
        ult = 5 if v["seal"] == "Yes" else 180
        ts = np.linspace(0, v["time"], 60)
        p = ult + (1013 - ult) * np.exp(-ts / 0.8)
        notes = []
        if v["trap"] == "No":
            notes.append("Without a trap, liquid or vapour can enter the pump oil and ruin the pump.")
        final = float(p[-1])
        return result(f"Pressure reached: {final:.0f} mbar", ("good" if final < 50 and not notes else "warn", "Good vacuum." if final < 50 else "Poor vacuum: check for leaks."),
                      [("Final pressure", f"{final:.0f} mbar"), ("Atmosphere", "1013 mbar")],
                      chart=line(pd.DataFrame({"Pressure (mbar)": p}, index=pd.Index(ts, name="Time (min)")), "Pump-down"), notes=notes,
                      explain="Lower pressure filters faster and lowers boiling points (ethanol boils near 25 °C at 80 mbar).")


@kind("desiccate")
class Desiccate(Kind):
    def samples(self):
        return ["Hot crucible after ashing (25.0000 g)", "Hygroscopic NaOH pellets", "Dried filter paper"]

    def params(self):
        return [P("time", "Time in desiccator", 5, 120, 30, 5, "min", (20, 120)), S("gel", "Silica gel colour", ["Blue (dry, active)", "Pink (used, wet)"], 0, ["Blue (dry, active)"]),
                S("lid", "Lid greased and closed?", ["Yes", "No"], 0, ["Yes"])]

    def run(self, s, v, rng):
        wet = v["gel"].startswith("Pink") or v["lid"] == "No"
        ts = np.linspace(0, v["time"], 40)
        gain = (0.0080 if wet else 0.0004) * (1 - np.exp(-ts / 20))
        mass = 25.0 + gain + rng.normal(0, 0.00005, len(ts))
        return result(f"Mass after cooling: {mass[-1]:.4f} g", ("good", "Constant weight, no moisture gained.") if not wet else ("bad", "Sample picked up moisture."),
                      [("Moisture gained", f"{gain[-1] * 1000:.2f} mg")], chart=line(pd.DataFrame({"Mass (g)": mass}, index=pd.Index(ts, name="Time (min)")), "Mass while cooling"),
                      explain="Regenerate pink silica gel by heating at 120 °C until blue again.")


@kind("flame")
class Flame(Kind):
    def samples(self):
        return ["Sterilise an inoculation loop", "Heat a test tube of water"]

    def params(self):
        return [P("air", "Air hole open", 0, 100, 80, 5, "%", (60, 100)), P("gas", "Gas flow", 10, 100, 50, 5, "%", (30, 70))]

    def steps(self):
        return [PPE, ST("Check the tubing for cracks and clear the bench of paper and alcohol.", "power"),
                ST("Close the air hole, light the striker, then open the gas.", "flame", "Lighting with the air closed avoids a flash back."),
                ST("Open the air hole slowly until the flame is blue with an inner cone.", "set"),
                ST("Heat the loop in the hottest part (tip of the inner blue cone) until red hot.", "start"),
                ST("Let the loop cool for 10 seconds before touching culture.", "wait"), ST("Turn off the gas when done.", "clean")]

    def run(self, s, v, rng):
        a, g = v["air"], v["gas"]
        T = 800 + 700 * a / 100 - 3 * abs(g - 50)
        kind_ = "Blue roaring flame (non-luminous)" if a > 55 else "Yellow sooty flame (luminous, safety flame)"
        ok = T > 1100
        return result(kind_, ("good", "Hot enough. Loop glows red hot and is sterile.") if ok else ("warn", "Flame not hot enough. Open the air hole."),
                      [("Flame temperature", f"{T:.0f} °C"), ("Soot", "None" if a > 55 else "Yes, blackens glass")],
                      explain="More air gives complete combustion: a blue, hot, clean flame. The yellow flame is only used as a visible safety flame.")
