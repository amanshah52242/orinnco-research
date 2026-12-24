"""Molecular biology, microbiology, clinical, food, bioprocess, glassware and medical tests."""
import math

import numpy as np
import pandas as pd

from core import labtools_svg as svg
from core.labtools_sim import CLEAN, PPE, Kind, P, S, ST, kind, line, power, result

LADDER = [10000, 5000, 3000, 2000, 1500, 1000, 750, 500, 250]
PROT_LADDER = [250, 150, 100, 75, 50, 37, 25, 20, 15, 10]


def dna_pos(bp, pct, volts, minutes):
    """Distance moved (0 = well, 1 = bottom) for DNA of bp in pct agarose."""
    mob = max(0.02, 1.25 - 0.32 * math.log10(bp) * (pct / 1.0) ** 0.55)
    return mob * volts * minutes / (100 * 40) * 0.9


def prot_pos(kda, pct, volts, minutes):
    mob = max(0.02, 1.35 - 0.55 * math.log10(kda) * (pct / 12) ** 0.6)
    return mob * volts * minutes / (150 * 60) * 1.05


PCR_TARGETS = {"Human GAPDH gene (500 bp)": (500, 60), "Bacterial 16S rRNA gene (1500 bp)": (1500, 55), "Plant rbcL gene (650 bp)": (650, 58),
               "Mosquito COI barcode (700 bp)": (700, 52)}


@kind("pcr")
class PCR(Kind):
    def samples(self):
        return list(PCR_TARGETS)

    def params(self):
        return [P("anneal", "Annealing temperature", 40, 75, 58, 1, "°C", None, "Usually 3 to 5 °C below the primer Tm."),
                P("cycles", "Number of cycles", 5, 45, 30, 1, "", (25, 35)), P("ext", "Extension time", 5, 180, 60, 5, "s", None, "About 1 minute per 1000 bp for Taq."),
                S("mix", "Master mix", ["Complete (buffer, MgCl₂, dNTPs, primers, Taq, template)", "Taq polymerase missing", "Primers missing", "Template missing (negative control)"], 0,
                  ["Complete (buffer, MgCl₂, dNTPs, primers, Taq, template)"])]

    def steps(self):
        return [PPE, ST("Thaw reagents on ice and make the master mix (buffer, MgCl₂, dNTPs, primers, water, Taq last).", "load", "Taq is an enzyme; keep it cold."),
                ST("Add template DNA and mix gently; spin down.", "load"), ST("Place tubes in the block and close the heated lid.", "close", "The heated lid stops evaporation."),
                ST("Program: 95 °C 3 min, then cycles of 95 °C 30 s, annealing 30 s, 72 °C extension, final 72 °C 5 min, hold 4 °C.", "set"),
                ST("Start the run (about 1.5 to 2 hours).", "start"), ST("Run 5 µL of product on an agarose gel to check the band.", "read"), CLEAN]

    def run(self, s, v, rng):
        bp, tm = PCR_TARGETS[s]
        a, n, ext = v["anneal"], int(v["cycles"]), v["ext"]
        notes = []
        mix = v["mix"]
        eff = 0.95 * (1 if tm - 8 <= a <= tm + 3 else max(0.0, 1 - abs(a - (tm - 2)) / 8))
        if a > tm + 3:
            notes.append(f"Annealing too hot: primers cannot bind. Use about {tm - 3} to {tm + 1} °C.")
            eff *= 0.2
        need_ext = bp / 1000 * 60
        if ext < need_ext * 0.7:
            eff *= ext / need_ext
            notes.append(f"Extension too short for {bp} bp; use about {need_ext:.0f} s.")
        if not mix.startswith("Complete"):
            eff = 0.0
            notes.append(f"{mix}: no product can form.")
        copies = [1e4]
        for _ in range(n):
            c = copies[-1]
            copies.append(c * (1 + eff * (1 - c / 1e12)))
        yield_ng = copies[-1] * bp * 650 / 6.022e23 * 1e9 / 20
        extra = a < tm - 8 and eff > 0
        if extra:
            notes.append("Annealing too cold: primers stick to wrong places, giving extra bands.")
        if n > 38:
            notes.append("Too many cycles adds errors and smears.")
        lad = [(dna_pos(b, 1.5, 100, 40), 0.6, f"{b}") for b in LADDER]
        p = dna_pos(bp, 1.5, 100, 40)
        lane = [(p, min(1.2, yield_ng / 40))] if yield_ng > 2 else []
        if extra:
            lane += [(dna_pos(bp * 0.45, 1.5, 100, 40), 0.4), (dna_pos(bp * 1.8, 1.5, 100, 40), 0.3)]
        if n > 38 and lane:
            lane += [(p + d, 0.12) for d in np.linspace(-0.08, 0.12, 6)]
        pic = svg.gel([lad, lane, []], ["Ladder", "PCR", "Neg. ctrl"], title=f"1.5% agarose gel of the PCR product ({bp} bp)")
        df = pd.DataFrame({"DNA copies (log10)": np.log10(copies)}, index=pd.Index(range(len(copies)), name="Cycle"))
        lvl = "good" if yield_ng > 20 and not notes else "bad" if yield_ng < 2 else "warn"
        return result(f"Product: {bp} bp, about {yield_ng:.0f} ng/µL" if yield_ng > 2 else "No product", (lvl, {"good": "Single clean band of the right size.",
                      "warn": "Product formed, but not clean or weak.", "bad": "PCR failed."}[lvl]),
                      [("Efficiency per cycle", f"{eff * 100:.0f}%"), ("Fold amplification", f"{copies[-1] / 1e4:.1e}"), ("Primer Tm", f"{tm} °C")],
                      chart=line(df, "Amplification"), svg_=pic, notes=notes, explain="Each cycle doubles the target until reagents run out (plateau). The band size must match the expected size.")


@kind("qpcr")
class QPCR(Kind):
    def samples(self):
        return ["Patient A (high viral load)", "Patient B (low viral load)", "Patient C (negative)", "Standard curve (10² to 10⁶ copies)"]

    def params(self):
        return [P("cycles", "Cycles", 30, 45, 40, 1, "", (38, 45)), P("thr", "Threshold", 0.05, 1.0, 0.2, 0.05, "ΔRn", (0.1, 0.4)),
                S("ctrl", "No-template control included?", ["Yes", "No"], 0, ["Yes"]), S("ref", "Reference dye (ROX) normalisation", ["On", "Off"], 0, ["On"])]

    def run(self, s, v, rng):
        n = int(v["cycles"])
        x = np.arange(1, n + 1)
        sets = {"Patient A (high viral load)": [2e6], "Patient B (low viral load)": [3e2], "Patient C (negative)": [0], "Standard curve (10² to 10⁶ copies)": [1e2, 1e3, 1e4, 1e5, 1e6]}[s]
        data, table = {}, []
        for c in sets:
            if c <= 0:
                y = rng.normal(0.01, 0.01, n)
                ct = None
            else:
                ct0 = 38.5 - 3.32 * math.log10(c)
                y = 1.6 / (1 + np.exp(-(x - ct0 - 2.5) / 1.3)) + rng.normal(0, 0.01 if v["ref"] == "On" else 0.04, n)
                idx = np.argmax(y > v["thr"])
                ct = float(x[idx - 1] + (v["thr"] - y[idx - 1]) / max(1e-6, (y[idx] - y[idx - 1]))) if y.max() > v["thr"] and idx > 0 else None
            data[f"{c:.0e} copies" if c else "Negative"] = y
            table.append({"Sample": f"{c:.0e} copies" if c else "No target", "Ct": round(ct, 2) if ct else "Undetermined",
                          "Result": "Positive" if ct and ct < 37 else "Negative"})
        notes = []
        if v["ctrl"] == "No":
            notes.append("Always run a no-template control to prove there is no contamination.")
        if v["thr"] > 0.6:
            notes.append("Threshold should be in the straight (exponential) part of the curves.")
        mets = []
        if len(sets) > 1:
            cts = [t["Ct"] for t in table if isinstance(t["Ct"], float)]
            if len(cts) >= 2:
                slope = np.polyfit(np.log10(sets[:len(cts)]), cts, 1)[0]
                eff = (10 ** (-1 / slope) - 1) * 100
                mets = [("Slope", f"{slope:.2f}"), ("Efficiency", f"{eff:.0f}%"), ("Good range", "90 to 110%")]
        else:
            ct = table[0]["Ct"]
            mets = [("Ct", str(ct)), ("Interpretation", "Positive (target detected)" if isinstance(ct, float) and ct < 37 else "Not detected")]
        df = pd.DataFrame(data, index=pd.Index(x, name="Cycle"))
        df["Threshold"] = v["thr"]
        return result("Amplification curves ready", ("good" if not notes else "warn", "Valid run." if not notes else "Run has quality issues."), mets,
                      table=table, chart=line(df, "Real-time amplification (ΔRn)"), notes=notes,
                      explain="Ct is the cycle where fluorescence crosses the threshold. Lower Ct = more target. 10-fold more target gives about 3.3 cycles lower Ct.")


@kind("dpcr")
class DPCR(Kind):
    def samples(self):
        return ["Tumour DNA (rare mutation 0.1%)", "Viral load sample", "Wild-type control"]

    def params(self):
        return [P("parts", "Partitions (droplets)", 1000, 26000, 20000, 1000, "", (15000, 26000)), P("input", "DNA added", 1, 100, 20, 1, "ng", (5, 60))]

    def run(self, s, v, rng):
        parts = int(v["parts"])
        cpn = v["input"] * 300 / parts  # copies per partition of the gene
        mut = {"Tumour DNA (rare mutation 0.1%)": 0.001, "Viral load sample": 1.0, "Wild-type control": 0.0}[s]
        lam = cpn * mut if "Viral" not in s else 0.4
        pos = rng.binomial(parts, 1 - math.exp(-lam))
        lam_est = -math.log(1 - pos / parts) if pos < parts else float("inf")
        conc = lam_est / 0.00085  # copies/µL (0.85 nL droplets)
        notes = []
        if pos / parts > 0.8:
            notes.append("Over 80% positive droplets: too much DNA, dilute the sample.")
        return result(f"{pos} of {parts} partitions positive", ("good" if not notes else "warn", f"Concentration = {conc:,.1f} copies/µL"),
                      [("Positive partitions", f"{pos:,}"), ("λ (copies per partition)", f"{lam_est:.4f}"), ("Concentration", f"{conc:,.1f} copies/µL")],
                      chart=line(pd.DataFrame({"Partitions": [parts - pos, pos]}, index=pd.Index(["Negative", "Positive"], name="Droplets")), "Droplet counts", "bar"),
                      notes=notes, explain="Poisson: copies per partition λ = −ln(1 − fraction positive). No standard curve is needed.")


GEL_SAMPLES = {"PCR product (500 bp)": [500], "Plasmid DNA uncut (3 forms)": [2000, 3000, 5000], "Plasmid cut with EcoRI (3000 + 1000 bp)": [3000, 1000],
               "Genomic DNA (high molecular weight)": [20000], "Degraded RNA/DNA (smear)": ["smear"]}
PROT_SAMPLES = {"Purified protein (50 kDa)": [50], "Cell lysate (many proteins)": "lysate", "Antibody, reduced (50 + 25 kDa)": [50, 25]}


@kind("gel")
class Gel(Kind):
    def protein(self):
        return self.m.get("mode") == "protein"

    def samples(self):
        return list(PROT_SAMPLES if self.protein() else GEL_SAMPLES)

    def params(self):
        if self.protein():
            return [P("pct", "Acrylamide", 6, 18, 12, 1, "%", (10, 15)), P("volts", "Voltage", 50, 250, 150, 10, "V", (100, 200)),
                    P("time", "Run time", 10, 120, 60, 5, "min", (40, 90)), S("boil", "Sample boiled with SDS + reducing agent?", ["Yes, 95 °C 5 min", "No"], 0, ["Yes, 95 °C 5 min"])]
        return [P("pct", "Agarose", 0.5, 3.0, 1.0, 0.1, "%", (0.8, 2.0)), P("volts", "Voltage", 20, 200, 100, 5, "V", (70, 130)),
                P("time", "Run time", 5, 120, 40, 5, "min", (25, 60)),
                S("dir", "Wells placed at", ["Negative (black) end", "Positive (red) end"], 0, ["Negative (black) end"], "DNA is negative and runs to red."),
                S("stain", "Stain", ["Safe DNA stain in gel", "No stain"], 0, ["Safe DNA stain in gel"])]

    def steps(self):
        if self.protein():
            return [PPE, ST("Cast or fit the gel and fill the tank with SDS running buffer.", "open"),
                    ST("Boil samples in SDS loading buffer at 95 °C for 5 min.", "load", "SDS unfolds proteins and gives equal charge per length."),
                    ST("Load the marker and samples into the wells.", "load"), ST("Close the lid and connect red to red, black to black.", "close"),
                    ST("Run at 120 to 200 V until the dye front reaches the bottom.", "start"), ST("Stain with Coomassie, destain and image.", "read"), CLEAN]
        return [PPE, ST("Melt agarose in TAE, cool to 55 °C, add stain and pour into the tray with the comb.", "load"),
                ST("When set, remove the comb and place the gel with wells at the black (negative) end.", "set", "DNA moves toward the red (positive) end."),
                ST("Cover the gel with buffer by 3 to 5 mm.", "open"), ST("Mix samples with loading dye and load slowly into the wells with the ladder.", "load"),
                ST("Close the lid and run at 5 to 8 V per cm.", "start"), ST("Stop when the dye has moved 2/3 of the gel and view on a transilluminator.", "read"), CLEAN]

    def run(self, s, v, rng):
        pct, V, t = v["pct"], v["volts"], v["time"]
        notes = []
        if self.protein():
            lad = [(prot_pos(k, pct, V, t), 0.5, f"{k}") for k in PROT_LADDER]
            smp = PROT_SAMPLES[s]
            if smp == "lysate":
                lane = [(prot_pos(k, pct, V, t), rng.uniform(0.1, 0.5)) for k in rng.uniform(12, 200, 25)]
            else:
                lane = [(prot_pos(k, pct, V, t), 0.9) for k in smp]
            if v["boil"] == "No":
                notes.append("Without boiling in SDS, proteins keep their shape and run as smeared or wrong-size bands.")
                lane = [(p * 0.6 + d, 0.2) for p, _ in lane for d in (0, 0.03, 0.06)]
            off = any(p > 1 for p, *_ in lad)
            if off:
                notes.append("Small proteins ran off the gel: run shorter.")
            pic = svg.gel([lad, lane], ["Marker (kDa)", "Sample"], band="#60a5fa", dark="#e0f2fe", title=f"{pct}% SDS-PAGE, Coomassie stain", ran_off=off)
            return result("Protein bands visible", ("good" if not notes else "warn", "Bands resolved by size."), [("Gel", f"{pct}%"), ("Run", f"{V} V, {t} min")],
                          svg_=pic, notes=notes, explain="Proteins coated with SDS move by size only. Compare bands with the marker to estimate molecular weight (kDa).")
        if v["dir"].startswith("Positive"):
            return result("No bands: DNA ran out of the gel into the buffer", ("bad", "Wells were at the positive end, so negative DNA ran backward out of the wells."),
                          svg_=svg.gel([[], []], ["Ladder", "Sample"], title="Empty gel"), notes=["Always place wells at the black (negative) electrode: 'run to red'."])
        smp = GEL_SAMPLES[s]
        lad = [(dna_pos(b, pct, V, t), 0.6, f"{b}") for b in LADDER]
        if smp == ["smear"]:
            lane = [(dna_pos(b, pct, V, t), 0.12) for b in np.geomspace(100, 8000, 25)]
        else:
            lane = [(dna_pos(b, pct, V, t), 0.9) for b in smp]
            if "uncut" in s:
                lane = [(dna_pos(1900, pct, V, t), 0.9), (dna_pos(3800, pct, V, t), 0.4), (dna_pos(7000, pct, V, t), 0.25)]
        bg = 0.0
        if v["stain"] == "No stain":
            lad = [(p, 0) for p, *_ in lad]
            lane = [(p, 0) for p, *_ in lane]
            notes.append("Without stain DNA is invisible.")
        off = any(p > 1 for p, *_ in lad)
        if off:
            notes.append("Small fragments ran off the gel. Run for less time or lower voltage.")
        spread = lad[0][0] - lad[-1][0]
        if pct > 2.2 and max(smp if smp != ["smear"] else [0]) > 3000:
            notes.append("A high % gel cannot separate large DNA. Use 0.7 to 1%.")
        if V > 150:
            notes.append("High voltage heats the gel and makes bands smile and smear.")
        if lad[-1][0] < 0.25:
            notes.append("Bands have not moved far. Run longer.")
        pic = svg.gel([lad, lane], ["Ladder (bp)", "Sample"], title=f"{pct}% agarose, {V} V, {t} min", ran_off=off, background=bg)
        return result(f"Bands for: {s}", ("good" if not notes else "warn", "Clear bands, sizes can be read against the ladder."),
                      [("Gel", f"{pct}% agarose"), ("Field", f"{V} V for {t} min"), ("Resolution of ladder", f"{abs(spread) * 100:.0f}% of the gel")],
                      svg_=pic, notes=notes, explain="Small DNA moves faster. Estimate the size of your band by comparing with the ladder bands next to it.")


@kind("blot")
class Blot(Kind):
    def samples(self):
        md = self.m.get("mode")
        if md == "western":
            return ["Cell lysate: β-actin (42 kDa) and target (70 kDa)", "Patient serum on HIV strip (gp120, p24)"]
        if md == "northern":
            return ["Total RNA: gene expressed in liver, not in muscle"]
        return ["Genomic DNA cut with EcoRI, probe for one gene", "DNA fingerprint of 3 suspects vs crime scene"]

    def params(self):
        return [S("block", "Membrane blocked (milk / BSA) before probing?", ["Yes", "No"], 0, ["Yes"]),
                P("dil", "Antibody / probe dilution", 100, 20000, 2000, 100, "× (1:x)", (1000, 10000)),
                P("wash", "Washes after probing", 0, 6, 3, 1, "", (3, 6)), P("exp", "Exposure time", 1, 300, 30, 1, "s", (10, 120)),
                S("transfer", "Transfer sandwich order", ["Gel on the negative side, membrane on the positive side", "Reversed"], 0,
                  ["Gel on the negative side, membrane on the positive side"])]

    def steps(self):
        return [PPE, ST("Run the gel (SDS-PAGE or agarose) with your samples.", "load"), ST("Build the transfer sandwich: sponge, paper, gel, membrane, paper, sponge.", "set",
                "Molecules move from gel toward the positive side onto the membrane."), ST("Transfer (electric current or capillary).", "start"),
                ST("Block the membrane with milk or BSA.", "mix", "Blocking stops antibodies sticking everywhere."), ST("Add the primary antibody or labelled probe, then wash.", "load"),
                ST("Add the detection reagent and image.", "read"), CLEAN]

    def run(self, s, v, rng):
        notes = []
        if v["transfer"] == "Reversed":
            return result("Blank membrane", ("bad", "The sandwich was reversed, so proteins/DNA moved into the paper, not onto the membrane."),
                          svg_=svg.gel([[], [], []], ["M", "1", "2"], dark="#f8fafc", band="#111827", title="Membrane"), notes=["Membrane must be on the positive (red) side of the gel."])
        sig = min(1.3, 2000 / v["dil"]) * min(1.5, v["exp"] / 30)
        bg = (0.0 if v["block"] == "Yes" else 0.8) + max(0, 3 - v["wash"]) * 0.15 + max(0, (v["exp"] - 120) / 300)
        if v["block"] == "No":
            notes.append("Without blocking the antibody binds the whole membrane: dark background.")
        if v["wash"] < 3:
            notes.append("Too few washes leave unbound antibody: higher background.")
        md = self.m.get("mode")
        if md == "western" and "HIV" in s:
            lanes = [[(0.25, sig, "gp120"), (0.45, sig * 0.9, "gp41"), (0.75, sig, "p24")], [(0.75, 0.0)], [(0.25, sig), (0.75, sig)]]
            labels = ["Positive ctrl", "Negative ctrl", "Patient"]
            head = "Patient is reactive for HIV antibodies (gp120 and p24)"
        elif md == "western":
            lanes = [[(0.30, sig * 0.8, "70 kDa"), (0.52, sig, "42 kDa")], [(0.30, sig * 0.2), (0.52, sig)], [(0.30, sig * 1.2), (0.52, sig)]]
            labels = ["Control", "Treated 1", "Treated 2"]
            head = "Target protein changes with treatment; β-actin (loading control) is equal"
        elif md == "northern":
            lanes = [[(0.4, sig, "2.1 kb")], [(0.4, 0.05)]]
            labels = ["Liver", "Muscle"]
            head = "mRNA (2.1 kb) found in liver only"
        elif "fingerprint" in s:
            pat = {"Scene": [0.2, 0.37, 0.55, 0.8], "S1": [0.25, 0.4, 0.62, 0.7], "S2": [0.2, 0.37, 0.55, 0.8], "S3": [0.18, 0.5, 0.66, 0.85]}
            lanes = [[(p, sig) for p in ps] for ps in pat.values()]
            labels = list(pat)
            head = "Suspect 2 matches the crime-scene DNA pattern"
        else:
            lanes = [[(0.35, sig, "4.3 kb")], [(0.35, sig), (0.6, sig * 0.5, "2.2 kb")]]
            labels = ["Normal", "Patient"]
            head = "Patient shows an extra fragment (gene change)"
        pic = svg.gel(lanes, labels, dark="#f8fafc", band="#111827", title=head, background=min(1.0, bg))
        lvl = "good" if not notes and 0.3 < sig < 1.3 else "warn"
        if sig < 0.25:
            notes.append("Signal too weak: use less dilute antibody/probe or a longer exposure.")
        return result(head, (lvl, "Clean, specific bands." if lvl == "good" else "Blot quality can be improved."),
                      [("Signal", f"{sig:.2f}"), ("Background", f"{min(bg, 1):.2f}")], svg_=pic, notes=notes,
                      explain="Only the band the antibody or probe recognises appears. A loading control (like β-actin) shows that equal amounts were loaded.")


SEQS = {"Cloned insert (check plasmid)": ("ATGGCTAGCAAAGGAGAAGAACTTTTCACTGGAGTTGTCCCAATTCTTGTTGAATTAGATGG", "GFP gene, 100% identity"),
        "16S rRNA of unknown bacterium": ("AGAGTTTGATCCTGGCTCAGATTGAACGCTGGCGGCAGGCCTAACACATGCAAGTCGAACGG", "Escherichia coli 16S rRNA, 99.6% identity"),
        "Patient BRCA1 exon (mutation check)": ("GATTTGAATCAGTTAAGAGATTGCAAGGAATGTTGTAACAAAGAAACTTGGCAAGTAGAATG", "BRCA1 exon 11, one base change (c.3481T>G)")}


@kind("seq")
class Seq(Kind):
    def samples(self):
        return list(SEQS)

    def params(self):
        return [P("conc", "Template amount", 1, 100, 20, 1, "ng/µL", (10, 40)), S("clean", "PCR product cleaned (primers and dNTPs removed)?", ["Yes", "No"], 0, ["Yes"]),
                S("primer", "Sequencing primer", ["One primer only", "Both primers in one tube"], 0, ["One primer only"])]

    def run(self, s, v, rng):
        seq, ident = SEQS[s]
        q = 40.0
        notes = []
        if v["clean"] == "No":
            q -= 15
            notes.append("Leftover primers and dNTPs give noisy, mixed peaks.")
        if v["primer"].startswith("Both"):
            q -= 25
            notes.append("Two primers in one reaction give two overlapping sequences that cannot be read.")
        if v["conc"] < 5 or v["conc"] > 60:
            q -= 10
            notes.append("Too little template gives weak signal; too much gives a short read.")
        col = {"A": "A (green)", "C": "C (blue)", "G": "G (black)", "T": "T (red)"}
        n = len(seq)
        x = np.linspace(0, n, n * 12)
        data = {c: np.zeros_like(x) for c in col.values()}
        for i, b in enumerate(seq):
            h = rng.uniform(0.7, 1.0) * (q / 40)
            data[col[b]] += h * np.exp(-((x - i - 0.5) / 0.18) ** 2)
            for c in col.values():
                data[c] += rng.uniform(0, 0.25 * (40 - q) / 40) * np.exp(-((x - i - 0.5) / 0.2) ** 2)
        df = pd.DataFrame(data, index=pd.Index(np.round(x, 2), name="Base position"))
        called = "".join(b if q > 22 or rng.random() > 0.3 else "N" for b in seq)
        return result(f"Read quality: Q{q:.0f}", ("good" if q >= 30 else "warn" if q >= 20 else "bad", f"Best match: {ident}" if q >= 20 else "Read failed."),
                      [("Average quality", f"Q{q:.0f} ({100 - 10 ** (-q / 10) * 100:.3f}% accurate)"), ("Bases read", f"{n} shown (of about 800)"), ("BLAST result", ident if q >= 20 else "—")],
                      table=[{"Sequence (5′→3′)": called}], chart=line(df, "Electropherogram (first bases)"), notes=notes,
                      explain="Each coloured peak is one base. Q30 means 1 error in 1000 bases.")


@kind("extract")
class Extract(Kind):
    def samples(self):
        if self.m.get("mode") == "rna":
            return ["Cultured cells (10⁶)", "Liver tissue (20 mg)", "Throat swab"]
        return ["Whole blood (200 µL)", "Cheek swab", "Bacterial culture (1 mL)", "Plant leaf (100 mg)"]

    def params(self):
        ps = [P("lysis", "Lysis time", 1, 30, 10, 1, "min", (5, 20)), S("wash", "Both wash steps done?", ["Yes", "Skipped one"], 0, ["Yes"]),
              P("elute", "Elution volume", 20, 200, 50, 10, "µL", (30, 100))]
        if self.m.get("mode") == "rna":
            ps.append(S("dnase", "DNase treatment?", ["Yes", "No"], 0, ["Yes"]))
            ps.append(S("rnase", "RNase-free tips and gloves?", ["Yes", "No"], 0, ["Yes"]))
        return ps

    def run(self, s, v, rng):
        rna = self.m.get("mode") == "rna"
        base = {"Whole blood (200 µL)": 6, "Cheek swab": 2, "Bacterial culture (1 mL)": 15, "Plant leaf (100 mg)": 10,
                "Cultured cells (10⁶)": 15, "Liver tissue (20 mg)": 40, "Throat swab": 0.5}[s]
        total = base * (1 - math.exp(-v["lysis"] / 5)) * rng.uniform(0.85, 1.1)
        conc = total * 1000 / v["elute"]
        r280, r230 = (2.05 if rna else 1.85), 2.1
        notes = []
        if v["wash"] != "Yes":
            r230 = 1.2
            notes.append("Skipping a wash leaves salt and ethanol, which block PCR.")
        rin = 9.0
        if rna and v.get("rnase") == "No":
            rin = 4.0
            notes.append("RNases from skin and dust degraded the RNA.")
        if rna and v.get("dnase") == "No":
            notes.append("Genomic DNA is still present and can give false positives in RT-PCR.")
        mets = [("Concentration", f"{conc:.1f} ng/µL"), ("Total yield", f"{total:.2f} µg"), ("A260/280", f"{r280:.2f}"), ("A260/230", f"{r230:.2f}")]
        if rna:
            mets.append(("RNA integrity (RIN)", f"{rin:.1f} / 10"))
        good = not notes
        return result(f"{conc:.1f} ng/µL {'RNA' if rna else 'DNA'}", ("good" if good else "warn", "High-quality nucleic acid, ready for PCR." if good else "Usable, but quality is reduced."),
                      mets, notes=notes, explain="Lysis breaks cells, the column or beads bind nucleic acid, washes remove impurities and a small elution volume gives a concentrated sample.")


@kind("electroporate")
class Electroporate(Kind):
    def samples(self):
        return ["E. coli electrocompetent cells + plasmid", "Mammalian cells + CRISPR plasmid"]

    def params(self):
        return [P("kv", "Voltage", 0.2, 3.0, 1.8, 0.1, "kV"), S("gap", "Cuvette gap", ["1 mm", "2 mm", "4 mm"], 0),
                S("salt", "DNA desalted (in water)?", ["Yes", "No, in salt buffer"], 0, ["Yes"]), S("cold", "Cells and cuvette ice-cold?", ["Yes", "No"], 0, ["Yes"])]

    def run(self, s, v, rng):
        gap = int(v["gap"].split()[0]) / 10
        field = v["kv"] / gap
        best = 18 if "E. coli" in s else 2.5
        notes = []
        if v["salt"].startswith("No"):
            return result("ARC! Pulse failed", ("bad", "Salt made the sample conduct too well, causing a spark (arc). Cells died."),
                          [("Time constant", "0.3 ms")], notes=["Desalt DNA or use 1 to 2 µL of DNA in water."])
        surv = math.exp(-max(0, field - best) / (best * 0.3))
        eff = 1e9 * math.exp(-((field - best) / (best * 0.35)) ** 2) * (1 if v["cold"] == "Yes" else 0.2) * (1 if "E. coli" in s else 1e-4)
        if v["cold"] == "No":
            notes.append("Cells must be ice-cold for good efficiency.")
        return result(f"Efficiency: {eff:.1e} transformants/µg", ("good" if eff > 1e8 or ("Mammalian" in s and eff > 1e4) else "warn", "Good transformation." if not notes else "Low efficiency."),
                      [("Field strength", f"{field:.1f} kV/cm"), ("Best for these cells", f"about {best} kV/cm"), ("Time constant", f"{4.5 + rng.normal(0, 0.2):.1f} ms"),
                       ("Cell survival", f"{surv * 100:.0f}%")], notes=notes,
                      explain="Field strength = voltage ÷ gap. Too low opens no pores; too high kills cells. Time constant of 4 to 5 ms means a good pulse.")


@kind("imaging")
class Imaging(Kind):
    def samples(self):
        return ["DNA gel with safe stain", "DNA gel with ethidium bromide", "Protein gel (Coomassie blue)"]

    def params(self):
        return [S("light", "Light source", ["UV 302 nm", "Blue light 470 nm", "White light"], 0), P("exp", "Camera exposure", 0.05, 5, 0.5, 0.05, "s", (0.1, 2)),
                S("shield", "UV face shield / cover closed?", ["Yes", "No"], 0, ["Yes"])]

    def run(self, s, v, rng):
        notes = []
        works = (("Coomassie" in s and v["light"] == "White light") or ("ethidium" in s and v["light"].startswith("UV")) or
                 ("safe" in s and v["light"] != "White light"))
        if v["shield"] == "No" and v["light"].startswith("UV"):
            notes.append("UV light burns the eyes and skin. Always use the face shield or close the cabinet.")
        if not works:
            notes.append({"Coomassie": "Coomassie gels are seen with white light.", "ethidium": "Ethidium bromide glows under UV light.",
                          "safe": "Safe stains glow under blue or UV light."}[next(k for k in ("Coomassie", "ethidium", "safe") if k in s)])
        inten = (1.0 if works else 0.0) * min(1.4, v["exp"] / 0.5)
        sat = v["exp"] > 2
        if sat:
            notes.append("Overexposed: bands are saturated and cannot be measured.")
        lad = [(dna_pos(b, 1, 100, 40), 0.6 * inten) for b in LADDER]
        lanes = [lad, [(dna_pos(500, 1, 100, 40), 0.9 * inten)], [(dna_pos(1000, 1, 100, 40), 0.5 * inten), (dna_pos(3000, 1, 100, 40), 0.3 * inten)]]
        pro = "Coomassie" in s
        pic = svg.gel(lanes, ["Ladder", "S1", "S2"], dark="#e0f2fe" if pro else "#0b0b12", band="#1d4ed8" if pro else "#f8fafc",
                      title=f"{v['light']}, {v['exp']} s", background=0.6 if sat else 0)
        table = [{"Lane": "S1", "Band": "500 bp", "Intensity": round(90 * inten)}, {"Lane": "S2", "Band": "1000 bp", "Intensity": round(50 * inten)},
                 {"Lane": "S2", "Band": "3000 bp", "Intensity": round(30 * inten)}]
        return result("Bands imaged" if works else "Nothing visible", ("good" if works and not notes else "warn" if works else "bad",
                      "Image saved; band intensities measured." if works else "Wrong light for this stain."), table=table, svg_=pic, notes=notes,
                      explain="Choose the light that excites your stain, and an exposure that shows bands without white (saturated) pixels.")


@kind("reader")
class Reader(Kind):
    def assays(self):
        return {"elisa": ["ELISA: TSH in patient sera", "ELISA: dengue NS1 antigen"], "mtt": ["MTT cell viability with a drug", "Bradford protein assay", "ELISA: TSH in patient sera"]}[self.m.get("assay", "mtt")]

    def samples(self):
        return self.assays()

    def params(self):
        return [S("wl", "Reading wavelength", ["405 nm", "450 nm", "570 nm", "595 nm", "630 nm"], 1),
                S("ref", "Reference wavelength subtraction (630 nm)", ["On", "Off"], 0, ["On"]),
                S("std", "Standards in duplicate on the plate?", ["Yes", "No"], 0, ["Yes"])]

    def steps(self):
        return [PPE, power(self.m["name"]), ST("Choose the protocol: wavelength, plate type and layout.", "set"),
                ST("Wipe the bottom of the plate and remove bubbles.", "clean", "Bubbles and fingerprints change absorbance."),
                ST("Place the plate with A1 at the top-left corner.", "load"), ST("Read the plate.", "start"),
                ST("Fit the standard curve and calculate unknowns.", "read"), CLEAN]

    def run(self, s, v, rng):
        need = {"ELISA": "450 nm", "MTT": "570 nm", "Bradford": "595 nm"}[s.split(":")[0].split()[0]]
        wl_ok = v["wl"] == need
        notes = [] if wl_ok else [f"This assay is read at {need}."]
        if v["std"] == "No":
            notes.append("Without standards you cannot convert absorbance to concentration.")
        gain = 1.0 if wl_ok else 0.25
        plate_vals = [[0.05] * 12 for _ in range(8)]
        if "MTT" in s:
            doses = [0, 1, 3, 10, 30, 100]
            table = []
            for j, d in enumerate(doses):
                via = 100 / (1 + (d / 12) ** 1.4)
                for r in range(3):
                    plate_vals[r][j * 2] = plate_vals[r][j * 2 + 1] = gain * (0.08 + 1.2 * via / 100) + rng.normal(0, 0.03)
                table.append({"Drug (µM)": d, "Viability (%)": round(via + rng.normal(0, 2), 1)})
            df = pd.DataFrame({"Viability (%)": [t["Viability (%)"] for t in table]}, index=pd.Index(doses, name="Drug concentration (µM)"))
            head = "IC₅₀ ≈ 12 µM"
            mets = [("IC₅₀", "≈ 12 µM" if wl_ok else "cannot be calculated")]
        else:
            stds = [0, 0.5, 1, 2, 5, 10] if "TSH" in s else [0, 0.125, 0.25, 0.5, 1, 2]
            unit = "µIU/mL" if "TSH" in s else ("index" if "NS1" in s else "mg/mL")
            od = [gain * (0.06 + 2.4 * c / (c + (3 if "TSH" in s else 1))) for c in stds]
            for j, o in enumerate(od):
                plate_vals[0][j] = plate_vals[1][j] = o + rng.normal(0, 0.02)
            unknown = {"ELISA: TSH in patient sera": [1.8, 8.5, 0.2], "ELISA: dengue NS1 antigen": [0.3, 4.5, 6.0], "Bradford protein assay": [0.4, 1.1, 1.7]}[s]
            table = []
            for k, u in enumerate(unknown):
                o = gain * (0.06 + 2.4 * u / (u + (3 if "TSH" in s else 1)))
                for r in (3, 4):
                    plate_vals[r][k * 2] = plate_vals[r][k * 2 + 1] = o + rng.normal(0, 0.02)
                est = np.interp(o, od, stds) if v["std"] == "Yes" else None
                interp = ""
                if "TSH" in s and est is not None:
                    interp = "Normal (0.4 to 4.0)" if 0.4 <= est <= 4 else "High: hypothyroid" if est > 4 else "Low: hyperthyroid"
                if "NS1" in s and est is not None:
                    interp = "Positive" if est > 1.1 else "Negative"
                table.append({"Sample": f"Patient {k + 1}" if "Bradford" not in s else f"Sample {k + 1}", "OD": round(o, 3),
                              "Result": f"{est:.2f} {unit}" if est is not None else "—", "Interpretation": interp})
            df = pd.DataFrame({"OD": od}, index=pd.Index(stds, name=f"Standard ({unit})"))
            head = "Standard curve fitted"
            mets = [("Blank OD", f"{od[0]:.3f}"), ("Top standard OD", f"{od[-1]:.3f}")]
        if v["ref"] == "Off":
            notes.append("Reference wavelength corrects for scratches and dirt on the plate.")
        pic = svg.wells(plate_vals, 0, 2.5, title="Plate map (darker = higher absorbance)")
        return result(head, ("good" if not notes else "warn", "Valid plate." if not notes else "Plate read has issues."), mets, table=table,
                      chart=line(df, "Dose response" if "MTT" in s else "Standard curve"), svg_=pic, notes=notes,
                      explain="Unknown concentrations are read off the standard curve made on the same plate.")


@kind("washer")
class Washer(Kind):
    def samples(self):
        return ["ELISA plate after antibody incubation"]

    def params(self):
        return [P("cycles", "Wash cycles", 0, 8, 3, 1, "", (3, 6)), P("vol", "Volume per well", 50, 400, 300, 10, "µL", (250, 350)),
                P("soak", "Soak time", 0, 60, 5, 1, "s", (0, 30)), S("tap", "Plate tapped dry after last wash?", ["Yes", "No"], 0, ["Yes"])]

    def run(self, s, v, rng):
        left = 100 * (0.12 if v["vol"] >= 250 else 0.3) ** v["cycles"] * (1 if v["soak"] < 1 else 0.7)
        bg = 0.05 + left / 100 * 2 + (0.08 if v["tap"] == "No" else 0)
        x = np.arange(0, 9)
        df = pd.DataFrame({"Unbound left (%)": 100 * (0.12 if v["vol"] >= 250 else 0.3) ** x}, index=pd.Index(x, name="Wash cycle"))
        return result(f"Background OD = {bg:.3f}", ("good" if bg < 0.12 else "warn", "Clean wells, low background." if bg < 0.12 else "High background: wash more."),
                      [("Unbound material left", f"{left:.2f}%"), ("Background OD", f"{bg:.3f}")], chart=line(df, "Washing removes unbound antibody"),
                      explain="Each wash removes most of what is left. 3 to 5 washes give a clean background.")


# ---------------- microbiology ----------------
CFU = {"Raw milk": 2.4e6, "Pasteurised milk": 8e3, "Drinking water": 40, "Soil suspension": 5e7, "E. coli overnight culture": 2e9}


@kind("colony")
class Colony(Kind):
    def samples(self):
        return list(CFU)

    def params(self):
        return [P("dil", "Dilution plated (10⁻ˣ)", 0, 9, 3, 1, "x"), S("vol", "Volume plated", ["0.1 mL (spread)", "1 mL (pour)"], 0),
                P("hrs", "Incubated for", 6, 72, 24, 1, "h", (18, 48))]

    def steps(self):
        return [PPE, ST("Switch on the light and place the plate upside down on the grid.", "power"), ST("Set the counter to zero.", "set"),
                ST("Touch each colony once with the pen; mark as you go.", "start", "Marking avoids counting a colony twice."),
                ST("Use plates with 30 to 300 colonies.", "read"), ST("Calculate CFU/mL = colonies ÷ (volume × dilution).", "read"), CLEAN]

    def run(self, s, v, rng):
        vol = 0.1 if v["vol"].startswith("0.1") else 1.0
        dil = 10 ** -v["dil"]
        mean = CFU[s] * dil * vol * (min(1, v["hrs"] / 18))
        n = int(rng.poisson(min(mean, 5000)))
        shown = min(n, 400)
        cols = []
        for _ in range(shown):
            r, a = math.sqrt(rng.uniform(0, 0.9)), rng.uniform(0, 2 * math.pi)
            cols.append((r * math.cos(a), r * math.sin(a), rng.uniform(1.5, 4.0 if n < 100 else 2.5)))
        pic = svg.plate(cols, title=f"10⁻{v['dil']} dilution, {vol} mL", confluent=1.0 if n > 2000 else 0)
        notes = []
        if n > 300:
            head = "TNTC (too numerous to count)"
            notes.append("More than 300 colonies: use a higher dilution.")
            cfu = None
        elif n < 30:
            head = f"{n} colonies (too few to be reliable)"
            notes.append("Fewer than 30 colonies is statistically unreliable: use a lower dilution.")
            cfu = n / (vol * dil) if n else 0
        else:
            head = f"{n} colonies"
            cfu = n / (vol * dil)
        return result(head, ("good" if not notes else "warn", f"Count = {cfu:.2e} CFU/mL" if cfu is not None else "Count not possible on this plate"),
                      [("Colonies counted", str(n) if n <= 300 else ">300"), ("CFU/mL", f"{cfu:.2e}" if cfu else "—"), ("True value", f"{CFU[s]:.1e} CFU/mL")],
                      svg_=pic, notes=notes, explain="CFU/mL = number of colonies ÷ (volume plated in mL × dilution factor). Only plates with 30 to 300 colonies are counted.")


@kind("cellcount")
class CellCount(Kind):
    def samples(self):
        return ["Yeast culture", "E. coli culture (OD 0.5)", "Cultured human cells"]

    def params(self):
        return [P("dil", "Dilution", 1, 1000, 10, 1, "×"), P("squares", "Squares counted", 1, 25, 5, 1, "", (4, 25)),
                S("dye", "Trypan blue for live/dead?", ["Yes", "No"], 0)]

    def run(self, s, v, rng):
        true = {"Yeast culture": 5e7, "E. coli culture (OD 0.5)": 4e8, "Cultured human cells": 1.2e6}[s]
        per_sq_vol = 4e-6 if "E. coli" not in s else 5e-8  # mL per square (0.1 mm deep large square vs Petroff)
        mean = true / v["dil"] * per_sq_vol
        counts = rng.poisson(mean, int(v["squares"]))
        avg = counts.mean()
        est = avg / per_sq_vol * v["dil"]
        notes = []
        if avg > 50:
            notes.append("Too many cells per square to count accurately: dilute more.")
        if avg < 5:
            notes.append("Too few cells per square: use less dilution or count more squares.")
        mets = [("Average per square", f"{avg:.1f}"), ("Cells per mL", f"{est:.2e}"), ("True value", f"{true:.1e}")]
        if v["dye"] == "Yes" and "human" in s:
            mets.append(("Viability", f"{92 + rng.normal(0, 2):.0f}% (blue = dead)"))
        return result(f"{est:.2e} cells/mL", ("good" if not notes else "warn", "Good count."), mets, table=[{"Square": i + 1, "Cells": int(c)} for i, c in enumerate(counts)],
                      notes=notes, explain="Cells/mL = average per square ÷ volume of one square × dilution. Count enough squares for 100 to 300 cells in total.")


@kind("airsample")
class AirSample(Kind):
    LIM = {"Clean room Grade A (aseptic filling)": 1, "Clean room Grade B": 10, "Operation theatre": 35, "Hospital corridor": 500}

    def samples(self):
        return list(self.LIM)

    def params(self):
        return [P("vol", "Air sampled", 50, 1000, 1000, 50, "L", (500, 1000)), P("hrs", "Plate incubated", 12, 120, 72, 12, "h", (48, 120))]

    def run(self, s, v, rng):
        true = {"Clean room Grade A (aseptic filling)": 0.5, "Clean room Grade B": 6, "Operation theatre": 25, "Hospital corridor": 380}[s]
        n = rng.poisson(true * v["vol"] / 1000 * min(1, v["hrs"] / 48))
        cfu = n / v["vol"] * 1000
        lim = self.LIM[s]
        ok = cfu <= lim
        cols = [(rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 3) for _ in range(min(n, 300))]
        return result(f"{cfu:.0f} CFU/m³", ("good" if ok else "bad", f"Within the limit of {lim} CFU/m³." if ok else f"Above the limit of {lim} CFU/m³: clean and investigate."),
                      [("Colonies on plate", str(n)), ("Limit", f"≤ {lim} CFU/m³")], svg_=svg.plate(cols, title=f"{v['vol']} L of air"),
                      explain="CFU per cubic metre = colonies ÷ litres sampled × 1000.")


@kind("streak")
class Streak(Kind):
    def samples(self):
        return ["Mixed culture (E. coli + S. aureus)", "Urine sample"]

    def params(self):
        return [S("flame", "Flame the loop between quadrants?", ["Yes, red hot each time", "No"], 0, ["Yes, red hot each time"]),
                S("cool", "Let loop cool before touching culture?", ["Yes", "No"], 0, ["Yes"]),
                S("pattern", "Streak pattern", ["Four-quadrant streak", "Zigzag all over the plate"], 0, ["Four-quadrant streak"])]

    def steps(self):
        return [PPE, ST("Light the Bunsen burner and work near the flame.", "flame"), ST("Flame the loop until red hot and let it cool.", "flame"),
                ST("Take a loopful of sample and streak quadrant 1.", "load"), ST("Flame, cool, then drag from quadrant 1 into quadrant 2; repeat for 3 and 4.", "start",
                   "Each quadrant has fewer cells, so quadrant 4 gives single colonies."), ST("Flame the loop, label the plate and incubate upside down.", "close"),
                ST("Next day, look for isolated colonies.", "read"), CLEAN]

    def run(self, s, v, rng):
        notes = []
        cols = []
        quad = v["pattern"].startswith("Four")
        if v["cool"] == "No":
            notes.append("A hot loop kills the bacteria you pick up.")
        dilute = quad and v["flame"].startswith("Yes")
        if not v["flame"].startswith("Yes") and quad:
            notes.append("Without flaming between quadrants, cells are not diluted enough to give single colonies.")
        if not quad:
            notes.append("Zigzag streaking gives a lawn, not isolated colonies.")
        kill = 0.05 if v["cool"] == "No" else 1
        for q, (cx, cy) in enumerate([(-0.45, -0.45), (0.45, -0.45), (0.45, 0.45), (-0.45, 0.45)]):
            n = int((400 if not dilute else [400, 120, 30, 8][q]) * kill)
            for _ in range(n):
                cols.append((cx + rng.normal(0, 0.18), cy + rng.normal(0, 0.18), rng.uniform(1, 2.5) if n > 50 else rng.uniform(3, 5)))
        isolated = dilute and kill == 1
        return result("Isolated colonies in quadrants 3 and 4" if isolated else "No isolated colonies", ("good" if isolated else "bad",
                      "You can now pick one colony to get a pure culture." if isolated else "Repeat the streak with correct technique."),
                      svg_=svg.plate(cols, colour="#fde68a", title="Streak plate after 24 h"), notes=notes,
                      explain="Streaking dilutes the cells across the plate until single cells grow into separate colonies.")


ORGS_ID = {"Unknown isolate from urine": ("Escherichia coli", {"Gram": "Negative rod", "Oxidase": "−", "Catalase": "+", "Indole": "+", "Lactose": "+", "Citrate": "−", "Urease": "−"}),
           "Unknown isolate from wound": ("Staphylococcus aureus", {"Gram": "Positive cocci in clusters", "Catalase": "+", "Coagulase": "+", "Mannitol": "+", "DNase": "+"}),
           "Unknown isolate from blood": ("Klebsiella pneumoniae", {"Gram": "Negative rod", "Oxidase": "−", "Indole": "−", "Citrate": "+", "Urease": "+", "Lactose": "+"}),
           "Unknown isolate from pus (oxidase +)": ("Pseudomonas aeruginosa", {"Gram": "Negative rod", "Oxidase": "+", "Lactose": "−", "Pigment": "Green (pyocyanin)", "Growth at 42 °C": "+"})}
AST = {"Escherichia coli": {"Ampicillin": (32, 8, 32), "Ciprofloxacin": (0.03, 0.25, 1), "Nitrofurantoin": (16, 32, 128), "Ceftriaxone": (0.5, 1, 4)},
       "Staphylococcus aureus": {"Penicillin": (2, 0.12, 0.25), "Oxacillin (MRSA test)": (0.5, 2, 4), "Vancomycin": (1, 2, 16), "Linezolid": (2, 4, 8)},
       "Klebsiella pneumoniae": {"Ampicillin": (64, 8, 32), "Meropenem": (0.12, 1, 4), "Ceftriaxone": (16, 1, 4), "Amikacin": (2, 16, 64)},
       "Pseudomonas aeruginosa": {"Ceftazidime": (4, 8, 32), "Piperacillin-tazobactam": (8, 16, 128), "Meropenem": (1, 2, 8), "Ciprofloxacin": (0.25, 0.5, 2)}}


@kind("microid")
class MicroID(Kind):
    def samples(self):
        return list(ORGS_ID)

    def params(self):
        return [S("pure", "Inoculum from a single isolated colony?", ["Yes", "No, mixed colonies"], 0, ["Yes"]),
                S("mcf", "Suspension turbidity", ["0.5 McFarland (correct)", "Too heavy (2 McFarland)", "Too light"], 0, ["0.5 McFarland (correct)"])]

    def run(self, s, v, rng):
        org, tests = ORGS_ID[s]
        if v["pure"].startswith("No"):
            return result("Identification failed: mixed culture", ("bad", "Reactions from two organisms mixed, giving no match."),
                          notes=["Always start from one isolated colony (re-streak first)."])
        conf = 99 if v["mcf"].startswith("0.5") else 85
        notes = [] if conf > 95 else ["Wrong inoculum density changes reaction speed and lowers confidence."]
        table = [{"Test": k, "Result": val} for k, val in tests.items()]
        mets = [("Identification", org), ("Confidence", f"{conf}% (excellent)" if conf > 95 else f"{conf}% (acceptable)")]
        if self.m.get("ast"):
            for ab, (mic, s_bp, r_bp) in AST[org].items():
                cat = "S (sensitive)" if mic <= s_bp else "R (resistant)" if mic >= r_bp else "I (intermediate)"
                table.append({"Test": f"MIC {ab}", "Result": f"{mic} µg/mL → {cat}"})
            best = [ab for ab, (mic, s_bp, _) in AST[org].items() if mic <= s_bp]
            mets.append(("Antibiotics that work", ", ".join(best)))
        return result(org, ("good" if not notes else "warn", f"Identified as {org}."), mets, table=table, notes=notes,
                      explain="Each species has a typical pattern of biochemical reactions. MIC is the lowest antibiotic concentration that stops growth; it is compared to breakpoints to call S, I or R.")


@kind("growth")
class Growth(Kind):
    def samples(self):
        return ["Blood culture: patient with sepsis", "Blood culture: patient without infection", "E. coli with ampicillin (resistant strain)", "E. coli with ampicillin (sensitive strain)"]

    def params(self):
        return [P("hrs", "Monitoring time", 12, 120, 48, 6, "h", (24, 120)), P("vol", "Blood volume per bottle", 1, 10, 8, 1, "mL", (8, 10))]

    def run(self, s, v, rng):
        t = np.arange(0, v["hrs"] + 0.1, 0.5)
        if "without" in s:
            y = 0.05 + rng.normal(0, 0.005, len(t))
            ttp = None
        else:
            lag = {"sepsis": 10, "resistant": 3, "sensitive": 3}[next(k for k in ("sepsis", "resistant", "sensitive") if k in s)]
            if "sepsis" in s:
                lag += (10 - v["vol"]) * 1.5
            cap = 0.05 if "sensitive" in s else 1.5
            y = 0.05 + (cap - 0.05) / (1 + np.exp(-(t - lag - 6) / 1.5)) + rng.normal(0, 0.005, len(t))
            if "sensitive" in s:
                y = 0.05 + 0.15 * np.exp(-((t - 4) / 2) ** 2) + rng.normal(0, 0.005, len(t))
            above = np.where(y > 0.3)[0]
            ttp = float(t[above[0]]) if len(above) else None
        notes = [] if v["vol"] >= 8 else ["Less blood means fewer bacteria in the bottle and later or missed detection."]
        df = pd.DataFrame({"Growth signal": y}, index=pd.Index(t, name="Hours"))
        head = f"POSITIVE at {ttp:.1f} h" if ttp else "No growth detected"
        return result(head, ("bad" if ttp and "sepsis" in s else "good", "Alarm! Do Gram stain and subculture now." if ttp and "sepsis" in s else
                             "Antibiotic works: growth stopped." if "sensitive" in s else "Antibiotic does not work: bacteria grow." if "resistant" in s else "Negative after monitoring."),
                      [("Time to positivity", f"{ttp:.1f} h" if ttp else "—")], chart=line(df, "Growth monitoring"), notes=notes,
                      explain="The system reads every 10 minutes; a fast rise means many or fast-growing bacteria.")


@kind("filter")
class Filter(Kind):
    def samples(self):
        md = self.m.get("mode")
        if md == "dialysis":
            return ["Protein in 1 M NaCl (remove salt)"]
        if md in ("tff", "uf"):
            return ["Antibody 1 g/L, 2 L (concentrate 10×)", "Whey protein, 5 L"]
        if md == "mf":
            return ["Fermentation broth (remove cells)", "Fruit juice (clarify)"]
        return ["Antibiotic solution (heat-sensitive)", "Serum for cell culture", "Tap water (count bacteria)"]

    def params(self):
        md = self.m.get("mode")
        if md == "dialysis":
            return [P("ratio", "Buffer volume ÷ sample volume", 10, 1000, 200, 10, "×", (100, 1000)), P("changes", "Buffer changes", 0, 4, 2, 1, "", (2, 4)),
                    S("mwco", "Membrane cut-off", ["3.5 kDa", "14 kDa", "100 kDa"], 1, ["3.5 kDa", "14 kDa"])]
        if md in ("tff", "uf", "mf"):
            return [P("tmp", "Transmembrane pressure", 0.2, 3, 1, 0.1, "bar", (0.5, 1.5)), P("cross", "Crossflow rate", 0.5, 10, 4, 0.5, "L/min", (2, 8)),
                    S("mwco", "Membrane", ["10 kDa", "30 kDa", "100 kDa", "0.2 µm"], 1 if md != "mf" else 3)]
        return [S("pore", "Membrane pore size", ["0.22 µm", "0.45 µm", "1.2 µm"], 0, ["0.22 µm"]), P("press", "Vacuum / pressure", 0.1, 1, 0.5, 0.1, "bar", (0.3, 0.8)),
                S("prewet", "Membrane pre-wet / integrity checked?", ["Yes", "No"], 0, ["Yes"])]

    def run(self, s, v, rng):
        md = self.m.get("mode")
        if md == "dialysis":
            ts = np.linspace(0, 24, 97)
            per = 1 / (1 + v["ratio"])
            stage = 24 / (v["changes"] + 1)
            left, c0 = [], 1.0
            for t_ in ts:
                k = min(int(t_ // stage), int(v["changes"]))
                c_start = per ** k
                left.append(100 * (c_start * per + (c_start - c_start * per) * math.exp(-(t_ - k * stage) / 1.5)))
            loss = 0 if v["mwco"] != "100 kDa" else 60
            notes = ["100 kDa membrane lets the protein leak out too."] if loss else []
            df = pd.DataFrame({"Salt left (%)": left}, index=pd.Index(ts, name="Hours"))
            return result(f"Salt left: {left[-1]:.2f}%", ("good" if left[-1] < 1 and not loss else "warn", "Buffer exchanged." if left[-1] < 1 else "Not enough salt removed."),
                          [("Salt left", f"{left[-1]:.3f}%"), ("Protein recovered", f"{100 - loss - rng.uniform(1, 4):.0f}%")], chart=line(df, "Dialysis"), notes=notes,
                          explain="Salt spreads until equal on both sides; changing the buffer pushes it down again. Big buffer volume and 2 to 3 changes remove >99.9%.")
        if md in ("tff", "uf", "mf"):
            mw = {"10 kDa": 10, "30 kDa": 30, "100 kDa": 100, "0.2 µm": 1e6}[v["mwco"]]
            prod = 150 if "Antibody" in s else 18 if "Whey" in s else 1e7
            ret = 100 if prod > mw * 3 else 60 if prod > mw else 5
            flux = 60 * v["tmp"] / (1 + v["tmp"] / (0.3 * v["cross"]))
            notes = []
            if v["tmp"] > 0.6 * v["cross"] / 2 + 0.6:
                notes.append("High pressure with low crossflow packs a gel layer on the membrane (fouling).")
            if ret < 90:
                notes.append("The membrane cut-off is too large; product passes into the permeate. Use one 3 to 5 times smaller than the product.")
            vol0 = 2.0 if "Antibody" in s else 5.0
            ts = np.linspace(0, 60, 61)
            perm = np.minimum(vol0 * 0.9, flux * 0.05 * ts / 60 * 20)
            df = pd.DataFrame({"Retentate volume (L)": vol0 - perm}, index=pd.Index(ts, name="Minutes"))
            cf = vol0 / (vol0 - perm[-1])
            return result(f"Concentrated {cf:.1f}×, retention {ret}%", ("good" if not notes else "warn", "Good process." if not notes else "Process needs tuning."),
                          [("Flux", f"{flux:.0f} L/m²/h"), ("Concentration factor", f"{cf:.1f}×"), ("Product retention", f"{ret}%")], chart=line(df, "Volume during filtration"), notes=notes,
                          explain="In tangential flow, liquid sweeps along the membrane, so it stays clean. Pressure pushes permeate through; crossflow keeps the surface clear.")
        pore = float(v["pore"].split()[0])
        steril = pore <= 0.22 and v["prewet"] == "Yes"
        notes = [] if steril else (["0.45 µm and larger filters let small bacteria through; use 0.22 µm."] if pore > 0.22 else ["Untested membranes may have a tear."])
        flow = 40 * v["press"] * pore / 0.22 ** 0.5
        if "Tap water" in s:
            n = rng.poisson(45 if pore <= 0.45 else 20)
            cols = [(rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 2.5) for _ in range(n)]
            return result(f"{n} CFU per 100 mL", ("good" if n == 0 else "warn", "Bacteria trapped on the membrane were counted after incubation."),
                          [("Coliform count", f"{n} CFU/100 mL"), ("Drinking-water limit", "0 coliforms per 100 mL")], svg_=svg.plate(cols, colour="#22c55e", title="Membrane on agar"),
                          explain="Membrane filtration catches every bacterium from 100 mL, so even low numbers can be counted.")
        return result("Filtrate is sterile" if steril else "Filtrate may not be sterile", ("good", "Ready to use in cultures.") if steril else ("bad", "Risk of contamination."),
                      [("Flow rate", f"{flow:.0f} mL/min"), ("Bacteria passing", "0 (retained)" if steril else "some")], notes=notes,
                      explain="A 0.22 µm membrane holds back all bacteria. Viruses and mycoplasma can still pass.")


# ---------------- clinical ----------------
PANELS = {
    "biochem": [("Glucose (fasting)", "mg/dL", 70, 100), ("Urea", "mg/dL", 15, 40), ("Creatinine", "mg/dL", 0.6, 1.2), ("Total cholesterol", "mg/dL", 0, 200),
                ("Triglycerides", "mg/dL", 0, 150), ("ALT (SGPT)", "U/L", 7, 40), ("AST (SGOT)", "U/L", 8, 40), ("Total bilirubin", "mg/dL", 0.2, 1.2), ("Albumin", "g/dL", 3.5, 5.0)],
    "cbc": [("Haemoglobin", "g/dL", 12, 16), ("RBC count", "million/µL", 4.2, 5.4), ("WBC count", "/µL", 4000, 11000), ("Platelets", "/µL", 150000, 450000),
            ("PCV (HCT)", "%", 36, 48), ("MCV", "fL", 80, 100), ("Neutrophils", "%", 40, 70), ("Lymphocytes", "%", 20, 40)],
    "lyte": [("Sodium (Na⁺)", "mmol/L", 135, 145), ("Potassium (K⁺)", "mmol/L", 3.5, 5.1), ("Chloride (Cl⁻)", "mmol/L", 98, 107), ("Ionised calcium", "mmol/L", 1.12, 1.32)],
    "abg": [("pH", "", 7.35, 7.45), ("pCO₂", "mmHg", 35, 45), ("pO₂", "mmHg", 80, 100), ("HCO₃⁻", "mmol/L", 22, 26), ("O₂ saturation", "%", 95, 100)],
    "coag": [("PT", "s", 11, 13.5), ("INR", "", 0.8, 1.2), ("APTT", "s", 25, 35), ("Fibrinogen", "mg/dL", 200, 400)],
    "hba1c": [("HbA1c", "%", 4.0, 5.6), ("Estimated average glucose", "mg/dL", 70, 114)],
    "urine": [("pH", "", 4.5, 8.0), ("Specific gravity", "", 1.005, 1.030), ("Protein", "mg/dL", 0, 14), ("Glucose", "mg/dL", 0, 14), ("Ketones", "mg/dL", 0, 4),
              ("Blood (RBC)", "/µL", 0, 4), ("Leukocytes", "/µL", 0, 9), ("Nitrite", "", 0, 0)],
    "esr": [("ESR (Westergren, 1 h)", "mm/h", 0, 20)],
    "thyroid": [("TSH", "µIU/mL", 0.4, 4.0), ("Free T4", "ng/dL", 0.8, 1.8), ("Free T3", "pg/mL", 2.3, 4.2)],
    "clia": [("Vitamin D (25-OH)", "ng/mL", 30, 100), ("Vitamin B12", "pg/mL", 200, 900), ("Ferritin", "ng/mL", 15, 150), ("Troponin I", "ng/mL", 0, 0.04)],
    "bili": [("Total bilirubin", "mg/dL", 0.2, 1.2), ("Direct bilirubin", "mg/dL", 0, 0.3), ("Indirect bilirubin", "mg/dL", 0.2, 0.9)],
    "glucose": [("Blood glucose", "mg/dL", 70, 140)],
    "osmo": [("Serum osmolality", "mOsm/kg", 275, 295), ("Urine osmolality", "mOsm/kg", 300, 900)],
}
PATIENTS = {
    "biochem": {"Healthy adult": [88, 28, 0.9, 170, 110, 22, 25, 0.7, 4.3], "Diabetic patient": [182, 34, 1.1, 238, 260, 30, 28, 0.8, 4.1],
                "Liver disease (hepatitis)": [90, 20, 0.8, 160, 140, 480, 390, 5.6, 3.0], "Kidney failure": [110, 145, 6.8, 190, 180, 25, 30, 0.9, 3.2]},
    "cbc": {"Healthy adult": [14.2, 4.9, 7200, 260000, 43, 88, 60, 30], "Iron-deficiency anaemia": [8.6, 3.9, 6800, 410000, 29, 70, 58, 32],
            "Bacterial infection": [13.5, 4.6, 18500, 310000, 41, 87, 86, 9], "Dengue fever": [15.8, 5.1, 3200, 42000, 48, 89, 40, 50]},
    "lyte": {"Healthy adult": [140, 4.2, 102, 1.22], "Severe diarrhoea (dehydration)": [131, 2.9, 96, 1.1], "Kidney failure": [133, 6.8, 99, 1.05]},
    "abg": {"Healthy adult": [7.40, 40, 95, 24, 98], "Asthma attack (respiratory acidosis)": [7.28, 58, 62, 26, 89], "Diabetic ketoacidosis (metabolic acidosis)": [7.18, 24, 98, 9, 97]},
    "coag": {"Healthy adult": [12.2, 1.0, 30, 300], "On warfarin (well controlled)": [28, 2.6, 36, 310], "Haemophilia A": [12.5, 1.0, 72, 290]},
    "hba1c": {"Non-diabetic": [5.2, 103], "Prediabetes": [6.0, 126], "Poorly controlled diabetes": [9.4, 223]},
    "urine": {"Healthy adult": [6.0, 1.015, 0, 0, 0, 0, 0, 0], "Uncontrolled diabetes": [5.5, 1.030, 15, 500, 40, 0, 0, 0], "Urinary tract infection": [7.5, 1.012, 30, 0, 0, 25, 75, 1]},
    "esr": {"Healthy adult": [8], "Tuberculosis": [78], "Rheumatoid arthritis": [46]},
    "thyroid": {"Healthy adult": [2.1, 1.2, 3.1], "Hypothyroidism": [18.5, 0.5, 1.9], "Hyperthyroidism (Graves)": [0.01, 3.9, 9.8]},
    "clia": {"Healthy adult": [42, 520, 85, 0.01], "Vitamin deficiency (vegetarian, indoor)": [11, 140, 9, 0.01], "Heart attack": [35, 480, 120, 2.8]},
    "bili": {"Healthy adult": [0.8, 0.2, 0.6], "Newborn jaundice": [16.5, 0.6, 15.9], "Obstructive jaundice (gallstone)": [9.5, 7.8, 1.7]},
    "glucose": {"Fasting, healthy": [92], "After meal, diabetic": [265], "Hypoglycaemia": [48]},
    "osmo": {"Healthy adult": [288, 650], "Dehydration": [312, 1050], "Water intoxication (SIADH)": [258, 520]},
}
MEANING = {
    "Diabetic patient": "High glucose and lipids: suggests diabetes with dyslipidaemia.", "Liver disease (hepatitis)": "Very high ALT and AST with high bilirubin: liver cell damage.",
    "Kidney failure": "High urea, creatinine and potassium: kidneys are not clearing waste.", "Iron-deficiency anaemia": "Low Hb and small red cells (low MCV): iron deficiency.",
    "Bacterial infection": "High WBC with many neutrophils: bacterial infection.", "Dengue fever": "Low platelets and low WBC with high PCV: typical of dengue.",
    "Severe diarrhoea (dehydration)": "Low sodium and potassium from fluid loss.", "Asthma attack (respiratory acidosis)": "Low pH with high CO₂ and low O₂: breathing failure.",
    "Diabetic ketoacidosis (metabolic acidosis)": "Low pH and very low bicarbonate: metabolic acidosis.", "On warfarin (well controlled)": "INR 2 to 3 is the target on warfarin.",
    "Haemophilia A": "Only APTT is long: intrinsic pathway factor (VIII) deficiency.", "Prediabetes": "HbA1c 5.7 to 6.4%: prediabetes.",
    "Poorly controlled diabetes": "HbA1c above 6.5% confirms diabetes; above 9% means poor control.", "Uncontrolled diabetes": "Glucose and ketones in urine.",
    "Urinary tract infection": "Leukocytes and nitrite in urine: bacterial infection.", "Tuberculosis": "Very high ESR: strong chronic inflammation.",
    "Rheumatoid arthritis": "Raised ESR from inflammation.", "Hypothyroidism": "High TSH with low T4: underactive thyroid.",
    "Hyperthyroidism (Graves)": "Very low TSH with high T3 and T4: overactive thyroid.", "Vitamin deficiency (vegetarian, indoor)": "Low vitamin D, B12 and iron stores.",
    "Heart attack": "Raised troponin: heart muscle damage.", "Newborn jaundice": "High indirect bilirubin: consider phototherapy.",
    "Obstructive jaundice (gallstone)": "Mostly direct bilirubin: bile flow is blocked.", "After meal, diabetic": "High sugar: adjust treatment.",
    "Hypoglycaemia": "Low sugar: give glucose immediately.", "Dehydration": "High serum osmolality from water loss.", "Water intoxication (SIADH)": "Low serum osmolality from water retention.",
}


@kind("clinical")
class Clinical(Kind):
    def panel(self):
        return self.m.get("panel", "biochem")

    def samples(self):
        return list(PATIENTS[self.panel()])

    def params(self):
        return [S("qc", "Daily quality control (QC) passed?", ["Yes, within limits", "Not run"], 0, ["Yes, within limits"]),
                S("sample", "Sample condition", ["Good (clear)", "Haemolysed (red serum)", "Lipaemic (milky)", "Old (left 8 hours)"], 0, ["Good (clear)"]),
                S("tube", "Correct tube used?", ["Yes", "No"], 0, ["Yes"])]

    def steps(self):
        p = self.panel()
        tube = {"cbc": "EDTA (purple top)", "coag": "sodium citrate (blue top)", "hba1c": "EDTA (purple top)", "esr": "citrate (black top) or EDTA",
                "glucose": "finger prick, first drop wiped", "abg": "heparin syringe from an artery", "urine": "clean urine container"}.get(p, "plain or gel tube (red/yellow top)")
        return [PPE, ST("Check patient ID and the request form; label the sample.", "set", "Wrong labels are the most common lab error."),
                ST(f"Collect the sample in the correct tube: {tube}.", "load"),
                ST("Switch on the analyser and run quality control samples.", "calibrate", "QC proves the machine gives correct values today."),
                ST("Load the sample (and reagents) and start the test.", "start"), ST("Check flags and compare results with reference ranges.", "read"),
                ST("Report, then dispose of samples as biohazard waste.", "clean")]

    def run(self, s, v, rng):
        p = self.panel()
        tests = PANELS[p]
        vals = list(PATIENTS[p][s])
        notes = []
        if v["sample"].startswith("Haemolysed"):
            for i, (n, *_) in enumerate(tests):
                if "Potassium" in n:
                    vals[i] *= 1.4
                if "AST" in n:
                    vals[i] *= 1.5
            notes.append("Haemolysis releases potassium and AST from red cells: falsely high values.")
        if v["sample"].startswith("Lipaemic"):
            notes.append("Milky (lipaemic) serum scatters light and interferes with many tests.")
        if v["sample"].startswith("Old"):
            for i, (n, *_) in enumerate(tests):
                if "Glucose" in n or "glucose" in n:
                    vals[i] *= 0.75
            notes.append("Cells keep using glucose: old samples show falsely low glucose.")
        if v["qc"].startswith("Not"):
            notes.append("Without QC you cannot trust today's results.")
            vals = [x * rng.uniform(0.92, 1.1) for x in vals]
        if v["tube"] == "No":
            notes.append("Wrong tube (anticoagulant) can change results. For example EDTA lowers calcium.")
        table, flags = [], 0
        for (name, unit, lo, hi), x in zip(tests, vals):
            x = x * rng.normal(1, 0.002 if unit == "" else 0.008)
            flag = "H" if x > hi else "L" if x < lo else ""
            flags += bool(flag)
            d = 2 if abs(x) < 10 else 1 if abs(x) < 1000 else 0
            if unit == "" and abs(x) < 2:
                d = 3 if "gravity" in name else 2
            table.append({"Test": name, "Result": f"{x:,.{d}f}", "Unit": unit, "Reference range": f"{lo:g} to {hi:g}", "Flag": {"H": "High ⬆️", "L": "Low ⬇️"}.get(flag, "")})
        meaning = MEANING.get(s, "All values within reference ranges." if flags == 0 else "Some values outside the range.")
        lvl = "good" if not notes else "warn"
        return result(f"{len(tests)} test(s) done, {flags} abnormal", (lvl, meaning), [("Abnormal results", str(flags)), ("Patient profile", s)], table=table,
                      chart=line(pd.DataFrame({"% of upper reference limit": [float(str(r['Result']).replace(',', '')) / max(t[3], 1e-9) * 100 for r, t in zip(table, tests)]},
                                              index=pd.Index([t[0] for t in tests], name="Test")), "Result vs upper limit", "bar") if len(tests) > 1 else None,
                      notes=notes, explain="This is a learning simulation with typical values. Real diagnosis needs a qualified doctor.")


# ---------------- food ----------------
FOODS = {  # per 100 g: moisture, fat, protein, ash, fibre, carbs, kcal
    "Wheat flour (atta)": (11.0, 1.7, 12.1, 1.6, 11.2, 62.4, 340), "Peanuts": (6.5, 49.2, 25.8, 2.3, 8.5, 7.7, 567), "Paneer": (52.0, 25.0, 18.3, 1.8, 0.0, 2.9, 321),
    "Milk powder (whole)": (2.5, 26.7, 26.3, 6.1, 0.0, 38.4, 496), "Biscuits": (3.5, 18.0, 7.0, 1.5, 2.5, 67.5, 470), "Soybean": (10.0, 19.9, 36.5, 4.9, 9.3, 19.4, 446),
    "Basmati rice": (12.0, 0.6, 7.1, 0.6, 1.3, 78.4, 349),
}
FOODTESTS = {"moisture": ("Moisture", 0, "Dry at 105 °C to constant weight."), "fat": ("Crude fat", 1, "Extract with petroleum ether, evaporate and weigh the fat."),
             "protein": ("Crude protein", 2, "Protein = nitrogen × 6.25."), "ash": ("Total ash", 3, "Burn at 550 °C until white/grey ash."),
             "fiber": ("Crude fibre", 4, "Boil in 1.25% H₂SO₄ then 1.25% NaOH, dry, weigh, ash and weigh again."), "energy": ("Gross energy", 6, "Burn in oxygen; ΔT × heat capacity.")}


@kind("food")
class Food(Kind):
    def test(self):
        return self.m.get("test", "moisture")

    def samples(self):
        return list(FOODS)

    def params(self):
        t = self.test()
        ps = [P("mass", "Sample mass", 0.2, 10, {"moisture": 5, "fat": 3, "protein": 1, "ash": 3, "fiber": 2, "energy": 1}[t], 0.1, "g")]
        if t == "moisture":
            ps.append(P("temp", "Drying temperature", 60, 200, 105, 5, "°C", (100, 110)))
            ps.append(P("time", "Drying time", 5, 240, 120 if self.m["arch"] != "moisture" else 10, 5, "min"))
        elif t == "ash":
            ps.append(P("temp", "Furnace temperature", 300, 1000, 550, 25, "°C", (525, 600)))
            ps.append(P("time", "Ashing time", 30, 600, 300, 30, "min", (180, 600)))
        elif t == "fat":
            ps.append(P("time", "Extraction time", 0.5, 16, 6, 0.5, "h", (4, 16)))
            ps.append(S("dry", "Sample dried first?", ["Yes", "No"], 0, ["Yes"]))
        elif t == "protein":
            ps.append(S("cat", "Catalyst added in digestion (K₂SO₄ + CuSO₄)?", ["Yes", "No"], 0, ["Yes"]))
            ps.append(P("digest", "Digestion time", 15, 240, 90, 15, "min", (60, 180)))
        elif t == "fiber":
            ps.append(S("defat", "Sample defatted first?", ["Yes", "No"], 0, ["Yes"]))
        else:
            ps.append(P("o2", "Oxygen pressure", 5, 35, 30, 1, "atm", (25, 30)))
        return ps

    def steps(self):
        t = self.test()
        specific = {
            "moisture": [ST("Weigh an empty dried dish; add the sample and weigh again.", "load"), ST("Dry at 105 °C (or on the halogen analyser) until constant weight.", "start"),
                         ST("Cool in a desiccator and weigh.", "wait")],
            "fat": [ST("Weigh the dried, ground sample into a thimble.", "load"), ST("Add petroleum ether to the weighed flask and assemble the apparatus.", "set"),
                    ST("Reflux for 6 or more hours (about 5 to 6 siphons per hour).", "start"), ST("Evaporate the solvent and weigh the fat in the flask.", "read")],
            "protein": [ST("Weigh the sample into a digestion tube; add H₂SO₄ and catalyst.", "load"), ST("Digest in the fume hood until the liquid is clear green.", "start"),
                        ST("Distil ammonia into boric acid after adding NaOH.", "set"), ST("Titrate with standard HCl and calculate nitrogen.", "read")],
            "ash": [ST("Weigh the sample in a dried crucible.", "load"), ST("Char on a hot plate in a fume hood, then put in the furnace at 550 °C.", "start"),
                    ST("Cool in a desiccator and weigh the ash.", "wait")],
            "fiber": [ST("Weigh the dried, defatted sample.", "load"), ST("Boil 30 min in 1.25% acid, filter and wash.", "start"), ST("Boil 30 min in 1.25% alkali, filter and wash.", "start"),
                      ST("Dry and weigh, then ash and weigh again.", "read")],
            "energy": [ST("Press about 1 g sample into a pellet and weigh it.", "load"), ST("Fit the fuse wire and fill the bomb with oxygen to 30 atm.", "set"),
                       ST("Put the bomb in the water jacket and fire.", "start"), ST("Record the temperature rise.", "read")],
        }[t]
        return [PPE, power(self.m["name"])] + specific + [ST("Calculate the result on a 100 g basis.", "read"), CLEAN]

    def run(self, s, v, rng):
        t = self.test()
        name, idx, how = FOODTESTS[t]
        comp = FOODS[s]
        true = comp[idx]
        notes = []
        frac = 1.0
        if t == "moisture":
            frac = (1 - math.exp(-v["time"] / (2.5 if self.m["arch"] == "moisture" else 25) * (v["temp"] / 105) ** 2))
            if v["temp"] > 130:
                frac += 0.08
                notes.append("Too hot: sugars and fats also break down and are counted as 'moisture'.")
            ts = np.linspace(0, v["time"], 40)
            curve = true * (1 - np.exp(-ts / (2.5 if self.m["arch"] == "moisture" else 25) * (v["temp"] / 105) ** 2))
            chart = line(pd.DataFrame({"Weight loss (%)": curve}, index=pd.Index(ts, name="Minutes")), "Drying curve")
        elif t == "ash":
            frac = min(1.15, 1 + 0.6 * math.exp(-(v["temp"] - 300) / 80) * math.exp(-v["time"] / 200))
            if v["temp"] < 500:
                notes.append("Below about 525 °C carbon is not fully burned (black ash).")
            if v["temp"] > 650:
                notes.append("Above 600 °C some minerals (like chlorides) evaporate: ash reads low.")
                frac *= 0.9
            chart = None
        elif t == "fat":
            frac = 1 - math.exp(-v["time"] / 2)
            if v["dry"] == "No":
                frac *= 0.75
                notes.append("Water stops the non-polar solvent reaching the fat. Dry the sample first.")
            ts = np.linspace(0, v["time"], 30)
            chart = line(pd.DataFrame({"Fat extracted (%)": true * (1 - np.exp(-ts / 2))}, index=pd.Index(ts, name="Hours")), "Extraction progress")
        elif t == "protein":
            frac = (1 - math.exp(-v["digest"] / 30)) * (1 if v["cat"] == "Yes" else 0.8)
            if v["cat"] == "No":
                notes.append("Without the catalyst, digestion is slow and incomplete.")
            chart = None
        elif t == "fiber":
            frac = 1 + (0.25 if v["defat"] == "No" else 0) * comp[1] / 20
            if v["defat"] == "No":
                notes.append("Fat not removed first adds to the fibre residue.")
            chart = None
        else:
            frac = min(1, v["o2"] / 25)
            if v["o2"] < 20:
                notes.append("Too little oxygen: combustion is incomplete.")
            ts = np.linspace(0, 10, 60)
            dT = comp[6] * v["mass"] / 100 * 4.184 / 10.0 * frac
            curve = 25 + dT * (1 - np.exp(-np.clip(ts - 1, 0, None) / 1.2))
            chart = line(pd.DataFrame({"Water temperature (°C)": curve}, index=pd.Index(ts, name="Minutes")), "Bomb calorimeter temperature")
        val = true * frac * rng.normal(1, 0.01)
        mets = [(name, f"{val:.1f} kcal/100 g" if t == "energy" else f"{val:.2f} g/100 g"), ("Table value", f"{true} {'kcal' if t == 'energy' else 'g'}/100 g")]
        if t == "protein":
            n_pct = val / 6.25
            titre = n_pct * v["mass"] / (0.1 * 14.007) * 10
            mets += [("Nitrogen", f"{n_pct:.2f}%"), ("Titre (0.1 N HCl)", f"{titre:.1f} mL")]
        if t == "moisture":
            mets.append(("Dry matter", f"{100 - val:.1f}%"))
        lvl = "good" if abs(val - true) / max(true, 0.1) < 0.05 and not notes else "warn"
        return result(f"{name} of {s}: {mets[0][1]}", (lvl, "Accurate analysis." if lvl == "good" else "Result differs from the expected value."), mets, chart=chart, notes=notes,
                      explain=how + " Food labels report these values per 100 g.")


TEXTURE = {"Biscuit (crisp)": (35, 0.1, 1), "Apple": (55, 0.4, 0.6), "Paneer": (18, 0.7, 0.4), "Gelatin gel": (6, 0.9, 0.1), "Bread": (8, 0.6, 0.5)}


@kind("texture")
class Texture(Kind):
    def samples(self):
        return list(TEXTURE)

    def params(self):
        return [P("speed", "Probe speed", 0.5, 10, 1, 0.5, "mm/s", (0.5, 2)), P("strain", "Compression", 10, 90, 50, 5, "%", (25, 75)),
                S("size", "Sample cut to standard size?", ["Yes (2 cm cube)", "No"], 0, ["Yes (2 cm cube)"])]

    def run(self, s, v, rng):
        hard, spring, brittle = TEXTURE[s]
        notes = [] if v["size"].startswith("Yes") else ["Different sample sizes give different forces; always cut the same size."]
        t = np.linspace(0, 20, 400)
        f = np.zeros_like(t)
        for k, off in enumerate((0, 10)):
            seg = (t >= off) & (t < off + 6)
            tt = (t[seg] - off) / 6
            peak = hard * v["strain"] / 50 * (1 if k == 0 else spring)
            f[seg] = peak * np.sin(np.pi * tt) + (brittle * rng.normal(0, 4, seg.sum()) if brittle > 0.5 else 0)
        df = pd.DataFrame({"Force (N)": np.clip(f, 0, None)}, index=pd.Index(np.round(t, 2), name="Time (s)"))
        return result(f"Hardness = {hard * v['strain'] / 50:.1f} N", ("good" if not notes else "warn", "Texture profile measured."),
                      [("Hardness (peak 1)", f"{hard * v['strain'] / 50:.1f} N"), ("Springiness", f"{spring:.2f}"), ("Crispness (jaggedness)", "High" if brittle > 0.5 else "Low")],
                      chart=line(df, "Texture profile analysis (two bites)"), notes=notes, explain="Two compressions imitate two bites. The first peak is hardness; the second compared to the first shows springiness and cohesiveness.")


RHEO = {"Honey": (8000, 1.0), "Water": (1.0, 1.0), "Tomato ketchup": (40000, 0.3), "Yoghurt": (6000, 0.4), "Mustard oil": (70, 1.0), "Glycerol": (1400, 1.0)}


@kind("rheo")
class Rheo(Kind):
    def samples(self):
        return list(RHEO)

    def params(self):
        return [P("temp", "Temperature", 5, 80, 25, 1, "°C", (20, 30)), S("spindle", "Spindle / geometry", ["Small (for thick samples)", "Large (for thin samples)"], 0),
                P("rpm", "Speed", 0.5, 100, 20, 0.5, "rpm")]

    def run(self, s, v, rng):
        k, n = RHEO[s]
        k *= math.exp(-0.03 * (v["temp"] - 25)) if s != "Water" else (1 - 0.02 * (v["temp"] - 25))
        rates = np.geomspace(0.5, 100, 25)
        visc = k * rates ** (n - 1)
        here = float(k * v["rpm"] ** (n - 1))
        torque = here * v["rpm"] / (2e3 if v["spindle"].startswith("Small") else 2e2)
        notes = []
        if torque > 100:
            notes.append("Torque above 100%: use a smaller spindle or lower speed.")
        if torque < 10:
            notes.append("Torque below 10% is not accurate: use a larger spindle or higher speed.")
        df = pd.DataFrame({"Viscosity (mPa·s)": visc}, index=pd.Index(np.round(rates, 2), name="Speed / shear rate"))
        flow = "Newtonian (viscosity does not change with speed)" if n == 1 else "Shear-thinning (gets thinner when stirred)"
        return result(f"Viscosity = {here:,.0f} mPa·s at {v['rpm']} rpm", ("good" if not notes else "warn", flow),
                      [("Viscosity", f"{here:,.1f} mPa·s (cP)"), ("Torque", f"{min(torque, 120):.0f}%"), ("Flow type", flow)], chart=line(df, "Flow curve"), notes=notes,
                      explain="Water is 1 mPa·s. Ketchup and yoghurt are shear-thinning; that is why ketchup flows after shaking.")


# ---------------- bioprocess ----------------
CULTURES = {"E. coli (recombinant insulin)": (37, 7.0, 0.7, 40, "Insulin (g/L)", 2.0), "Yeast (ethanol)": (30, 5.0, 0.4, 12, "Ethanol (g/L)", 45),
            "CHO cells (monoclonal antibody)": (37, 7.1, 0.035, 15, "Antibody (g/L)", 3.0), "Penicillium (penicillin)": (25, 6.5, 0.12, 30, "Penicillin (g/L)", 25)}


@kind("bioreactor")
class Bioreactor(Kind):
    def samples(self):
        return list(CULTURES)

    def params(self):
        md = self.m.get("mode")
        ps = [P("temp", "Temperature", 15, 45, 37, 0.5, "°C"), P("ph", "pH set point", 4, 9, 7, 0.1, ""),
              P("hours", "Run time", 6, 240, 48, 6, "h")]
        if md in ("stirred", "ferment"):
            ps.insert(2, P("rpm", "Agitation", 50, 1200, 400, 25, "rpm", None, "More stirring gives more oxygen but more shear."))
            ps.insert(3, P("do", "Dissolved oxygen set point", 0, 100, 30, 5, "%", (20, 60)))
        if md == "airlift":
            ps.insert(2, P("air", "Air flow", 0.1, 2, 1, 0.1, "vvm", (0.5, 1.5)))
        if md == "flask":
            ps.insert(2, P("fill", "Broth volume in 250 mL flask", 25, 200, 50, 5, "mL", (25, 60)))
        ps.append(S("feed", "Feeding mode", ["Batch", "Fed-batch (feed glucose)"], 0))
        ps.append(S("ster", "Vessel and medium sterilised?", ["Yes", "No"], 0, ["Yes"]))
        return ps

    def steps(self):
        return [PPE, ST("Calibrate pH (2-point) and dissolved oxygen (0% and 100%) probes.", "calibrate"),
                ST("Fill medium, autoclave the vessel (or sterilise in place).", "load", "Any contamination grows faster than your culture."),
                ST("Connect gas, acid/base, antifoam and feed lines; set temperature, pH, DO and stirring.", "set"),
                ST("Inoculate 5 to 10% seed culture aseptically.", "load"), ST("Run the batch; take samples for OD, sugar and product.", "start"),
                ST("Harvest when product peaks; record all trends.", "read"), ST("Clean in place and autoclave the vessel.", "clean")]

    def run(self, s, v, rng):
        topt, phopt, mu, xmax, pname, pmax = CULTURES[s]
        md = self.m.get("mode")
        notes = []
        f = math.exp(-((v["temp"] - topt) / 5) ** 2) * math.exp(-((v["ph"] - phopt) / 1.0) ** 2)
        o2 = 1.0
        if md in ("stirred", "ferment"):
            o2 = min(1.0, v["rpm"] / 400 * 0.8 + 0.2) * (1 if v["do"] >= 15 else 0.5)
            if "CHO" in s and v["rpm"] > 250:
                notes.append("Animal cells are fragile: high stirring speed (shear) kills them.")
                f *= 0.4
        if md == "airlift":
            o2 = min(1.0, v["air"])
        if md == "flask":
            o2 = min(1.0, 60 / v["fill"])
            if v["fill"] > 80:
                notes.append("An over-full flask has little air: growth becomes oxygen-limited.")
        if md == "packed":
            o2 = 0.6
        cap = xmax * (o2 if "Yeast" not in s else 1) * (1.8 if v["feed"].startswith("Fed") else 1)
        t = np.arange(0, v["hours"] + 0.1, 1.0)
        X = 0.2 + (cap - 0.2) / (1 + np.exp(-mu * f * (t - 8 / max(mu, 0.05) * 0.4) * 1.0))
        if v["ster"] == "No":
            X = X * 0.4
            notes.append("Contamination! A faster-growing microbe took over the unsterile vessel.")
        Sb = np.clip(60 * (1 - (X - 0.2) / max(cap, 0.3)) + (20 if v["feed"].startswith("Fed") else 0) * (t > v["hours"] / 2), 0, None)
        Pr = pmax * f * (X / xmax) * (1.4 if v["feed"].startswith("Fed") else 1) * (0.2 if v["ster"] == "No" else 1)
        DO = np.clip(100 - 90 * (X / max(cap, 0.3)) / max(o2, 0.2), 0, 100)
        if f < 0.5:
            notes.append(f"Best conditions for this culture: about {topt} °C and pH {phopt}.")
        df = pd.DataFrame({"Biomass (g/L)": X, "Sugar (g/L)": Sb, pname: Pr, "DO (%) ÷ 10": DO / 10}, index=pd.Index(t, name="Hours"))
        final = float(Pr[-1])
        lvl = "good" if final > 0.7 * pmax and not notes else "warn" if final > 0.3 * pmax else "bad"
        return result(f"{pname.split(' (')[0]} titre: {final:.2f} {pname.split('(')[1].rstrip(')')}", (lvl, {"good": "Productive run.", "warn": "Run worked but yield is below target.",
                                                                                                        "bad": "Poor run."}[lvl]),
                      [("Final biomass", f"{X[-1]:.1f} g/L"), (pname, f"{final:.2f}"), ("Growth at these conditions", f"{f * 100:.0f}%"), ("Oxygen supply", f"{o2 * 100:.0f}%")],
                      chart=line(df, "Process trends"), notes=notes, explain="Biomass grows while sugar is used up. Fed-batch adds sugar later to keep cells producing longer.")


@kind("dryer")
class Dryer(Kind):
    def samples(self):
        return ["Bacterial culture with skim milk", "Fruit pulp", "Protein solution"] if self.m.get("mode") == "freeze" else ["Skim milk", "Fruit juice", "Probiotic culture"]

    def params(self):
        if self.m.get("mode") == "freeze":
            return [P("freeze", "Pre-freeze temperature", -80, 0, -40, 5, "°C", (-80, -30)), P("vac", "Chamber pressure", 0.01, 2, 0.1, 0.01, "mbar", (0.01, 0.3)),
                    P("hours", "Primary drying time", 4, 72, 24, 2, "h", (16, 72))]
        return [P("inlet", "Inlet air temperature", 100, 240, 180, 5, "°C", (150, 200)), P("feed", "Feed rate", 1, 20, 6, 1, "mL/min", (3, 10))]

    def run(self, s, v, rng):
        notes = []
        if self.m.get("mode") == "freeze":
            ok_freeze = v["freeze"] <= -30
            if not ok_freeze:
                notes.append("Sample not fully frozen: it melts and collapses under vacuum.")
            rate = 0.15 / max(v["vac"], 0.01) ** 0.3
            t = np.linspace(0, v["hours"], 50)
            moist = 90 * np.exp(-rate * t / 2) + 2
            final = float(moist[-1]) + (10 if not ok_freeze else 0)
            if v["vac"] > 0.5:
                notes.append("Pressure too high: ice melts instead of subliming.")
            via = 80 if "Bacterial" in s and ok_freeze else 20 if "Bacterial" in s else None
            mets = [("Final moisture", f"{final:.1f}%"), ("Cake", "Good, porous" if ok_freeze and v["vac"] <= 0.5 else "Collapsed, sticky")]
            if via:
                mets.append(("Cell survival", f"{via}%"))
            df = pd.DataFrame({"Moisture (%)": moist}, index=pd.Index(t, name="Hours"))
            return result(f"Dried to {final:.1f}% moisture", ("good" if final < 5 and not notes else "warn", "Stable dry product." if final < 5 else "Still too moist; dry longer."),
                          mets, chart=line(df, "Drying"), notes=notes, explain="Freeze drying removes ice by sublimation under vacuum, so heat-sensitive products survive.")
        outlet = v["inlet"] - 12 * v["feed"]
        moist = max(1.5, 8 - (outlet - 60) * 0.12)
        yld = max(20, 80 - abs(outlet - 80) * 0.8)
        if outlet < 60:
            notes.append("Outlet below 60 °C: powder stays wet and sticks to the wall.")
        if "Probiotic" in s and v["inlet"] > 170:
            notes.append("High heat kills probiotics. Use lower inlet temperature.")
        return result(f"Powder: {moist:.1f}% moisture, yield {yld:.0f}%", ("good" if not notes else "warn", "Free-flowing powder." if not notes else "Process needs adjustment."),
                      [("Outlet temperature", f"{outlet:.0f} °C"), ("Moisture", f"{moist:.1f}%"), ("Yield", f"{yld:.0f}%")], notes=notes,
                      explain="Outlet temperature controls powder dryness; feed rate cools the air, so they must be balanced.")


LYSE = {"E. coli cells": 1.0, "Yeast cells (tough wall)": 3.0, "Liver tissue": 0.8, "Plant leaf": 2.0}


@kind("lyse")
class Lyse(Kind):
    def samples(self):
        return list(LYSE)

    def params(self):
        a = self.m["arch"]
        if self.m.get("hph"):
            return [P("power", "Pressure", 100, 2000, 1000, 50, "bar", (800, 1500)), P("time", "Passes", 1, 5, 2, 1, "", (1, 3)), S("ice", "Sample cooled on ice?", ["Yes", "No"], 0, ["Yes"])]
        if a == "sonicator":
            return [P("power", "Amplitude", 10, 100, 40, 5, "%", (20, 60)), P("time", "Total sonication (pulses)", 10, 600, 120, 10, "s", (60, 300)),
                    S("ice", "Sample kept on ice with pulses (10 s on / 10 s off)?", ["Yes", "No, continuous at room temp"], 0, ["Yes"])]
        if self.m.get("beads"):
            return [P("power", "Shaking speed", 3, 7, 6, 0.5, "m/s", (5, 6.5)), P("time", "Run time", 10, 120, 40, 10, "s", (20, 60)), S("ice", "Cooled between runs?", ["Yes", "No"], 0, ["Yes"])]
        return [P("power", "Rotor speed", 5000, 30000, 15000, 1000, "rpm", (10000, 25000)), P("time", "Time", 5, 120, 30, 5, "s", (15, 60)),
                S("ice", "Sample on ice?", ["Yes", "No"], 0, ["Yes"])]

    def run(self, s, v, rng):
        tough = LYSE[s]
        a = self.m["arch"]
        if self.m.get("hph"):
            k = v["power"] / 1000 * 1.2
            x = np.arange(0, int(v["time"]) + 1)
            lysis = 100 * (1 - np.exp(-k * x / tough))
            idx = pd.Index(x, name="Pass")
        else:
            scale = {"sonicator": v["power"] / 40 / 60, "homogenizer": v["power"] / 15000 / 20}.get(a, v["power"] / 6 / 20)
            ts = np.linspace(0, v["time"], 40)
            lysis = 100 * (1 - np.exp(-scale * ts / tough))
            idx = pd.Index(ts, name="Seconds")
        final = float(lysis[-1])
        heat = (v["time"] if not self.m.get("hph") else v["time"] * 20) * (v["power"] / (40 if a == "sonicator" else 1000 if self.m.get("hph") else 15000 if a == "homogenizer" else 6)) * 0.08
        temp = 4 + heat * (0.25 if v["ice"].startswith("Yes") else 1.0)
        act = 100 * math.exp(-max(0, temp - 30) / 10)
        notes = []
        if temp > 30:
            notes.append(f"Sample heated to about {temp:.0f} °C: proteins denature and lose activity.")
        if "Yeast" in s and a == "homogenizer":
            notes.append("Rotor-stator homogenizers break tissue but not yeast walls well; use bead beating or high pressure.")
            final *= 0.4
        if a == "sonicator" and v["power"] > 80:
            notes.append("Very high amplitude makes foam and free radicals that damage proteins.")
        df = pd.DataFrame({"Cells broken (%)": lysis}, index=idx)
        lvl = "good" if final > 85 and not notes else "warn" if final > 50 else "bad"
        return result(f"{final:.0f}% of cells broken", (lvl, {"good": "Efficient lysis with active protein.", "warn": "Partial or damaging lysis.", "bad": "Poor lysis."}[lvl]),
                      [("Lysis", f"{final:.0f}%"), ("Sample temperature", f"{temp:.0f} °C"), ("Enzyme activity kept", f"{act:.0f}%")], chart=line(df, "Cell disruption"), notes=notes,
                      explain="Break cells fully, but keep them cold: heat from the process destroys enzymes.")


# ---------------- glassware ----------------
@kind("glass")
class Glass(Kind):
    TASKS = {
        "heat": ("Heating 5 mL solution in a test tube", [S("fill", "How full?", ["About 1/3", "Full to the top"], 0, ["About 1/3"]),
                                                          S("point", "Mouth pointed", ["Away from everyone", "Toward your partner"], 0, ["Away from everyone"]),
                                                          S("hold", "Held with", ["Test tube holder, shaking gently", "Bare hand"], 0, ["Test tube holder, shaking gently"])]),
        "organise": ("Arranging samples for an experiment", [S("label", "Tubes labelled and placed in order?", ["Yes", "No"], 0, ["Yes"])]),
        "pour": ("Pouring agar plates", [S("temp", "Agar temperature when poured", ["About 50 °C (hand-warm)", "Boiling hot", "Already set"], 0, ["About 50 °C (hand-warm)"]),
                                         S("lid", "Lid lifted only slightly near a flame / in LAF?", ["Yes", "No, lid fully off"], 0, ["Yes"]),
                                         P("vol", "Agar volume", 5, 40, 20, 1, "mL", (15, 25))]),
        "filter": ("Gravity filtration of a precipitate", [S("paper", "Filter paper", ["Folded in a cone, wetted to stick", "Flat paper"], 0, ["Folded in a cone, wetted to stick"]),
                                                          S("level", "Liquid level kept", ["Below the paper edge", "Over the paper edge"], 0, ["Below the paper edge"])]),
        "extract": ("Extracting iodine from water into hexane", [S("vent", "Vented while shaking?", ["Yes, often", "No"], 0, ["Yes, often"]),
                                                                S("stopper", "Stopper removed before draining?", ["Yes", "No"], 0, ["Yes"])]),
        "store": ("Storing a light-sensitive silver nitrate solution", [S("type", "Bottle", ["Amber glass, labelled", "Clear glass, no label"], 0, ["Amber glass, labelled"])]),
        "evaporate": ("Evaporating salt solution to get crystals", [S("heat", "Heating", ["Gentle, over a water bath", "Strong direct flame"], 0, ["Gentle, over a water bath"])]),
        "stir": ("Dissolving sugar with a glass rod", [S("how", "How you stir", ["Gently, without hitting the walls", "Hard, tapping the beaker"], 0, ["Gently, without hitting the walls"])]),
        "read": ("Filling a cuvette for absorbance", [S("hold", "Hold it by", ["Frosted sides", "Clear sides"], 0, ["Frosted sides"]),
                                                       S("fill", "Fill level", ["About 3/4", "Overflowing"], 0, ["About 3/4"]), S("bub", "Bubbles", ["None", "Some bubbles"], 0, ["None"])]),
        "spin": ("Preparing tubes for the centrifuge", [S("cap", "Caps closed tightly?", ["Yes", "No"], 0, ["Yes"]), S("bal", "Balanced pair?", ["Yes", "No"], 0, ["Yes"])]),
        "freeze": ("Freezing cells for storage", [S("fill", "Fill volume", ["1.0 to 1.8 mL", "Full 2 mL"], 0, ["1.0 to 1.8 mL"]),
                                                  S("rate", "Cooling", ["Slow, −1 °C/min in a freezing container", "Straight into liquid nitrogen"], 0, ["Slow, −1 °C/min in a freezing container"])]),
        "smear": ("Making a bacterial smear", [S("thin", "Smear thickness", ["Thin, even film", "Thick blob"], 0, ["Thin, even film"]),
                                               S("fix", "Heat-fixed by passing 2 to 3 times through the flame?", ["Yes", "No"], 0, ["Yes"])]),
        "mount": ("Making a wet mount", [S("angle", "Coverslip lowered", ["At 45° from one edge", "Dropped flat"], 0, ["At 45° from one edge"])]),
        "transfer": ("Transferring 2 g of a chemical", [S("clean", "Spatula", ["Clean and dry", "Used for another chemical"], 0, ["Clean and dry"]),
                                                       S("back", "Extra chemical", ["Thrown in waste", "Put back in the stock bottle"], 0, ["Thrown in waste"])]),
        "stab": ("Making a stab culture", [S("flame", "Needle flamed red hot and cooled?", ["Yes", "No"], 0, ["Yes"]), S("depth", "Stab", ["Straight down 2/3 deep and out the same line", "Zigzag"], 0,
                                                                                                                    ["Straight down 2/3 deep and out the same line"])]),
    }

    def task(self):
        return self.m.get("task", "measure")

    def samples(self):
        if self.task() == "measure":
            return ["Distilled water", "Coloured (KMnO₄) solution", "0.1 M NaOH titrating 25 mL HCl"] if self.m.get("titrate") else ["Distilled water", "Coloured (KMnO₄) solution"]
        return [self.TASKS[self.task()][0]]

    def params(self):
        if self.task() != "measure":
            return self.TASKS[self.task()][1]
        vol = self.m.get("vol", 10)
        ps = [P("target", "Volume to measure", round(vol * 0.1, 3), vol, vol if self.m["arch"] in ("volumetric", "pipette") else round(vol / 2, 3),
                round(vol / 100, 3) if vol >= 1 else 0.001, "mL" if vol >= 1 else "mL (×1000 = µL)"),
               S("eye", "Eye position when reading", ["At the same level as the mark", "Above the mark", "Below the mark"], 0, ["At the same level as the mark"]),
               S("men", "Read at", ["Bottom of the meniscus", "Top of the meniscus"], 0, ["Bottom of the meniscus"])]
        if self.m["arch"] == "micropipette":
            ps = [P("target", "Volume set", 2, 200, 50, 1, "µL"), S("stop", "Plunger use", ["First stop to aspirate, second stop to dispense", "Second stop to aspirate"], 0,
                                                                     ["First stop to aspirate, second stop to dispense"]),
                  S("angle", "Pipette angle", ["Vertical", "Tilted 45°"], 0, ["Vertical"]), S("tip", "New tip used?", ["Yes", "No, reused"], 0, ["Yes"])]
        return ps

    def steps(self):
        if self.task() != "measure":
            return [PPE, ST("Check the glassware is clean and not cracked.", "load"), ST("Set up as the procedure says.", "set"), ST("Carry out the task carefully.", "start"),
                    ST("Check your result.", "read"), ST("Wash, rinse with distilled water and dry; put broken glass in the glass bin.", "clean")]
        if self.m["arch"] == "micropipette":
            return [PPE, ST("Pick the right pipette (P20, P200, P1000) and set the volume.", "set"), ST("Fit a new tip firmly.", "load"),
                    ST("Press to the first stop, dip the tip 2 to 3 mm and release slowly.", "start", "Going to the second stop takes up too much."),
                    ST("Dispense to the first stop, then the second stop to blow out.", "read"), ST("Eject the tip in the waste.", "clean")]
        return [PPE, ST("Rinse the glassware with a little of the liquid to be measured.", "load"), ST("Fill to just above the mark.", "load"),
                ST("Bring your eye level with the mark.", "set", "Looking from above or below causes parallax error."),
                ST("Adjust until the bottom of the meniscus sits on the mark.", "start"), ST("Deliver or record the volume.", "read"), CLEAN]

    def run(self, s, v, rng):
        t = self.task()
        if t != "measure":
            params = self.TASKS[t][1]
            wrong = [p for p in params if p["type"] == "select" and v.get(p["key"]) not in p["good"]]
            ok = not wrong
            msgs = {"fill": "Overfilled glass spills or boils over.", "point": "Hot liquid can shoot out of the mouth of the tube.", "hold": "Hot glass burns.",
                    "temp": "Boiling agar makes condensation; set agar cannot be poured.", "lid": "An open lid lets contaminants fall in.",
                    "paper": "Flat paper leaks around the edge.", "level": "Liquid flows past the paper without filtering.", "vent": "Pressure builds up and the stopper can fly out.",
                    "stopper": "Without air coming in, the liquid will not drain.", "type": "Light breaks down silver nitrate; unlabelled bottles are dangerous.",
                    "heat": "Strong heat makes the salt spit and crack the glass.", "how": "Hitting the beaker can crack it.", "hold_read": "Fingerprints on the clear sides absorb light.",
                    "bub": "Bubbles scatter light.", "cap": "Open caps leak and make aerosols.", "bal": "Unbalanced tubes shake the centrifuge.",
                    "rate": "Fast freezing forms ice crystals that burst cells.", "thin": "Thick smears do not stain well.", "fix": "Unfixed cells wash off.",
                    "angle": "Dropping the coverslip traps air bubbles.", "clean": "A dirty spatula contaminates the chemical.", "back": "Returning chemicals contaminates the stock.",
                    "flame": "An unflamed needle can carry contaminants.", "depth": "Zigzag stabs break the agar."}
            notes = [msgs.get(f"{p['key']}_{t}", msgs.get(p["key"], p["label"])) for p in wrong]
            if t == "pour" and ok and not (15 <= v.get("vol", 20) <= 25):
                notes.append("Use 15 to 25 mL per 90 mm plate.")
            return result("Done correctly ✅" if ok else "Technique error ❌", ("good", "Good technique!") if ok else ("bad", "Fix the technique and try again."),
                          [("Technique score", f"{100 * (len(params) - len(wrong)) // max(1, len(params))}%")], notes=notes,
                          explain=self.m["principle"])
        if self.m["arch"] == "micropipette":
            tgt = v["target"]
            err = 0.01
            notes = []
            if v["stop"].startswith("Second"):
                err += 0.12
                notes.append("Aspirating to the second stop takes too much liquid.")
            if v["angle"].startswith("Tilted"):
                err += 0.03
                notes.append("Hold the pipette vertical when taking up liquid.")
            if v["tip"].startswith("No"):
                notes.append("Reused tips carry over sample (contamination).")
            real = tgt * (1 + err) + rng.normal(0, tgt * 0.005)
            return result(f"Delivered {real:.1f} µL (set {tgt:.0f} µL)", ("good" if not notes else "warn", "Accurate pipetting." if not notes else "Technique error."),
                          [("Delivered", f"{real:.1f} µL"), ("Error", f"{(real - tgt) / tgt * 100:+.1f}%"), ("Allowed", "±1%")], notes=notes,
                          explain="Check a micropipette by weighing water: 1 µL of water weighs 1 mg.")
        if self.m.get("titrate") and "NaOH" in s:
            ml = np.linspace(0, 50, 201)
            ca, va, cb = 0.1, 25, 0.1
            ph = []
            for vb in ml:
                na, nb = ca * va, cb * vb
                tot = (va + vb) / 1000
                if nb < na - 1e-9:
                    ph.append(-math.log10((na - nb) / 1000 / tot))
                elif nb > na + 1e-9:
                    ph.append(14 + math.log10((nb - na) / 1000 / tot))
                else:
                    ph.append(7.0)
            par = {"At the same level as the mark": 0, "Above the mark": -0.15, "Below the mark": 0.15}[v["eye"]]
            ep = 25.0 + par + rng.normal(0, 0.03)
            conc = cb * ep / va
            df = pd.DataFrame({"pH": ph}, index=pd.Index(ml, name="NaOH added (mL)"))
            notes = [] if par == 0 else ["Parallax error: read the burette with your eye level with the meniscus."]
            return result(f"End point at {ep:.2f} mL", ("good" if not notes else "warn", f"HCl concentration = {conc:.4f} M"),
                          [("Titre", f"{ep:.2f} mL"), ("HCl concentration", f"{conc:.4f} M"), ("True value", "0.1000 M"), ("Indicator", "Phenolphthalein turns pink at pH 8.2")],
                          chart=line(df, "Titration curve"), notes=notes, explain="M₁V₁ = M₂V₂ at the equivalence point. The steep jump in pH marks the end point.")
        tgt = v["target"]
        acc = self.m.get("acc", 0.01)
        par = {"At the same level as the mark": 0, "Above the mark": -1, "Below the mark": 1}[v["eye"]] * max(acc * 3, 0.004) * tgt
        top = (0.004 * tgt if v["men"].startswith("Top") else 0) * (0 if "Coloured" in s else 1)
        real = tgt + par + top + rng.normal(0, acc * tgt / 3)
        notes = []
        if par:
            notes.append("Parallax error: always read with your eye level with the mark.")
        if top:
            notes.append("For clear liquids, read the bottom of the meniscus.")
        if "Coloured" in s and v["men"].startswith("Bottom"):
            notes.append("Dark coloured solutions are read at the top of the meniscus because the bottom cannot be seen.")
        err = (real - tgt) / tgt * 100
        return result(f"Measured {real:.3f} mL", ("good" if abs(err) <= acc * 100 * 1.2 and not notes else "warn", "Within the tolerance of this glassware." if abs(err) <= acc * 120 else "Outside tolerance."),
                      [("True volume", f"{real:.3f} mL"), ("Error", f"{err:+.2f}%"), ("Tolerance of this glassware", f"±{acc * 100:g}%")], notes=notes,
                      explain=f"{self.m['name']}: {self.m['principle']} Volumetric flasks and pipettes are most accurate; beakers are only approximate.")


# ---------------- medical ----------------
@kind("ecg")
class ECG(Kind):
    RH = {"Normal sinus rhythm": (72, False, 0.16, 0.08), "Sinus tachycardia (fever, anxiety)": (125, False, 0.14, 0.08),
          "Sinus bradycardia (athlete)": (48, False, 0.18, 0.08), "Atrial fibrillation": (110, True, 0.0, 0.08), "ST elevation (heart attack)": (88, False, 0.16, 0.09)}

    def samples(self):
        return list(self.RH)

    def params(self):
        return [S("leads", "Limb leads", ["Correct (RA red, LA yellow, LL green, RL black)", "RA and LA swapped"], 0, ["Correct (RA red, LA yellow, LL green, RL black)"]),
                S("speed", "Paper speed", ["25 mm/s", "50 mm/s"], 0, ["25 mm/s"]), S("still", "Patient lying still and relaxed?", ["Yes", "No, moving / shivering"], 0, ["Yes"])]

    def run(self, s, v, rng):
        hr, irregular, pr, qrs = self.RH[s]
        t = np.linspace(0, 6, 1500)
        y = np.zeros_like(t)
        beats = []
        x = 0.2
        while x < 6:
            beats.append(x)
            x += 60 / hr * (rng.uniform(0.6, 1.4) if irregular else 1)
        inv = -1 if v["leads"].startswith("RA and LA") else 1
        for b in beats:
            if not irregular:
                y += 0.15 * np.exp(-((t - b + pr) / 0.03) ** 2)
            y += inv * (1.2 * np.exp(-((t - b) / 0.012) ** 2) - 0.25 * np.exp(-((t - b - 0.03) / 0.012) ** 2))
            y += 0.3 * np.exp(-((t - b - 0.3) / 0.06) ** 2) + (0.35 * ((t > b + 0.05) & (t < b + 0.25)) if "ST" in s else 0)
        if irregular:
            y += 0.04 * np.sin(t * 2 * math.pi * 6.5)
        if v["still"].startswith("No"):
            y += rng.normal(0, 0.12, len(t)) + 0.2 * np.sin(t * 1.2)
        notes = []
        if inv < 0:
            notes.append("Arm leads swapped: lead I is upside down. Recheck electrode positions.")
        if v["still"].startswith("No"):
            notes.append("Movement causes a noisy wandering baseline.")
        df = pd.DataFrame({"Lead II (mV)": y}, index=pd.Index(np.round(t, 3), name="Seconds"))
        return result(f"Heart rate {hr} bpm: {s}", ("good" if not notes and "Normal" in s else "warn", s),
                      [("Heart rate", f"{hr} bpm"), ("Rhythm", "Irregularly irregular" if irregular else "Regular"), ("PR interval", f"{pr:.2f} s" if pr else "No P waves"),
                       ("QRS width", f"{qrs:.2f} s")], chart=line(df, "ECG strip"), notes=notes,
                      explain="Heart rate = 300 ÷ number of large squares between R waves (at 25 mm/s). Normal: 60 to 100 bpm.")


@kind("xray")
class XRay(Kind):
    BODY = {"Chest PA view": (110, 3), "Hand (suspected fracture)": (55, 2), "Knee": (65, 6), "Dental (bitewing)": (65, 0.4)}

    def samples(self):
        return list(self.BODY)

    def params(self):
        return [P("kv", "Tube voltage", 40, 150, 110, 1, "kV"), P("mas", "Tube current × time", 0.2, 20, 3, 0.1, "mAs"),
                S("lead", "Lead apron / thyroid shield used?", ["Yes", "No"], 0, ["Yes"]), S("still", "Patient told to hold still (and breathe in for chest)?", ["Yes", "No"], 0, ["Yes"])]

    def run(self, s, v, rng):
        kv0, mas0 = self.BODY[s]
        expo = (v["kv"] / kv0) ** 4 * v["mas"] / mas0
        dose = 0.02 * (v["kv"] / 70) ** 2 * v["mas"] * (1 if v["lead"] == "Yes" else 1.3)
        notes = []
        if expo < 0.5:
            q = "Under-exposed: grainy, too white."
        elif expo > 2:
            q = "Over-exposed: too dark, details lost."
        else:
            q = "Good exposure."
        contrast = "High contrast (good for bones)" if v["kv"] < 80 else "Low contrast (good for chest)"
        if v["lead"] == "No":
            notes.append("Always shield the thyroid and gonads when possible (ALARA: as low as reasonably achievable).")
        if v["still"] == "No":
            notes.append("Movement blurs the image.")
        return result(q, ("good" if 0.5 <= expo <= 2 and not notes else "warn", q),
                      [("Exposure index", f"{expo:.2f} (target 1.0)"), ("Contrast", contrast), ("Patient dose", f"{dose:.3f} mSv")], notes=notes,
                      explain="kV controls penetration and contrast; mAs controls how many X-rays (brightness). Use the lowest dose that gives a diagnostic image.")
