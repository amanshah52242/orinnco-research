"""Microscopy, spectroscopy and chromatography tests."""
import math

import numpy as np
import pandas as pd

from core import labtools_svg as svg
from core.labtools_sim import CLEAN, PPE, Kind, P, S, ST, kind, line, power, result

# ---------------- microscopy ----------------
SPECIMENS = {
    "bright": ["Gram stain (E. coli and S. aureus)", "Blood smear (Leishman stain)", "Onion peel cells", "Human cheek cells", "Yeast cells"],
    "phase": ["Live cultured cells (HeLa)", "Live yeast cells", "Pond water protozoa"],
    "fluor": ["DAPI-stained nuclei", "GFP-expressing cells", "TB bacilli (auramine stain)"],
    "confocal": ["Stained tissue section (3D)", "Mitochondria and nuclei in cells"],
    "dark": ["Spirochetes (Treponema)", "Live motile bacteria"],
    "polar": ["Urate crystals (gout joint fluid)", "Starch grains", "Polyester fibre"],
    "stereo": ["Bacterial colonies on a plate", "Mosquito", "Seed surface"],
    "sem": ["Pollen grain surface", "Bacteria on a surface", "Gold nanoparticles"],
    "tem": ["Virus particles", "Mitochondria inside a cell"],
    "afm": ["DNA strands on mica", "Polymer film surface"],
}
OBJ = {"stereo": ["0.7×", "1×", "2×", "3×", "4.5×"], "sem": ["500×", "5,000×", "20,000×", "100,000×"],
       "tem": ["5,000×", "20,000×", "100,000×", "400,000×"], "afm": ["50 µm scan", "10 µm scan", "2 µm scan", "500 nm scan"]}
BEST_OBJ = {"Gram stain": "100×", "Blood smear": "100×", "Onion": "10×", "cheek": "40×", "Yeast cells": "40×", "HeLa": "10×", "Live yeast": "40×",
            "protozoa": "10×", "DAPI": "40×", "GFP": "40×", "TB bacilli": "40×", "Spirochetes": "100×", "motile": "40×", "Urate": "40×", "Starch": "40×",
            "fibre": "10×", "colonies": "1×", "Mosquito": "2×", "Seed": "3×", "Pollen": "5,000×", "Bacteria on": "20,000×", "nanoparticles": "100,000×",
            "Virus": "100,000×", "Mitochondria inside": "20,000×", "DNA strands": "2 µm scan", "Polymer": "10 µm scan", "tissue section": "40×",
            "Mitochondria and": "100×"}


def _objs(spec, mode, zoom, rng):
    """Shapes for the field of view. zoom > 1 means bigger objects."""
    o = []
    z = zoom

    def add(n, **kw):
        for _ in range(n):
            d = dict(kw)
            d["x"], d["y"] = rng.uniform(-0.95, 0.95), rng.uniform(-0.95, 0.95)
            d["rot"] = rng.uniform(0, 180)
            for k in ("rx", "ry"):
                d[k] = kw[k] * z * rng.uniform(0.85, 1.15)
            o.append(d)
    n = int(max(3, min(60, 40 / z)))
    if "Gram" in spec:
        add(n, shape="rect", rx=4, ry=1.6, fill="#db2777")
        add(n, rx=1.6, ry=1.6, fill="#5b21b6")
    elif "Blood smear" in spec:
        add(n, rx=7, ry=7, fill="#f9a8d4", stroke="#be185d")
        add(max(1, n // 15), rx=9, ry=9, fill="#c4b5fd", stroke="#4c1d95", w=4)
    elif "Onion" in spec:
        for i in range(-3, 4):
            for j in range(-2, 3):
                o.append(dict(shape="rect", x=i * 0.28 + (j % 2) * 0.1, y=j * 0.4, rx=16 * z, ry=6 * z, fill="#fef3c7", stroke="#a16207", rot=0))
                o.append(dict(x=i * 0.28 + (j % 2) * 0.1, y=j * 0.4, rx=2 * z, ry=2 * z, fill="#a16207"))
    elif "cheek" in spec:
        add(max(3, n // 6), rx=12, ry=9, fill="#bfdbfe", stroke="#1d4ed8")
    elif "Yeast" in spec or "yeast" in spec:
        add(n, rx=3, ry=2.6, fill="#d6d3d1" if mode == "phase" else "#a78bfa", stroke="#57534e")
    elif "HeLa" in spec:
        add(max(4, n // 4), rx=10, ry=6, fill="#e5e7eb", stroke="#f8fafc", w=2)
    elif "protozoa" in spec:
        add(max(3, n // 8), rx=10, ry=5, fill="#d1d5db", stroke="#f8fafc", w=2)
    elif "DAPI" in spec or "nuclei" in spec:
        add(max(5, n // 3), rx=5, ry=4, fill="#60a5fa")
    elif "GFP" in spec:
        add(max(5, n // 4), rx=9, ry=6, fill="#4ade80", op=0.7)
    elif "TB" in spec:
        add(max(4, n // 3), shape="rect", rx=3, ry=0.8, fill="#facc15")
    elif "Spirochetes" in spec:
        for _ in range(max(3, n // 5)):
            o.append(dict(shape="path", x=rng.uniform(-0.8, 0.8), y=rng.uniform(-0.8, 0.8), rot=rng.uniform(0, 180),
                          d="M0 0 " + " ".join(f"q {3 * z} {-3 * z} {6 * z} 0 t {6 * z} 0" for _ in range(3)), fill="#e2e8f0", w=1.2))
    elif "motile" in spec:
        add(n, shape="rect", rx=3, ry=1.2, fill="#e2e8f0")
    elif "Urate" in spec:
        add(max(5, n // 3), shape="rect", rx=9, ry=1, fill="#fde047")
    elif "Starch" in spec:
        add(max(5, n // 3), rx=5, ry=5, fill="#93c5fd", stroke="#f472b6", w=2)
    elif "fibre" in spec:
        add(4, shape="rect", rx=60, ry=3, fill="#f472b6")
    elif "colonies" in spec:
        add(max(6, n // 2), rx=5, ry=5, fill="#fef3c7", stroke="#a16207")
    elif "Mosquito" in spec:
        o.append(dict(x=0, y=0, rx=40 * z, ry=8 * z, fill="#57534e", rot=10))
        for k in range(6):
            o.append(dict(shape="rect", x=-0.1 + 0.05 * k, y=0.1 + 0.03 * k, rx=30 * z, ry=0.8, fill="#292524", rot=40 + 15 * k))
    elif "Seed" in spec:
        o.append(dict(x=0, y=0, rx=70 * z, ry=45 * z, fill="#a16207"))
        add(30, rx=2, ry=2, fill="#713f12")
    elif "Pollen" in spec:
        o.append(dict(x=0, y=0, rx=50 * z / 5, ry=50 * z / 5, fill="#9ca3af", stroke="#e5e7eb", w=2))
        for a in range(16):
            o.append(dict(x=math.cos(a) * 0.17 * z / 5, y=math.sin(a) * 0.17 * z / 5, rx=3 * z / 5, ry=3 * z / 5, fill="#e5e7eb"))
    elif "Bacteria on" in spec:
        add(n, shape="rect", rx=4, ry=1.8, fill="#9ca3af", stroke="#e5e7eb")
    elif "nanoparticles" in spec:
        add(n, rx=2, ry=2, fill="#e5e7eb")
    elif "Virus" in spec:
        add(max(5, n // 2), rx=4, ry=4, fill="#374151", stroke="#111827", w=2)
    elif "Mitochondria" in spec:
        add(max(4, n // 4), rx=10, ry=4, fill="#f87171" if mode == "confocal" else "#6b7280", stroke="#1f2937")
        if mode == "confocal":
            add(3, rx=8, ry=7, fill="#60a5fa")
    elif "tissue" in spec:
        add(n, rx=4, ry=3, fill="#60a5fa")
        add(n // 2, shape="rect", rx=6, ry=1, fill="#f87171")
    else:
        add(n, rx=3, ry=3, fill="#7c3aed")
    return o


@kind("microscope")
class Microscope(Kind):
    def mode(self):
        return self.m.get("img", "bright")

    def samples(self):
        md = self.mode()
        return SPECIMENS.get(md, SPECIMENS["bright"]) if md != "digital" else SPECIMENS["bright"]

    def objectives(self):
        return OBJ.get(self.mode(), ["4×", "10×", "40×", "100×"])

    def params(self):
        ps = [S("obj", "Objective / magnification", self.objectives(), 1),
              P("focus", "Focus knob position", 0, 100, 30, 1, "", None, "Find the sharp position: start with coarse focus at low power."),
              P("light", "Light / beam intensity", 0, 100, 60, 5, "%", (40, 80))]
        if self.mode() in ("bright", "dark", "digital") and "100×" in self.objectives():
            ps.append(S("oil", "Immersion oil (needed for 100×)", ["No oil", "Oil added"], 0))
        if self.mode() in ("fluor", "confocal"):
            ps.append(S("filter", "Filter / laser", ["Blue (DAPI, 405 nm)", "Green (GFP/FITC, 488 nm)", "Red (TRITC, 561 nm)"], 1))
        return ps

    def steps(self):
        md = self.mode()
        if md in ("sem", "tem"):
            return [PPE, ST("Prepare the sample: fix, dry and coat (SEM) or cut ultra-thin sections on a grid (TEM).", "load"),
                    ST("Load the sample through the airlock and pump down to high vacuum.", "close", "Electrons are stopped by air."),
                    ST("Switch on the beam (high voltage) at low magnification.", "power"), ST("Find your area and focus; correct astigmatism.", "set"),
                    ST("Increase magnification step by step, refocusing each time.", "start"), ST("Capture the image and add a scale bar.", "read"),
                    ST("Turn off the beam, vent and remove the sample.", "clean")]
        if md == "afm":
            return [PPE, ST("Mount the sample on a magnetic disc.", "load"), ST("Fit the cantilever and align the laser on it.", "set"),
                    ST("Approach the tip to the surface automatically.", "close"), ST("Choose scan size and start scanning.", "start"),
                    ST("Flatten and save the height image.", "read"), CLEAN]
        return [PPE, ST("Clean the lenses with lens paper and switch on the light.", "power"),
                ST("Place the slide on the stage and fix it with the clips.", "load"),
                ST("Start with the lowest objective and focus with the coarse knob.", "set", "Low power has the widest field and is safe for the lens."),
                ST("Centre the area of interest and move to higher power; use only the fine knob.", "start"),
                ST("For 100×, add one drop of immersion oil.", "oil", "Oil has the same refractive index as glass, so light is not lost."),
                ST("Adjust the light and condenser, then observe and draw or photograph.", "read"),
                ST("Lower the stage, remove the slide, clean oil off the 100× lens and switch off.", "clean")]

    def run(self, s, v, rng):
        md = self.mode()
        objs = self.objectives()
        oi = objs.index(v["obj"]) if v["obj"] in objs else 1
        best = next((b for k, b in BEST_OBJ.items() if k in s), objs[min(2, len(objs) - 1)])
        bi = objs.index(best) if best in objs else oi
        sharp_at = 42 + 6 * oi + (sum(map(ord, s)) % 7)
        blur = abs(v["focus"] - sharp_at) / 5.0
        notes = []
        if v.get("oil") == "No oil" and v["obj"] == "100×":
            blur += 3
            notes.append("At 100× you need immersion oil, otherwise the image is dim and blurry.")
        if v.get("oil") == "Oil added" and v["obj"] != "100×":
            notes.append("Oil is only for the 100× lens. It will smear the 40× lens.")
        if md in ("fluor", "confocal"):
            want = "Blue" if ("DAPI" in s or "nuclei" in s) else "Green" if ("GFP" in s or "TB" in s) else None
            if want and not v["filter"].startswith(want):
                notes.append(f"Wrong filter: this stain shows with the {want.lower()} filter.")
        light = v["light"] / 60
        zoom = [0.35, 0.6, 1.0, 1.7, 2.4][oi] if len(objs) > 4 else [0.35, 0.75, 1.5, 2.6][oi]
        shapes = _objs(s, md, zoom, rng)
        if md in ("fluor", "confocal") and any("Wrong filter" in n for n in notes):
            shapes = []
        if md == "afm":
            n = 24
            hgt = [[0.25 + 0.15 * math.sin(i * 0.7 * zoom) * math.cos(j * 0.6 * zoom) + (0.5 if ("DNA" in s and abs(math.sin(i * 0.5) * 6 - j + 12) < 1.2) else 0)
                    + rng.normal(0, 0.04) for j in range(n)] for i in range(n)]
            pic = svg.surface(hgt, f"Height map, {v['obj']}")
        else:
            pic = svg.field(shapes, md, blur=min(blur, 8), title=f"{s} at {v['obj']}", bright=light,
                            scale_label={0: "100 µm", 1: "20 µm", 2: "5 µm", 3: "2 µm", 4: "1 µm"}.get(oi, "") if md not in ("sem", "tem") else
                            {0: "20 µm", 1: "2 µm", 2: "500 nm", 3: "100 nm"}.get(oi, ""))
        focus_q = max(0, 100 - blur * 25)
        if oi != bi:
            notes.append(f"Tip: {best} is the usual magnification for {s.split('(')[0].strip().lower()}.")
        if v["light"] < 25:
            notes.append("Too little light: the image is dark.")
        if v["light"] > 90:
            notes.append("Too much light washes out detail. Lower it or close the diaphragm a little.")
        total = v["obj"] if md in ("sem", "tem", "afm", "stereo") else f"{int(v['obj'].rstrip('×')) * 10}×"
        if md == "stereo":
            total = f"{float(v['obj'].rstrip('×')) * 10:g}×"
        lvl = "good" if focus_q > 80 and not notes else "warn" if focus_q > 40 else "bad"
        return result(f"Image at {total}: {'sharp' if focus_q > 80 else 'blurry' if focus_q < 40 else 'slightly soft'}",
                      (lvl, {"good": "Clear image. Well done!", "warn": "Image visible but can be better.", "bad": "Out of focus. Turn the focus knob slowly."}[lvl]),
                      [("Total magnification", total), ("Focus quality", f"{focus_q:.0f}%"),
                       ("Hint", "Sharp near focus " + ("higher" if v["focus"] < sharp_at else "lower") if focus_q < 90 else "In focus")],
                      svg_=pic, notes=notes, explain="Total magnification = objective × eyepiece (10×). Always focus at low power first, then go higher.")


# ---------------- spectroscopy ----------------
UV = {  # peak nm, width nm, epsilon-like abs per unit, unit, true conc
    "Protein (BSA) 1 mg/mL": ([(280, 15, 0.66)], "mg/mL", 1.0, 0.66), "DNA 50 µg/mL": ([(260, 18, 1.0)], "µg/mL", 50, 0.02),
    "Methylene blue 5 µM": ([(664, 25, 0.38), (610, 30, 0.15)], "µM", 5, 0.076), "Potassium permanganate 0.2 mM": ([(525, 30, 0.48), (545, 20, 0.4)], "mM", 0.2, 2.4),
    "Riboflavin (vitamin B2) 10 µM": ([(445, 35, 0.12), (370, 30, 0.1), (267, 20, 0.33)], "µM", 10, 0.012),
    "Unknown copper sulphate": ([(800, 120, 0.55)], "mM", 45, 0.0122),
}


@kind("spectrum")
class Spectrum(Kind):
    def samples(self):
        if self.m.get("mode") == "nano":
            return ["Plasmid DNA (clean)", "Genomic DNA with protein contamination", "RNA from cells", "DNA with phenol/salt carry-over", "Purified protein (A280)"]
        return list(UV)

    def params(self):
        if self.m.get("mode") == "nano":
            return [S("type", "Sample type setting", ["dsDNA", "RNA", "Protein A280"], 0),
                    S("blank", "Blanked with the same buffer?", ["Yes", "No (blanked with air)"], 0, ["Yes"]),
                    S("clean", "Pedestals wiped between samples?", ["Yes", "No"], 0, ["Yes"])]
        return [P("wl", "Wavelength", 190, 1100, 500, 1, "nm"),
                S("blank", "Blank (reference) measured first?", ["Yes, with the same solvent", "No"], 0, ["Yes, with the same solvent"]),
                S("cuv", "Cuvette", ["Quartz", "Glass", "Plastic"], 0),
                P("dil", "Dilution factor", 1, 50, 1, 1, "×", None, "Dilute so the absorbance falls between 0.1 and 1.0.")]

    def steps(self):
        if self.m.get("mode") == "nano":
            return [PPE, power(self.m["name"]), ST("Clean the pedestals with water and lint-free tissue.", "clean"),
                    ST("Pick the sample type (dsDNA, RNA or protein).", "set"), ST("Blank with 1 µL of the same buffer.", "calibrate"),
                    ST("Load 1 µL of sample and lower the arm.", "load"), ST("Measure and read concentration and ratios.", "read"),
                    ST("Wipe the pedestals and close the arm.", "clean")]
        return [PPE, ST("Switch on and let the lamps warm up 15 to 20 minutes.", "power", "A cold lamp drifts."),
                ST("Choose the wavelength of maximum absorbance (λmax).", "set"),
                ST("Fill a cuvette with the blank (solvent) and set zero absorbance.", "calibrate", "This removes absorbance of the solvent and cuvette."),
                ST("Rinse the cuvette with sample, fill 3/4 and wipe the clear faces.", "load", "Fingerprints absorb light."),
                ST("Place it in the holder with the clear sides in the light path and close the lid.", "close"),
                ST("Measure the absorbance (or scan a spectrum).", "start"), ST("Calculate concentration with Beer-Lambert law.", "read"), CLEAN]

    def run(self, s, v, rng):
        if self.m.get("mode") == "nano":
            return self.run_nano(s, v, rng)
        peaks, unit, conc, per = UV[s]
        wl = np.arange(190, 1101, 2)
        dil = v["dil"]
        absb = sum(h * np.exp(-((wl - c) / w) ** 2) for c, w, h in peaks) * conc / dil / (conc if per else 1) * (per * conc / max(h for _, _, h in peaks) if False else 1)
        absb = sum(h * np.exp(-((wl - c) / w) ** 2) for c, w, h in peaks) / max(h for _, _, h in peaks) * (per * conc / dil)
        absb = absb + 0.01
        notes = []
        if v["cuv"] != "Quartz":
            cut = 340 if v["cuv"] == "Glass" else 300
            absb = np.where(wl < cut, absb + 3.0, absb)
        if v["blank"] == "No":
            absb = absb + 0.25
            notes.append("Without a blank the solvent and cuvette absorbance is added to your result.")
        absb = absb + rng.normal(0, 0.003, len(wl))
        A = float(np.interp(v["wl"], wl, absb))
        lmax = max(peaks, key=lambda p: p[2])[0]
        est = A * dil / per
        if v["cuv"] != "Quartz" and v["wl"] < (340 if v["cuv"] == "Glass" else 300):
            notes.append(f"{v['cuv']} cuvettes absorb UV light below about {340 if v['cuv'] == 'Glass' else 300} nm. Use quartz.")
        if abs(v["wl"] - lmax) > 15:
            notes.append(f"Measure at λmax = {lmax} nm for best sensitivity.")
        if A > 1.5:
            notes.append("Absorbance above 1.5 is not reliable. Dilute the sample.")
        if A < 0.1:
            notes.append("Absorbance below 0.1 is noisy. Use a more concentrated sample or less dilution.")
        df = pd.DataFrame({"Absorbance": np.clip(absb, 0, 4)}, index=pd.Index(wl, name="Wavelength (nm)"))
        lvl = "good" if not notes else "warn"
        return result(f"A at {v['wl']} nm = {A:.3f}", (lvl, f"Concentration = {est:.3g} {unit}" + (" (accurate)" if lvl == "good" else " (check the notes)")),
                      [("Absorbance", f"{A:.3f}"), ("λmax of this sample", f"{lmax} nm"), ("Concentration", f"{est:.3g} {unit}"), ("True value", f"{conc:g} {unit}"),
                       ("Transmittance", f"{100 * 10 ** (-A):.1f}%")], chart=line(df, "Absorption spectrum"), notes=notes,
                      explain="Beer-Lambert law: A = ε·c·l. With a 1 cm cuvette, concentration = A ÷ ε × dilution.")

    def run_nano(self, s, v, rng):
        base = {"Plasmid DNA (clean)": (250, 1.88, 2.15), "Genomic DNA with protein contamination": (180, 1.55, 1.9), "RNA from cells": (420, 2.05, 2.1),
                "DNA with phenol/salt carry-over": (300, 1.8, 1.2), "Purified protein (A280)": (2.1, 0.57, 0.6)}[s]
        conc, r280, r230 = base
        factor = {"dsDNA": 50, "RNA": 40, "Protein A280": 1}[v["type"]]
        true_type = "Protein A280" if "protein (A280)" in s.lower() or "Purified protein" in s else "RNA" if "RNA" in s else "dsDNA"
        notes = []
        a260 = conc / {"dsDNA": 50, "RNA": 40, "Protein A280": 1}[true_type] if true_type != "Protein A280" else conc * r280
        shown = a260 * factor if v["type"] != "Protein A280" else conc
        if v["type"] != true_type:
            notes.append(f"Wrong sample type: this is {true_type}. The concentration factor is wrong.")
        if v["blank"].startswith("No"):
            shown *= 1.12
            notes.append("Blank with the same buffer, not air.")
        if v["clean"] == "No":
            shown *= 1.05 + rng.uniform(0, 0.1)
            notes.append("Leftover sample on the pedestal adds to the next reading.")
        shown += rng.normal(0, 1)
        wl = np.arange(220, 351, 2)
        spec = a260 * (np.exp(-((wl - 260) / 22) ** 2) + 0.45 * np.exp(-((wl - 230) / 10) ** 2) / r230 * 2) if true_type != "Protein A280" else \
            conc * np.exp(-((wl - 280) / 14) ** 2) + conc * 2 * np.exp(-((wl - 220) / 8) ** 2)
        good = (r280 >= 1.8 and r230 >= 1.8) or true_type == "Protein A280"
        if not good:
            notes.append("260/280 below 1.8 suggests protein; 260/230 below 1.8 suggests salt, phenol or guanidine.")
        unit = "ng/µL" if v["type"] != "Protein A280" else "mg/mL"
        return result(f"{shown:.1f} {unit}", ("good" if good and len(notes) <= 1 and not any("Wrong" in n for n in notes) else "warn",
                                             "Pure sample, ready for PCR or sequencing." if good else "Impure sample. Clean it up before use."),
                      [("Concentration", f"{shown:.1f} {unit}"), ("A260/280", f"{r280:.2f}"), ("A260/230", f"{r230:.2f}"),
                       ("Pure DNA / RNA", "≈1.8 / ≈2.0")], chart=line(pd.DataFrame({"Absorbance (10 mm)": spec}, index=pd.Index(wl, name="Wavelength (nm)")), "Spectrum"),
                      notes=notes, explain="1 A260 = 50 ng/µL dsDNA or 40 ng/µL RNA. Purity ratios show protein (280) or chemical (230) contamination.")


IR = {"Ethanol": [(3350, 60, 0.8, "O–H stretch (alcohol)"), (2970, 25, 0.6, "C–H stretch"), (1050, 20, 0.85, "C–O stretch")],
      "Acetone": [(1715, 15, 0.95, "C=O stretch (ketone)"), (2960, 20, 0.3, "C–H stretch"), (1360, 15, 0.5, "CH₃ bend")],
      "Aspirin": [(1750, 12, 0.85, "C=O ester"), (1690, 12, 0.85, "C=O acid"), (3000, 120, 0.5, "O–H acid (broad)"), (1190, 15, 0.6, "C–O stretch")],
      "Polyethylene (plastic bag)": [(2915, 12, 0.95, "C–H stretch"), (2848, 10, 0.9, "C–H stretch"), (1470, 8, 0.5, "CH₂ bend"), (720, 6, 0.4, "CH₂ rock")],
      "Glucose": [(3300, 120, 0.8, "O–H (many)"), (1030, 40, 0.9, "C–O stretch"), (2900, 30, 0.3, "C–H stretch")],
      "Graphene / carbon (Raman)": [(1580, 20, 0.6, "G band"), (2700, 35, 0.9, "2D band"), (1350, 20, 0.2, "D band (defects)")]}


@kind("irspec")
class IRSpec(Kind):
    def samples(self):
        s = list(IR)
        return s if self.m.get("raman") else s[:-1]

    def params(self):
        if self.m.get("raman"):
            return [P("laser", "Laser power", 1, 100, 20, 1, "%", (5, 50), "Too much power burns the sample."), P("scans", "Accumulations", 1, 64, 8, 1, "")]
        return [P("scans", "Number of scans", 1, 64, 16, 1, "", (8, 64)), S("bg", "Background (air) scan first?", ["Yes", "No"], 0, ["Yes"]),
                S("prep", "Sample prep", ["Clean ATR crystal, good contact", "Thick wet sample, poor contact"], 0, ["Clean ATR crystal, good contact"])]

    def steps(self):
        return [PPE, power(self.m["name"]), ST("Clean the crystal/window with isopropanol.", "clean"), ST("Collect a background scan with nothing on it.", "calibrate",
                "The background removes CO₂ and water vapour bands from air."), ST("Place the sample and press it on the crystal.", "load"),
                ST("Set the number of scans and start.", "start"), ST("Label the main peaks and compare with a library.", "read"), CLEAN]

    def run(self, s, v, rng):
        raman = bool(self.m.get("raman"))
        x = np.arange(400, 4001, 4)
        peaks = IR[s]
        sig = sum(h * np.exp(-((x - c) / w) ** 2) for c, w, h, _ in peaks)
        noise = 0.08 / math.sqrt(v["scans"])
        notes = []
        if not raman and v["bg"] == "No":
            sig = sig + 0.25 * np.exp(-((x - 2350) / 15) ** 2) + 0.1 * np.exp(-((x - 1600) / 80) ** 2)
            notes.append("Without a background scan you see CO₂ (2350 cm⁻¹) and water vapour bands.")
        if not raman and v["prep"].startswith("Thick"):
            sig = sig * 0.4 + 0.3 * np.exp(-((x - 3400) / 150) ** 2)
            notes.append("Poor contact gives weak peaks; water gives a big broad band at 3400 cm⁻¹.")
        if raman and v["laser"] > 60:
            notes.append("High laser power may burn the sample (fluorescence background rises).")
            sig = sig + 0.2 * (x / 4000)
        sig = sig + rng.normal(0, noise, len(x))
        y = 100 * (1 - np.clip(sig, 0, 1)) if not raman else sig * 1000
        df = pd.DataFrame({"Transmittance (%)" if not raman else "Raman intensity": y}, index=pd.Index(x, name="Wavenumber (cm⁻¹)" if not raman else "Raman shift (cm⁻¹)"))
        table = [{"Peak (cm⁻¹)": c, "Assignment": a} for c, w, h, a in sorted(peaks, key=lambda p: -p[0])]
        return result(f"Identified: {s}", ("good" if not notes else "warn", "Spectrum matches the library." if not notes else "Spectrum has artefacts."),
                      [("Main peak", f"{max(peaks, key=lambda p: p[2])[0]} cm⁻¹"), ("Library match", f"{97 - 10 * len(notes) + rng.uniform(-1, 1):.0f}%")],
                      table=table, chart=line(df, "Spectrum"), notes=notes,
                      explain="Each bond vibrates at its own frequency. The region below 1500 cm⁻¹ is the 'fingerprint region' unique to each compound.")


FL = {"Quinine sulphate 1 µg/mL": (350, 450, 1.0, 1.0, "µg/mL"), "Fluorescein 10 nM": (490, 515, 0.9, 10, "nM"),
      "Tryptophan in a protein": (280, 340, 0.4, 1, "a.u."), "dsDNA with dye (Qubit assay)": (485, 530, 0.8, 25, "ng/µL"), "Water (blank)": (350, 450, 0.0, 0, "")}


@kind("fluor")
class Fluor(Kind):
    def samples(self):
        if self.m.get("mode") == "qubit":
            return ["dsDNA library (Qubit assay)", "Dilute DNA 0.5 ng/µL", "RNA sample with the DNA kit (wrong kit)"]
        return list(FL)

    def params(self):
        if self.m.get("mode") == "qubit":
            return [S("std", "Standards read first?", ["Yes, standard 1 and 2", "No"], 0, ["Yes, standard 1 and 2"]),
                    P("vol", "Sample volume added", 1, 20, 2, 1, "µL", (1, 20)), S("tube", "Tube type", ["Thin-wall clear Qubit tube", "Coloured tube"], 0, ["Thin-wall clear Qubit tube"])]
        return [P("ex", "Excitation wavelength", 250, 600, 350, 5, "nm"), P("gain", "Detector gain", 1, 100, 50, 1, "", (20, 80))]

    def run(self, s, v, rng):
        if self.m.get("mode") == "qubit":
            true = {"dsDNA library (Qubit assay)": 12.4, "Dilute DNA 0.5 ng/µL": 0.5, "RNA sample with the DNA kit (wrong kit)": 0.3}[s]
            notes = []
            reading = true + rng.normal(0, 0.05 * true + 0.01)
            if v["std"].startswith("No"):
                notes.append("The Qubit needs the two standards to make its calibration line.")
                reading *= rng.uniform(0.6, 1.5)
            if v["tube"].startswith("Coloured"):
                notes.append("Coloured tubes block light. Use the thin-wall clear tubes.")
                reading *= 0.5
            if "wrong" in s:
                notes.append("The dsDNA dye does not bind RNA well. Use the RNA kit.")
            return result(f"{reading:.2f} ng/µL", ("good" if not notes else "warn", "Specific, accurate quantity." if not notes else "Result may be wrong."),
                          [("Concentration in original sample", f"{reading:.2f} ng/µL"), ("Sample used", f"{v['vol']} µL in 200 µL")], notes=notes,
                          explain="The dye glows only when bound to its target, so free nucleotides and protein do not interfere.")
        ex, em, qy, conc, unit = FL[s]
        wl = np.arange(250, 701, 2)
        eff = math.exp(-((v["ex"] - ex) / 25) ** 2)
        I = 1000 * qy * eff * v["gain"] / 50 * np.exp(-((wl - em) / 25) ** 2)
        I = I + 900 * np.exp(-((wl - v["ex"]) / 4) ** 2) * 0.05 + 2 * np.exp(-((wl - (v["ex"] + 3400 / 100)) / 6) ** 2) + rng.normal(0, 3, len(wl))
        peak = float(I[(wl > v["ex"] + 15)].max()) if (wl > v["ex"] + 15).any() else 0
        notes = []
        if eff < 0.5 and qy > 0:
            notes.append(f"Excite near {ex} nm for this sample to get strong emission.")
        if peak > 1800:
            notes.append("Detector saturated: lower the gain or dilute.")
        return result(f"Emission peak at {em} nm, intensity {min(peak, 2000):.0f}", ("good" if not notes else "warn", "Good fluorescence signal." if not notes else "Signal not optimal."),
                      [("Emission maximum", f"{em} nm"), ("Stokes shift", f"{em - ex} nm"), ("Intensity", f"{min(peak, 2000):.0f} a.u.")],
                      chart=line(pd.DataFrame({"Fluorescence (a.u.)": np.clip(I, 0, 2000)}, index=pd.Index(wl, name="Wavelength (nm)")), "Emission spectrum"),
                      notes=notes, explain="Emission is always at a longer wavelength than excitation (Stokes shift). The sharp peak at the excitation wavelength is scattered light.")


COL = {"Protein by Biuret (unknown)": (540, 0.42, 4.0, "mg/mL", 0.105), "Glucose by GOD-POD (serum)": (505, 0.36, 110, "mg/dL", 0.00327),
       "Iron in water (thiocyanate)": (480, 0.21, 0.6, "mg/L", 0.35), "Total cholesterol (CHOD-PAP)": (505, 0.44, 180, "mg/dL", 0.00244)}
FOODLAB = {"Tomato ketchup": (38, 32, 22, (182, 46, 32)), "Turmeric powder": (62, 12, 70, (230, 160, 20)), "Roasted coffee": (22, 7, 14, (80, 52, 38)),
           "Fresh milk": (92, -1, 8, (248, 246, 236)), "Mango pulp": (66, 15, 60, (240, 165, 30))}
FILTERS = ["420 nm (violet)", "480 nm (blue)", "505 nm (blue-green)", "540 nm (green)", "580 nm (yellow)", "620 nm (red)", "660 nm (red)"]


@kind("color")
class Colorimeter(Kind):
    def samples(self):
        return list(FOODLAB) if self.m.get("mode") == "lab" else list(COL)

    def params(self):
        if self.m.get("mode") == "lab":
            return [S("cal", "Calibrated on white and black tiles?", ["Yes", "No"], 0, ["Yes"]), S("ill", "Light source", ["D65 daylight", "Room light"], 0, ["D65 daylight"])]
        return [S("filter", "Filter", FILTERS, 3), S("blank", "Reagent blank set to zero?", ["Yes", "No"], 0, ["Yes"]),
                S("std", "Standard tube run?", ["Yes", "No"], 0, ["Yes"])]

    def run(self, s, v, rng):
        if self.m.get("mode") == "lab":
            L, a, b, rgb = FOODLAB[s]
            notes = []
            if v["cal"] == "No":
                L += 6
                notes.append("Calibrate on the white and black tiles before measuring.")
            if v["ill"] != "D65 daylight":
                b += 5
                notes.append("Room light changes colour values; use the D65 source.")
            return result(f"L* {L:.1f}, a* {a:.1f}, b* {b:.1f}", ("good" if not notes else "warn", "Colour measured." if not notes else "Colour values are biased."),
                          [("L* (lightness)", f"{L:.1f}"), ("a* (+red / −green)", f"{a:.1f}"), ("b* (+yellow / −blue)", f"{b:.1f}")],
                          svg_=svg.swatch(rgb, s), notes=notes, explain="CIE L*a*b* describes colour with numbers so batches can be compared exactly.")
        wl, A_true, conc, unit, k = COL[s]
        fwl = int(v["filter"].split()[0])
        A = A_true * math.exp(-((fwl - wl) / 45) ** 2) + rng.normal(0, 0.004)
        notes = []
        if v["blank"] == "No":
            A += 0.12
            notes.append("Set zero with the reagent blank, or the reagent colour is counted as sample.")
        if abs(fwl - wl) > 25:
            notes.append(f"Use the {wl} nm filter, the colour of light this solution absorbs most.")
        est = A / A_true * conc if v["std"] == "Yes" else A / k
        if v["std"] == "No":
            notes.append("Without a standard, results depend on an old factor and can be off.")
        return result(f"{est:.3g} {unit}", ("good" if not notes else "warn", "Accurate result." if not notes else "Result may be inaccurate."),
                      [("Absorbance", f"{A:.3f}"), ("% Transmittance", f"{100 * 10 ** -A:.1f}%"), ("Result", f"{est:.3g} {unit}"), ("True value", f"{conc:g} {unit}")],
                      notes=notes, explain="Concentration = (A of test ÷ A of standard) × concentration of standard.")


ELEMENTS = {"Na": 589, "K": 766, "Li": 671, "Ca": 422, "Pb": 283, "Cd": 228, "As": 193, "Zn": 213, "Fe": 248, "Hg": 254}
AT_SAMPLES = {"Serum": {"Na": 140, "K": 4.2, "Li": 0.0, "Ca": 9.6, "Fe": 1.1, "Zn": 0.9, "Pb": 0.002, "Cd": 0.0005, "As": 0.001, "Hg": 0.0005},
              "Drinking water": {"Na": 20, "K": 3, "Li": 0.01, "Ca": 40, "Fe": 0.1, "Zn": 0.05, "Pb": 0.004, "Cd": 0.001, "As": 0.006, "Hg": 0.0003},
              "Contaminated well water": {"Na": 80, "K": 6, "Li": 0.05, "Ca": 90, "Fe": 1.8, "Zn": 0.5, "Pb": 0.05, "Cd": 0.008, "As": 0.07, "Hg": 0.004},
              "Rice (acid digest)": {"Na": 5, "K": 110, "Li": 0.0, "Ca": 10, "Fe": 0.8, "Zn": 2.0, "Pb": 0.02, "Cd": 0.03, "As": 0.15, "Hg": 0.002}}
LIMITS = {"Pb": 0.01, "Cd": 0.003, "As": 0.01, "Hg": 0.001, "Fe": 0.3}


@kind("atomic")
class Atomic(Kind):
    def elements(self):
        if self.m["id"] == "flame-photometer":
            return ["Na", "K", "Li", "Ca"]
        if self.m["id"] in ("icp-oes", "icp-ms"):  # plasma instruments measure many elements in one run
            return ["Pb", "Cd", "As", "Zn", "Fe", "Hg", "Ca", "Na", "K", "Li"]
        return ["Pb", "Cd", "As", "Zn", "Fe", "Hg", "Ca", "Na"]

    def samples(self):
        return list(AT_SAMPLES)

    def params(self):
        el = self.elements()
        dflt = el.index(self.m.get("element", el[0])) if self.m.get("element") in el else 0
        return [S("el", "Element", el, dflt), S("std", "Calibration standards", ["5 standards (blank + 4)", "1 standard only", "None"], 0, ["5 standards (blank + 4)"]),
                S("digest", "Sample digested / diluted correctly?", ["Yes", "No (particles in sample)"], 0, ["Yes"])]

    def steps(self):
        return [PPE, ST("Switch on, light the flame or plasma and let it stabilise 15 to 30 minutes.", "power"),
                ST("Choose the element (lamp / wavelength).", "set"), ST("Aspirate the blank and set zero.", "calibrate"),
                ST("Run the standards from lowest to highest to make the calibration line.", "calibrate"),
                ST("Aspirate the sample, then rinse with blank between samples.", "load"), ST("Read concentration from the calibration curve.", "read"), CLEAN]

    def run(self, s, v, rng):
        el = v["el"]
        true = AT_SAMPLES[s][el]
        unit = "mmol/L" if (self.m["id"] == "flame-photometer" and s == "Serum" and el in ("Na", "K")) else "mg/L"
        top = max(true * 2, 0.01) if true > 0 else 0.01
        stds = np.linspace(0, top, 5)
        sens = 0.8 / top
        A_std = stds * sens + rng.normal(0, 0.003, 5)
        notes = []
        A = true * sens + rng.normal(0, 0.003)
        if v["digest"].startswith("No"):
            A *= 0.7
            notes.append("Particles block the nebuliser and lower the signal. Digest and filter the sample.")
        if v["std"] == "None":
            est = A / (sens * rng.uniform(0.6, 1.4))
            notes.append("Without standards the machine cannot convert signal to concentration.")
        elif v["std"].startswith("1"):
            est = A / sens * rng.uniform(0.9, 1.1)
            notes.append("One standard cannot show if the response is linear. Use a blank and 4 standards.")
        else:
            slope = np.polyfit(stds, A_std, 1)
            est = (A - slope[1]) / slope[0]
        est = max(0.0, est)
        lim = LIMITS.get(el)
        flag = ""
        if lim and "water" in s:
            flag = f"Above the safe limit of {lim} mg/L ⚠️" if est > lim else f"Within the limit of {lim} mg/L ✅"
        mets = [("Element / line", f"{el} at {ELEMENTS[el]} nm"), ("Concentration", f"{est:.4g} {unit}"), ("True value", f"{true:.4g} {unit}")]
        if flag:
            mets.append(("Safety", flag))
        df = pd.DataFrame({"Signal": A_std}, index=pd.Index(np.round(stds, 5), name=f"Standard ({unit})"))
        lvl = "good" if not notes else "warn"
        if flag.endswith("⚠️"):
            lvl = "bad" if not notes else lvl
        return result(f"{el} = {est:.4g} {unit}", (lvl, "Reliable result." if lvl == "good" else (flag if lvl == "bad" else "Check the notes.")),
                      mets, chart=line(df, "Calibration line"), notes=notes, explain="The signal is proportional to the number of atoms. A calibration line turns signal into concentration.")


NMR_DATA = {"Ethanol (CH₃CH₂OH)": [(1.22, 3, 3, "CH₃, triplet"), (3.69, 4, 2, "CH₂, quartet"), (2.6, 1, 1, "OH, singlet")],
       "Ethyl acetate": [(1.26, 3, 3, "CH₃ of ethyl, triplet"), (2.05, 1, 3, "CH₃CO, singlet"), (4.12, 4, 2, "OCH₂, quartet")],
       "Toluene": [(2.35, 1, 3, "CH₃, singlet"), (7.2, 5, 5, "aromatic H, multiplet")],
       "Aspirin": [(2.3, 1, 3, "CH₃CO, singlet"), (7.1, 2, 1, "aromatic"), (7.3, 3, 1, "aromatic"), (7.6, 3, 1, "aromatic"), (8.1, 2, 1, "aromatic"), (11.0, 1, 1, "COOH")]}


@kind("nmr")
class NMR(Kind):
    def samples(self):
        return list(NMR_DATA)

    def params(self):
        return [S("field", "Spectrometer frequency", ["300 MHz", "400 MHz", "600 MHz"], 1), P("scans", "Number of scans", 1, 128, 16, 1, "", (8, 128)),
                S("solv", "Solvent", ["CDCl₃ (deuterated)", "Normal CHCl₃ (not deuterated)"], 0, ["CDCl₃ (deuterated)"]),
                S("shim", "Shimming done?", ["Yes", "No"], 0, ["Yes"])]

    def steps(self):
        return [PPE, ST("Dissolve 5 to 20 mg in 0.6 mL deuterated solvent in an NMR tube.", "load", "Deuterium gives no ¹H signal and is used to lock the field."),
                ST("Remove metal objects (keys, phone, cards) before going near the magnet.", "ppe", "The magnet is always on and pulls metal very strongly."),
                ST("Insert the tube in the spinner and lower it into the magnet.", "close"), ST("Lock on deuterium and shim the field.", "set"),
                ST("Set scans and acquire the spectrum.", "start"), ST("Process: Fourier transform, phase, reference TMS at 0 ppm, integrate.", "read"), CLEAN]

    def run(self, s, v, rng):
        x = np.linspace(0, 12, 1200)
        mhz = int(v["field"].split()[0])
        J = 7 / mhz
        width = 0.006 if v["shim"] == "Yes" else 0.05
        y = np.zeros_like(x)
        from math import comb
        for shift, mult, n, _ in NMR_DATA[s]:
            for k in range(mult):
                pos = shift + (k - (mult - 1) / 2) * J
                y += n * comb(mult - 1, k) / 2 ** (mult - 1) * width / ((x - pos) ** 2 + width ** 2) * width * 10
        notes = []
        if v["solv"].startswith("Normal"):
            y += 30 * 0.006 / ((x - 7.26) ** 2 + 0.006 ** 2) * 0.006 * 10
            notes.append("Non-deuterated solvent gives a huge solvent peak and the lock fails.")
        if v["shim"] == "No":
            notes.append("Without shimming, peaks are broad and splitting is lost.")
        y += rng.normal(0, 0.15 / math.sqrt(v["scans"]), len(x))
        df = pd.DataFrame({"Intensity": y}, index=pd.Index(np.round(x, 3), name="Chemical shift (ppm)"))
        table = [{"δ (ppm)": sh, "Protons": n, "Pattern": a} for sh, _, n, a in NMR_DATA[s]]
        return result(f"¹H NMR of {s}", ("good" if not notes else "warn", "Clean spectrum; structure confirmed." if not notes else "Spectrum quality is poor."),
                      [("Signals", str(len(NMR_DATA[s]))), ("Total H", str(sum(n for _, _, n, _ in NMR_DATA[s])))], table=table, chart=line(df, "¹H NMR spectrum"), notes=notes,
                      explain="Chemical shift tells the chemical environment; the n+1 rule gives splitting; the area (integration) gives how many H.")


MS = {"Caffeine": [(195.09, 100, "[M+H]⁺"), (138.07, 35, "fragment"), (217.07, 12, "[M+Na]⁺")],
      "Glucose": [(203.05, 100, "[M+Na]⁺"), (163.06, 20, "fragment"), (185.04, 15, "[M+Na−H₂O]⁺")],
      "Aspirin": [(181.05, 60, "[M+H]⁺"), (163.04, 100, "[M+H−H₂O]⁺"), (121.03, 45, "fragment")],
      "Insulin peptide (charge states)": [(1162.5, 60, "[M+5H]⁵⁺"), (968.9, 100, "[M+6H]⁶⁺"), (830.6, 55, "[M+7H]⁷⁺")]}


@kind("mass")
class Mass(Kind):
    def samples(self):
        return list(MS)

    def params(self):
        return [S("ion", "Ionisation", ["ESI (soft, liquids)", "EI (hard, gases)"], 0), S("cal", "Mass calibration done today?", ["Yes", "No"], 0, ["Yes"]),
                P("res", "Resolution", 1000, 60000, 20000, 1000, "")]

    def run(self, s, v, rng):
        peaks = MS[s]
        shift = 0 if v["cal"] == "Yes" else rng.uniform(0.2, 0.5)
        notes = [] if v["cal"] == "Yes" else ["Without calibration the mass is off by several hundred ppm."]
        if v["ion"].startswith("EI") and "Insulin" in s:
            notes.append("EI breaks big molecules; peptides need soft ESI or MALDI.")
            peaks = [(p[0] / 7, p[1] * 0.3, "fragments") for p in peaks]
        x = np.arange(50, 1300, 0.5)
        w = max(0.05, 600 / v["res"])
        y = sum(h * np.exp(-((x - (mz + shift)) / w) ** 2) for mz, h, _ in peaks)
        df = pd.DataFrame({"Relative abundance": y}, index=pd.Index(x, name="m/z"))
        table = [{"m/z": round(mz + shift, 3), "Abundance (%)": h, "Ion": a} for mz, h, a in peaks]
        return result(f"Base peak m/z {max(peaks, key=lambda p: p[1])[0] + shift:.2f}", ("good" if not notes else "warn", "Mass confirmed." if not notes else "Check the notes."),
                      [("Mass accuracy", f"{shift / 200 * 1e6:.0f} ppm" if shift else "< 5 ppm")], table=table, chart=line(df, "Mass spectrum"), notes=notes,
                      explain="The molecule picks up H⁺ or Na⁺ in ESI. Big molecules carry several charges, so they appear at m/z = (M + nH)/n.")


CD = {"Myoglobin (mostly α-helix)": (0.75, 0.05), "Concanavalin A (mostly β-sheet)": (0.05, 0.6), "Lysozyme (mixed)": (0.4, 0.15), "Unfolded protein": (0.02, 0.03)}


@kind("cd")
class CDSpec(Kind):
    def samples(self):
        return list(CD)

    def params(self):
        return [P("temp", "Temperature", 5, 95, 20, 1, "°C", (5, 40)), S("buf", "Buffer", ["Phosphate (transparent in far-UV)", "Tris with high chloride"], 0, ["Phosphate (transparent in far-UV)"])]

    def run(self, s, v, rng):
        h, b = CD[s]
        melt = 1 / (1 + math.exp((v["temp"] - 65) / 3))
        h, b = h * melt, b * melt
        x = np.arange(190, 261)
        helix = 35 * np.exp(-((x - 192) / 5) ** 2) - 18 * np.exp(-((x - 208) / 5) ** 2) - 18 * np.exp(-((x - 222) / 7) ** 2)
        sheet = 18 * np.exp(-((x - 196) / 5) ** 2) - 10 * np.exp(-((x - 216) / 7) ** 2)
        coil = -20 * np.exp(-((x - 198) / 5) ** 2)
        y = h * helix + b * sheet + (1 - h - b) * coil + rng.normal(0, 0.4, len(x))
        notes = []
        if v["buf"].startswith("Tris"):
            y[x < 205] = np.nan
            notes.append("Chloride and Tris absorb below about 205 nm; use phosphate or fluoride buffer.")
        df = pd.DataFrame({"Ellipticity (mdeg)": y}, index=pd.Index(x, name="Wavelength (nm)"))
        return result(f"α-helix {h * 100:.0f}%, β-sheet {b * 100:.0f}%", ("good" if not notes else "warn", "Secondary structure estimated."),
                      [("α-helix", f"{h * 100:.0f}%"), ("β-sheet", f"{b * 100:.0f}%"), ("Random coil", f"{(1 - h - b) * 100:.0f}%"), ("Folded", "Yes" if melt > 0.5 else "No (melted)")],
                      chart=line(df, "Far-UV CD spectrum"), notes=notes, explain="α-helix gives two minima at 208 and 222 nm; β-sheet one minimum near 216 nm.")


# ---------------- chromatography ----------------
CHROM = {
    "hplc": {"Paracetamol + caffeine + aspirin tablet": [("Paracetamol", 1.2, 2.5, 100), ("Caffeine", 2.4, 3.0, 60), ("Aspirin", 5.0, 4.0, 80)],
             "Vitamin mix (B1, B2, B6)": [("Vitamin B1", 0.8, 2.0, 50), ("Vitamin B6", 1.6, 2.5, 60), ("Vitamin B2", 4.2, 3.5, 70)],
             "Preservatives in juice (benzoate, sorbate)": [("Sorbate", 2.0, 3.0, 70), ("Benzoate", 2.6, 3.2, 90)]},
    "gc": {"Ethanol in blood (with internal standard)": [("Methanol", 0.6, 1.0, 10), ("Ethanol", 1.0, 1.0, 100), ("n-Propanol (IS)", 1.8, 1.2, 80)],
           "Lemongrass essential oil": [("Limonene", 2.0, 1.0, 30), ("Neral", 4.2, 1.0, 70), ("Geranial", 4.8, 1.0, 100), ("Geraniol", 5.6, 1.0, 25)],
           "Residual solvents in a drug": [("Methanol", 0.6, 1.0, 20), ("Acetone", 1.2, 1.0, 45), ("Toluene", 3.5, 1.0, 15)]},
    "ic": {"Anions in drinking water": [("Fluoride", 0.6, 1, 15), ("Chloride", 1.6, 1.2, 100), ("Nitrate", 3.2, 1.4, 40), ("Sulphate", 5.0, 1.6, 60)]},
    "fplc": {"His-tagged protein lysate (Ni-NTA)": [("Unbound proteins", 0.3, 1.0, 100), ("Weakly bound", 2.0, 1.0, 20), ("His-tag protein", 4.0, 1.0, 80)],
             "Antibody (Protein A)": [("Flow-through", 0.3, 1.0, 100), ("IgG antibody", 3.5, 1.0, 90)]},
}
MODE_GROUP = {"hplc": "hplc", "uhplc": "hplc", "lcms": "hplc", "prep": "hplc", "flash": "hplc", "gc": "gc", "gcms": "gc", "ic": "ic", "fplc": "fplc"}


@kind("chrom")
class Chrom(Kind):
    def group(self):
        return MODE_GROUP.get(self.m.get("mode", "hplc"), "hplc")

    def samples(self):
        return list(CHROM[self.group()])

    def params(self):
        g = self.group()
        if g == "gc":
            return [P("oven", "Oven start temperature", 30, 200, 60, 5, "°C", (40, 90)), P("ramp", "Temperature ramp", 1, 30, 10, 1, "°C/min", (5, 20)),
                    P("flow", "Carrier gas flow", 0.5, 5, 1.2, 0.1, "mL/min", (0.8, 2.0))]
        if g == "fplc":
            return [P("imid", "Elution strength (imidazole / low pH)", 0, 100, 60, 5, "%", (40, 100)), P("flow", "Flow rate", 0.2, 5, 1, 0.1, "mL/min", (0.5, 2)),
                    S("eq", "Column equilibrated with binding buffer?", ["Yes", "No"], 0, ["Yes"])]
        if g == "ic":
            return [P("eluent", "Eluent strength", 5, 50, 20, 1, "mM", (12, 30)), P("flow", "Flow rate", 0.2, 2, 1, 0.1, "mL/min", (0.8, 1.5))]
        hi = 1.0 if self.m.get("mode") != "uhplc" else 0.6
        return [P("org", "Organic solvent (methanol/acetonitrile)", 5, 95, 30, 5, "%", (20, 50)), P("flow", "Flow rate", 0.1, 3, hi, 0.1, "mL/min", (0.3, 1.5)),
                S("filter", "Sample and mobile phase filtered and degassed?", ["Yes", "No"], 0, ["Yes"])]

    def steps(self):
        g = self.group()
        if g == "gc":
            return [PPE, ST("Open the carrier gas cylinder and check for leaks.", "power"), ST("Set inlet, oven program and detector temperatures.", "set"),
                    ST("Let the baseline become stable.", "wait"), ST("Draw 1 µL in the syringe without air bubbles.", "load"),
                    ST("Inject quickly and press start.", "start"), ST("Identify peaks by retention time and measure areas.", "read"), CLEAN]
        return [PPE, ST("Filter (0.45 µm) and degas the mobile phase.", "load", "Particles block the column and bubbles disturb the detector."),
                ST("Purge the pump and equilibrate the column until the pressure and baseline are stable.", "power"),
                ST("Set flow rate, solvent ratio and detector wavelength.", "set"), ST("Filter your sample and load it in a vial.", "load"),
                ST("Inject and start the run.", "start"), ST("Identify peaks by retention time and calculate amount from peak area.", "read"),
                ST("Flush the column with storage solvent and switch off.", "clean")]

    def run(self, s, v, rng):
        g = self.group()
        comps = CHROM[g][s]
        flow = v["flow"]
        notes = []
        if g == "hplc":
            phi = v["org"] / 100
            t0 = 1.5 / flow * (0.6 if self.m.get("mode") == "uhplc" else 1)
            rts = [t0 * (1 + k0 * math.exp(-6 * (phi - 0.3)) * (1 if i else 1)) for i, (_, k0, _, _) in enumerate(comps)]
            N = (20000 if self.m.get("mode") == "uhplc" else 10000) / (1 + abs(flow - 1) * 0.8)
            press = 120 * flow / (0.6 if self.m.get("mode") == "uhplc" else 1) * (1 + 0.5 * (1 - abs(phi - 0.5)))
            if v.get("filter") == "No":
                press *= 1.6
                notes.append("Unfiltered samples raise the pressure and block the column; air bubbles cause noise.")
        elif g == "gc":
            t0 = 1.0 / v["flow"]
            rts = [t0 + k0 * 3.0 * (60 / max(v["oven"], 30)) ** 0.7 * (10 / v["ramp"]) ** 0.4 for _, k0, _, _ in comps]
            N = 50000
            press = 10 * v["flow"]
        elif g == "ic":
            t0 = 1.2 / flow
            rts = [t0 * (1 + k0 * 20 / v["eluent"]) for _, k0, _, _ in comps]
            N = 6000
            press = 100 * flow
        else:
            t0 = 1.0 / flow
            if v.get("eq") == "No":
                notes.append("Without equilibration the protein does not bind and comes out in the flow-through.")
            rts = []
            for name, k0, _, _ in comps:
                if "Unbound" in name or "Flow" in name:
                    rts.append(t0 * 2)
                else:
                    rts.append(t0 * (2 + k0 * 4 * (60 / max(v["imid"], 5)) ** 0.5) if v["imid"] >= 20 else 999)
            if v["imid"] < 20:
                notes.append("Elution strength too low: the target protein stays on the column.")
            N = 1500
            press = 3 * flow
        end = max(min(r, 60) for r in rts) * 1.3 + 1
        x = np.linspace(0, end, 900)
        y = np.zeros_like(x)
        table = []
        for (name, k0, wf, h), rt in zip(comps, rts):
            if rt > end:
                table.append({"Peak": name, "Retention time (min)": "not eluted", "Area": 0})
                continue
            sd = rt / math.sqrt(N) * wf
            amp = h * (0.15 if (v.get("eq") == "No" and "Unbound" not in name and "Flow" not in name) else 1)
            y += amp * np.exp(-0.5 * ((x - rt) / sd) ** 2)
            table.append({"Peak": name, "Retention time (min)": round(rt, 2), "Area": round(amp * sd * 2.5 * 100, 1), "Width (min)": round(4 * sd, 3)})
        y += rng.normal(0, 0.4 if v.get("filter") != "No" else 2.0, len(x))
        res_min = 99.0
        timed = [r for r in table if isinstance(r["Retention time (min)"], float)]
        for a, b in zip(timed, timed[1:]):
            rs = 2 * (b["Retention time (min)"] - a["Retention time (min)"]) / (a["Width (min)"] + b["Width (min)"])
            b["Resolution"] = round(rs, 2)
            res_min = min(res_min, rs)
        if res_min < 1.5 and g != "fplc":
            notes.append(f"Peaks overlap (resolution {res_min:.2f} < 1.5). Change solvent strength or temperature program.")
        if timed and timed[-1]["Retention time (min)"] > 30:
            notes.append("Run is very long. Use a stronger solvent or a faster ramp.")
        if timed and timed[0]["Retention time (min)"] < t0 * 1.2 and g in ("hplc", "ic"):
            notes.append("First peak comes out too close to the dead time. Use a weaker solvent.")
        if g == "hplc" and press > 400 and self.m.get("mode") != "uhplc":
            notes.append(f"Pressure {press:.0f} bar is above the 400 bar HPLC limit.")
        det = {"gc": "FID signal (pA)", "fplc": "UV 280 nm (mAU)", "ic": "Conductivity (µS)"}.get(g, "UV 254 nm (mAU)")
        df = pd.DataFrame({det: y}, index=pd.Index(np.round(x, 3), name="Time (min)"))
        lvl = "good" if not notes else ("bad" if any("not eluted" in str(r["Retention time (min)"]) for r in table) else "warn")
        return result(f"{len(timed)} peaks separated" + (f", min resolution {res_min:.2f}" if len(timed) > 1 else ""),
                      (lvl, {"good": "Good separation. All peaks are baseline resolved.", "warn": "Separation can be improved.", "bad": "Some compounds were not eluted."}[lvl]),
                      [("Run time", f"{end:.1f} min"), ("System pressure", f"{press:.0f} bar"), ("Theoretical plates (N)", f"{N:,.0f}")],
                      table=table, chart=line(df, "Chromatogram"), notes=notes,
                      explain="Each compound comes out at its own retention time. Resolution ≥ 1.5 means two peaks are fully separated. Peak area gives the amount.")


TLC = {"Plant leaf pigments": [("Carotene", "#f59e0b", 0.95), ("Chlorophyll a", "#15803d", 0.6), ("Chlorophyll b", "#65a30d", 0.45), ("Xanthophyll", "#eab308", 0.3)],
       "Amino acids (Leu, Ala, Gly)": [("Leucine", "#7c3aed", 0.7), ("Alanine", "#7c3aed", 0.45), ("Glycine", "#7c3aed", 0.3)],
       "Painkiller tablet vs standards": [("Aspirin", "#475569", 0.55), ("Caffeine", "#475569", 0.25), ("Paracetamol", "#475569", 0.38)],
       "Ink dyes": [("Blue dye", "#2563eb", 0.8), ("Red dye", "#dc2626", 0.55), ("Yellow dye", "#ca8a04", 0.2)]}
SOLVENTS = {"Hexane (non-polar)": 0.15, "Hexane : ethyl acetate 7:3": 0.6, "Ethyl acetate": 1.0, "n-Butanol : acetic acid : water 4:1:1": 0.85, "Methanol (very polar)": 1.8}


@kind("tlc")
class TLCKind(Kind):
    def samples(self):
        return list(TLC)

    def params(self):
        return [S("solv", "Mobile phase (solvent)", list(SOLVENTS), 1), P("run", "Let solvent run up to", 30, 100, 85, 5, "% of plate", (70, 95)),
                S("spot", "Spot size", ["Small (2 mm)", "Large (8 mm)"], 0, ["Small (2 mm)"]),
                S("level", "Solvent level in the chamber", ["Below the spots", "Above the spots"], 0, ["Below the spots"])]

    def steps(self):
        return [PPE, ST("Pour solvent 0.5 cm deep into the chamber, cover and let it saturate 10 minutes.", "load"),
                ST("Draw a pencil line 1 cm from the bottom of the plate.", "set", "Ink would run with the solvent; pencil does not."),
                ST("Spot small amounts of samples and standards on the line and let them dry.", "load"),
                ST("Place the plate in the chamber with spots above the solvent and close the lid.", "close"),
                ST("Let the solvent rise until about 1 cm from the top.", "start"), ST("Remove, mark the solvent front and dry.", "open"),
                ST("See spots (UV lamp, iodine or ninhydrin) and calculate Rf = spot distance ÷ solvent distance.", "read"), CLEAN]

    def run(self, s, v, rng):
        k = SOLVENTS[v["solv"]]
        comps = TLC[s]
        notes = []
        if v["level"].startswith("Above"):
            return result("Spots dissolved into the solvent", ("bad", "The solvent was above the spots, so the samples washed into the chamber."),
                          svg_=svg.tlc([[] for _ in comps], [c[0][:8] for c in comps], v["run"] / 100, "No spots left"),
                          notes=["Keep the solvent level below the starting line."])
        lanes, table = [], []
        for name, col, rf0 in comps:
            rf = float(np.clip(rf0 ** (1 / max(k, 0.05)) if k < 1 else 1 - (1 - rf0) / k, 0.02, 0.98))
            rf += rng.normal(0, 0.01)
            lanes.append([(rf, col)])
            table.append({"Compound": name, "Rf": round(rf, 2)})
        rfs = sorted(r["Rf"] for r in table)
        gaps = min(b - a for a, b in zip(rfs, rfs[1:])) if len(rfs) > 1 else 1
        if gaps < 0.08:
            notes.append("Spots are too close together. Try a solvent of different polarity.")
        if max(rfs) > 0.95:
            notes.append("Spots ran near the solvent front: solvent is too polar.")
        if min(rfs) < 0.1:
            notes.append("Spots hardly moved: solvent is not polar enough.")
        if v["spot"].startswith("Large"):
            notes.append("Large spots make broad, overlapping bands. Keep spots small.")
        pic = svg.tlc(lanes, [c[0][:9] for c in comps], v["run"] / 100, f"TLC in {v['solv']}", paper=self.m.get("mode") == "paper")
        return result(f"{len(comps)} spots, Rf {', '.join(str(r['Rf']) for r in table)}", ("good" if not notes else "warn", "Good separation." if not notes else "Separation needs improvement."),
                      table=table, svg_=pic, notes=notes, explain="Rf = distance moved by spot ÷ distance moved by solvent. Same Rf as a standard (in the same solvent) suggests the same compound.")
