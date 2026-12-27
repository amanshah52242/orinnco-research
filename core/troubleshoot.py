"""🛠️ Troubleshooting practice: a machine gives a bad result, the student finds the cause and the fix.
Real-lab fault finding for 5 common machines: PCR, HPLC, UV-Vis spectrophotometer, centrifuge and microscope."""
import json
import random

import streamlit as st

GROUPS = {
    "pcr": ("pcr-machine-thermal-cycler", "real-time-pcr-machine-qpcr", "digital-pcr-machine"),
    "hplc": ("hplc-system", "uhplc-system", "preparative-hplc"),
    "uvvis": ("uv-visible-spectrophotometer",),
    "centrifuge": ("laboratory-centrifuge", "bench-top-centrifuge", "refrigerated-centrifuge", "microcentrifuge",
                   "high-speed-centrifuge", "clinical-centrifuge", "hematocrit-centrifuge", "cytocentrifuge"),
    "microscope": ("compound-microscope",),
}

# Each case: what the student sees, the cause (first option is right; options are shuffled), the fix, and why.
CASES = {
    "pcr": [
        {"title": "No band at all",
         "seen": ["Gel after PCR: the DNA ladder is sharp and clear.",
                  "Your sample lanes are empty, and the positive control lane is empty too.",
                  "The run file shows the machine completed all 30 cycles."],
         "cause": ["Taq polymerase or the primers were left out of the master mix",
                   "The gel was run for too long",
                   "The ladder was loaded in the wrong well",
                   "The UV transilluminator was too bright"],
         "fix": ["Make a fresh master mix with a tick list (buffer, dNTPs, primers, Taq, water) and run it again with positive and negative controls",
                 "Put the same tubes back in the machine and run 10 more cycles so the faint product becomes strong enough to see",
                 "Stain the gel for longer with more dye and take the photo again with a longer exposure on the transilluminator",
                 "Load twice as much of the same PCR product"],
         "why": "The ladder works, so the gel is fine. The positive control also failed, so the problem is common to every tube: the master mix. "
                "Without Taq nothing is copied, and without primers there is no start point. A tick list while pipetting prevents this."},
        {"title": "No band, annealing too high",
         "seen": ["Primer melting temperature (Tm): about 58 °C.",
                  "Program: 95 °C denature, 68 °C anneal, 72 °C extend, 30 cycles.",
                  "Gel: ladder fine, no band in any sample, positive control (run on another day at 55 °C) worked."],
         "cause": ["The annealing temperature is far above the primer Tm, so the primers cannot bind the template",
                   "The extension temperature should be 95 °C",
                   "30 cycles is too few to see any band",
                   "The denaturation step should be 37 °C"],
         "fix": ["Lower annealing to about 3-5 °C below the Tm (about 53-55 °C), or run a gradient PCR to find the best temperature",
                 "Raise annealing to about 75 °C so that the primers bind more tightly and give a stronger band",
                 "Remove the denaturation step",
                 "Keep 68 °C but add three times more template DNA and twice the primers to every tube"],
         "why": "Primers only stick to the template when the annealing temperature is a little below their Tm. At 68 °C with a 58 °C Tm "
                "they stay single, so nothing is copied."},
        {"title": "Many extra bands and a smear",
         "seen": ["Gel: the expected 500 bp band is there, but there are also several extra bands and a smear.",
                  "Annealing temperature used: 45 °C. Primer Tm: about 60 °C. 40 cycles."],
         "cause": ["Annealing is too low (and cycles too many), so primers also bind to wrong places",
                   "Taq polymerase was missing",
                   "The ladder is degraded",
                   "The gel percentage was too high"],
         "fix": ["Raise annealing towards 55-57 °C and use about 30 cycles",
                 "Lower annealing to about 37 °C so the primers bind faster, and add 10 more cycles",
                 "Add more primers",
                 "Leave the finished tubes at room temperature overnight so the extra bands break down before the gel"],
         "why": "Low annealing lets primers bind to partly matching sites, giving extra products. Too many cycles add a smear. "
                "A higher annealing temperature makes binding specific."},
    ],
    "hplc": [
        {"title": "Baseline keeps drifting",
         "seen": ["You switched the mobile phase and injected 5 minutes later.",
                  "The baseline climbs slowly for the whole run, and peak areas change from one injection to the next.",
                  "The pressure is steady."],
         "cause": ["The column was not equilibrated with the new mobile phase",
                   "The sample is too dilute",
                   "The detector lamp is brand new",
                   "The injection volume is too small"],
         "fix": ["Pump the new mobile phase through the column (about 10-20 column volumes) until the baseline is flat, keep the column oven at a fixed temperature, then inject",
                 "Inject straight away and draw a straight baseline under each peak by hand to remove the drift afterwards",
                 "Switch off the column oven",
                 "Raise the flow rate to the pressure limit so the run is shorter and the drift has less time to build up"],
         "why": "After a solvent change the column and detector need time to reach a steady state. Injecting too early gives a drifting "
                "baseline and results that cannot be repeated."},
        {"title": "Peaks in a blank injection",
         "seen": ["You injected only the mobile phase (a blank).",
                  "Two small 'ghost' peaks appear at the same times in every blank.",
                  "The solvent bottle was topped up last week with water from a wash bottle."],
         "cause": ["Contaminated mobile phase or carry-over from the last sample",
                   "The column oven is too hot",
                   "The detector wavelength is correct",
                   "The pump is degassed"],
         "fix": ["Make fresh mobile phase with HPLC-grade solvents and water, filter it, clean the injector needle and run blanks until they are clean",
                 "Ignore them, because small ghost peaks appear in every HPLC and do not affect the sample results",
                 "Add the ghost peak areas to your sample peaks so the total area is complete and matches the standard",
                 "Inject the blank faster"],
         "why": "A blank should give a flat line. Peaks in it come from the solvent or from the last injection, and they will add "
                "error to every sample until they are removed."},
        {"title": "Noisy baseline, pressure jumps",
         "seen": ["The pressure jumps up and down by a lot.",
                  "Sharp spikes appear on the baseline.",
                  "The mobile phase was mixed but not degassed."],
         "cause": ["Air bubbles in the pump or detector because the mobile phase was not degassed",
                   "The column is too long",
                   "The sample is too concentrated",
                   "The wavelength is set to 254 nm"],
         "fix": ["Degas the mobile phase (sonicate, vacuum or helium), purge the pump to push the air out, then equilibrate again",
                 "Tap the column gently with a spanner while the pump runs so the trapped air can move out of the packing",
                 "Raise the flow rate to the maximum for a few minutes to push the bubbles through the column and detector",
                 "Switch off the detector"],
         "why": "Dissolved air comes out as bubbles in the pump heads and the flow cell. Bubbles make the flow uneven (pressure jumps) "
                "and scatter light in the detector (spikes)."},
    ],
    "uvvis": [
        {"title": "Negative absorbance",
         "seen": ["Your sample reads -0.150 absorbance at 595 nm.",
                  "You set zero with distilled water, but your sample is dissolved in a coloured buffer.",
                  "The sample cuvette is a different cuvette from the one used for zero."],
         "cause": ["The blank was not the same solution (and cuvette) as the sample, so zero was set on the wrong liquid",
                   "The sample has too much protein",
                   "The lamp is too bright",
                   "Negative absorbance means the sample is very pure"],
         "fix": ["Zero again with a blank of the same buffer in the same (or a matched) cuvette, then read the sample",
                 "Report the reading as +0.150, because absorbance cannot be negative and the sign is only a display error",
                 "Keep turning the cuvette in the holder until the number becomes positive, then write that reading down",
                 "Read at a random other wavelength"],
         "why": "Absorbance is always measured against the blank. If the blank absorbs more than the sample, the sample looks negative. "
                "The blank must contain everything except the substance you measure."},
        {"title": "Reading changes when you turn the cuvette",
         "seen": ["The same cuvette gives 0.42, then 0.61 after you turn it 90°.",
                  "There are fingerprints on the cuvette.",
                  "The cuvette has two clear sides and two frosted sides."],
         "cause": ["The light beam passes through a frosted or dirty side",
                   "The sample is evaporating very fast",
                   "The instrument is set to % transmittance",
                   "The wavelength is too long"],
         "fix": ["Hold the cuvette by the frosted sides, wipe the clear sides with lens tissue and put it in with the clear sides in the light path",
                 "Use the higher of the two readings, because the lower one means part of the light missed the sample",
                 "Take both readings and report their average, so the error from turning the cuvette cancels out",
                 "Fill the cuvette to the top so it overflows"],
         "why": "Frosted sides and fingerprints scatter light, which looks like extra absorbance. The beam must go through the clean, "
                "clear sides every time."},
        {"title": "Very high background at 260 nm",
         "seen": ["You measure DNA at 260 nm.",
                  "Even the blank reads very high, and the readings are unstable.",
                  "You used a plastic cuvette from the visible-range box."],
         "cause": ["Ordinary plastic and glass absorb UV light below about 300-340 nm",
                   "DNA does not absorb at 260 nm",
                   "The blank was water",
                   "The lid of the instrument was closed"],
         "fix": ["Use a quartz (or UV-grade) cuvette for 260 nm and blank in the same cuvette",
                 "Measure the DNA at 600 nm instead, where plastic cuvettes are clear and the blank reads close to zero",
                 "Use a thicker plastic cuvette with a longer light path so more of the DNA absorbance is measured",
                 "Shake the cuvette before reading"],
         "why": "Normal plastic and glass block UV light, so little light reaches the detector even for the blank. Quartz lets UV through."},
    ],
    "centrifuge": [
        {"title": "Strong vibration, the machine stops",
         "seen": ["As the speed rises, the centrifuge shakes and gets loud.",
                  "It stops itself with an 'imbalance' message.",
                  "You loaded 3 tubes: two with 10 mL and one with 5 mL, placed next to each other."],
         "cause": ["The rotor is not balanced: unequal volumes and tubes not opposite each other",
                   "The lid was locked",
                   "The speed was set in rpm",
                   "The tubes had caps on"],
         "fix": ["Wait until the rotor stops fully, then place tubes of equal mass opposite each other; add a balance tube with water if needed",
                 "Hold the lid down firmly with one hand and start the run again so the vibration is reduced",
                 "Keep the same tubes in place but run at the same speed for less time, so the shaking does not last long",
                 "Open the lid while it slows down to check"],
         "why": "An unbalanced rotor pulls to one side at high speed. This damages the motor and can break the rotor. Opposite tubes "
                "must have the same mass."},
        {"title": "The lid will not open",
         "seen": ["The run timer reached zero.",
                  "The rotor is still turning slowly, and the lid will not open.",
                  "A classmate suggests pulling the lid hard or switching off at the wall."],
         "cause": ["The lid lock keeps the lid closed until the rotor has stopped: this is a safety feature",
                   "The lid is broken and must be forced",
                   "The machine has no power",
                   "The tubes are stuck"],
         "fix": ["Wait until the rotor stops completely and the lid unlocks by itself; never force the lid or open it while anything is turning",
                 "Pull the lid up hard with both hands, because the timer has finished and the run is already over",
                 "Switch off at the wall so the lock releases, then open the lid while the rotor is still slowing down",
                 "Hit the stop button again and again"],
         "why": "A spinning rotor holds a lot of energy. The lid lock protects your hands and face. Forcing it is a serious safety mistake."},
    ],
    "microscope": [
        {"title": "Blurry at 100x",
         "seen": ["The smear was sharp at 40x.",
                  "After turning to the 100x lens, the image is blurry and dim, even with the fine knob.",
                  "There is no oil on the slide."],
         "cause": ["The 100x lens is an oil-immersion lens and was used without immersion oil",
                   "The slide is too thin",
                   "The lamp is too bright",
                   "100x lenses never give sharp images"],
         "fix": ["Turn the lens aside, put one drop of immersion oil on the slide, turn 100x into the oil and focus with the fine knob only",
                 "Keep the 100x lens in place and turn the coarse knob slowly up and down until the image becomes sharp",
                 "Put a drop of water on the slide instead of oil, then turn the 100x lens into it and focus again",
                 "Press the lens onto the cover slip"],
         "why": "Oil has nearly the same refractive index as glass, so light from the specimen enters the 100x lens instead of bending "
                "away. Without oil the image is dim and blurred."},
        {"title": "Cannot focus at high power",
         "seen": ["At 4x and 10x you see something, but at 40x and 100x you can never get the cells sharp.",
                  "The cover slip is underneath the slide, facing the stage."],
         "cause": ["The slide is upside down, so the specimen is too far from the high-power lens",
                   "The eyepiece is dirty",
                   "The condenser is too high",
                   "The stage clips are loose"],
         "fix": ["Take the slide out and put it back with the cover slip facing up, then focus again from low power",
                 "Keep the slide as it is and turn the coarse knob at 100x until the lens touches the glass, then go back",
                 "Put a drop of immersion oil under the slide, between the glass and the stage, and focus again at 40x",
                 "Switch to a brighter lamp"],
         "why": "High-power lenses have a very short working distance. With the slide upside down the specimen is a whole slide "
                "thickness away, too far to focus, and the lens may crash into the glass."},
    ],
}


def group_of(mid):
    return next((g for g, ids in GROUPS.items() if mid in ids), None)


def has_cases(mid):
    return group_of(mid) is not None


def render(m):
    """The 🛠️ Troubleshoot tab for one machine."""
    g = group_of(m["id"])
    cases = CASES.get(g) or []
    st.markdown(f"#### 🛠️ Troubleshoot: {m['name']}")
    st.caption("A real-lab problem: read what happened, choose the most likely cause, then choose what you will do.")
    k = f"trbl_{m['id']}"
    i = st.session_state.get(f"{k}_i", 0) % len(cases)
    c = cases[i]
    rng = random.Random(f"{m['id']}-{i}")
    cause, fix = c["cause"][:], c["fix"][:]
    rng.shuffle(cause)
    rng.shuffle(fix)
    st.markdown(f"**Case {i + 1} of {len(cases)}: {c['title']}**")
    st.markdown("\n".join(f"- {x}" for x in c["seen"]))
    with st.form(f"{k}_form_{i}"):
        pc = st.radio("1 · What is the most likely cause?", cause, index=None, key=f"{k}_c_{i}")
        pf = st.radio("2 · What will you do?", fix, index=None, key=f"{k}_f_{i}")
        go = st.form_submit_button("✅ Check", type="primary")
    if go:
        if pc is None or pf is None:
            st.warning("Answer both questions first.")
        else:
            ok_c, ok_f = pc == c["cause"][0], pf == c["fix"][0]
            st.session_state[f"{k}_done_{i}"] = (ok_c, ok_f)
            try:
                from core.college import log_activity
                log_activity("troubleshoot", m["id"], json.dumps({"case": i, "s": 50 * ok_c + 50 * ok_f}))
            except Exception:
                pass
    done = st.session_state.get(f"{k}_done_{i}")
    if done:
        ok_c, ok_f = done
        (st.success if ok_c and ok_f else st.warning)(
            ("✅ Cause: right. " if ok_c else f"❌ Cause: it was **{c['cause'][0]}**. ")
            + ("✅ Fix: right." if ok_f else f"❌ Fix: **{c['fix'][0]}**."))
        st.info("**Why:** " + c["why"])
    if len(cases) > 1 and st.button("Next case ▶", key=f"{k}_next"):
        st.session_state[f"{k}_i"] = i + 1
        st.rerun(scope="fragment")
