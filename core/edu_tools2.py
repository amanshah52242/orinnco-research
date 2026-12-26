"""Batch 2 of Education Hub tools: domains that had none, plus extra virtual machines.

All machines are learning SIMULATIONS. EXTRA_TOOLS is merged into each domain's
"Tools & Virtual Lab" tab by core/edu_tools.py.
"""
import html
import io
import math
import wave

import pandas as pd
import streamlit as st


def _svg(markup):
    st.markdown(" ".join(markup.split()), unsafe_allow_html=True)


# =====================================================================
# Extra virtual machines
# =====================================================================
def ecg_monitor(k):
    st.markdown("A **virtual ECG monitor**. Change the heart rate and rhythm and watch the trace.")
    c1, c2 = st.columns(2)
    rhythm = c1.selectbox("Rhythm", ["Normal sinus rhythm", "Sinus tachycardia", "Sinus bradycardia", "Atrial fibrillation (irregular)"], key=k + "r")
    default = {"Normal sinus rhythm": 75, "Sinus tachycardia": 130, "Sinus bradycardia": 45, "Atrial fibrillation (irregular)": 110}[rhythm]
    hr = c2.slider("Heart rate (bpm)", 30, 200, default, key=k + "hr_" + rhythm)
    import random
    rnd = random.Random(7)
    fs, secs = 250, 5
    t, beats, x = [], [], 0.0
    while x < secs:
        beats.append(x)
        rr = 60 / hr
        if rhythm.startswith("Atrial"):
            rr *= rnd.uniform(0.6, 1.4)
        x += rr
    ys = []
    for i in range(fs * secs):
        ti = i / fs
        y = 0.0
        for b in beats:
            d = ti - b
            p_wave = 0 if rhythm.startswith("Atrial") else 0.12 * math.exp(-((d - 0.10) / 0.025) ** 2)
            y += p_wave - 0.1 * math.exp(-((d - 0.19) / 0.008) ** 2) + 1.0 * math.exp(-((d - 0.21) / 0.010) ** 2) \
                 - 0.25 * math.exp(-((d - 0.23) / 0.010) ** 2) + 0.3 * math.exp(-((d - 0.45) / 0.05) ** 2)
        if rhythm.startswith("Atrial"):
            y += 0.04 * math.sin(2 * math.pi * 6 * ti + rnd.random())
        t.append(round(ti, 3)); ys.append(y)
    st.line_chart(pd.DataFrame({"Time (s)": t, "mV": ys}), x="Time (s)", y="mV", color="#34d399", height=220)
    status = "Normal (60-100)" if 60 <= hr <= 100 else ("Fast (tachycardia > 100)" if hr > 100 else "Slow (bradycardia < 60)")
    st.metric("Heart rate", f"{hr} bpm", status)
    st.caption("P wave = atria contract · QRS = ventricles contract · T wave = ventricles recover. In AF there are no clear P waves and the beats are irregular.")


def gel_electrophoresis(k):
    st.markdown("**Agarose gel electrophoresis**: DNA is negative, so it runs towards the + electrode. Small fragments move further.")
    samples = st.text_input("Your sample fragment sizes (bp, comma separated)", "500, 1200, 3000", key=k + "s")
    pct = st.select_slider("Agarose %", [0.7, 1.0, 1.5, 2.0], 1.0, key=k + "p")
    run = st.slider("Run time (minutes)", 10, 90, 45, key=k + "t")
    ladder = [10000, 5000, 3000, 2000, 1500, 1000, 700, 500, 300, 100]
    try:
        sizes = [int(float(x)) for x in samples.split(",") if x.strip()]
    except ValueError:
        st.error("Enter numbers separated by commas.")
        return

    def y_of(bp):
        dist = (math.log10(12000) - math.log10(max(bp, 50))) * (run / 45) * (1.6 / (pct + 0.6)) * 110
        return min(40 + dist, 380)

    bands = ""
    for bp in ladder:
        y = y_of(bp)
        if y < 380:
            bands += f"<rect x='40' y='{y}' width='60' height='5' fill='#7dd3fc' opacity='0.85'/><text x='30' y='{y+5}' fill='#94a3b8' font-size='10' text-anchor='end'>{bp}</text>"
    for bp in sizes:
        y = y_of(bp)
        if y < 380:
            bands += f"<rect x='140' y='{y}' width='60' height='6' fill='#f0abfc'/>"
    _svg(f"""<svg viewBox='0 0 260 400' width='260' style='background:#0b1022;border-radius:10px'>
         <rect x='40' y='30' width='60' height='8' fill='#334155'/><rect x='140' y='30' width='60' height='8' fill='#334155'/>
         <text x='70' y='22' fill='#e2e8ff' font-size='11' text-anchor='middle'>Ladder</text>
         <text x='170' y='22' fill='#e2e8ff' font-size='11' text-anchor='middle'>Sample</text>
         <text x='245' y='30' fill='#f87171' font-size='14'>−</text><text x='245' y='392' fill='#4ade80' font-size='14'>+</text>{bands}</svg>""")
    st.caption("Bands that run past the end of the gel are lost: shorten the run time or use a higher % gel for small fragments.")


def micropipette(k):
    st.markdown("Choose the **right micropipette** and set the dial for your volume.")
    vol = st.number_input("Volume to pipette (µL)", 0.1, 5000.0, 150.0, key=k + "v")
    pipettes = [("P2", 0.2, 2), ("P10", 1, 10), ("P20", 2, 20), ("P200", 20, 200), ("P1000", 100, 1000)]
    ok = [p for p in pipettes if p[1] <= vol <= p[2]]
    if not ok:
        st.error("No single pipette covers this volume. Split it into several transfers or use a serological pipette.")
        return
    name, lo, hi = ok[0]
    st.success(f"Use a **{name}** (range {lo}-{hi} µL) and set the dial to **{vol:g} µL**.")
    with st.expander("Correct technique"):
        st.markdown("1. Attach a fresh tip.\n2. Press to the **first stop**, dip the tip a few mm into liquid.\n"
                    "3. Release slowly to draw up.\n4. Dispense by pressing to the first stop, then the **second stop** to blow out.\n"
                    "5. Eject the tip into the waste.")


# =====================================================================
# Chemical engineering
# =====================================================================
def ideal_gas(k):
    st.markdown("**Ideal gas law** PV = nRT. Fill three values and get the fourth.")
    find = st.radio("Find", ["Pressure", "Volume", "Moles", "Temperature"], horizontal=True, key=k + "f")
    R = 8.314
    c = st.columns(3)
    vals = {}
    for i, name in enumerate([n for n in ["Pressure", "Volume", "Moles", "Temperature"] if n != find]):
        unit = {"Pressure": "kPa", "Volume": "L", "Moles": "mol", "Temperature": "K"}[name]
        default = {"Pressure": 101.325, "Volume": 22.4, "Moles": 1.0, "Temperature": 273.15}[name]
        vals[name] = c[i].number_input(f"{name} ({unit})", 0.0001, 1e7, default, key=k + name)
    P, V, n, T = vals.get("Pressure"), vals.get("Volume"), vals.get("Moles"), vals.get("Temperature")
    if find == "Pressure": st.metric("Pressure", f"{n * R * T / V:.3f} kPa")
    elif find == "Volume": st.metric("Volume", f"{n * R * T / P:.3f} L")
    elif find == "Moles": st.metric("Moles", f"{P * V / (R * T):.4f} mol")
    else: st.metric("Temperature", f"{P * V / (n * R):.2f} K")
    st.caption("R = 8.314 kPa·L/(mol·K)")


def reynolds(k):
    st.markdown("**Reynolds number** Re = ρvD/μ tells you if pipe flow is laminar or turbulent.")
    c = st.columns(4)
    rho = c[0].number_input("Density ρ (kg/m³)", 0.1, 20000.0, 1000.0, key=k + "r")
    v = c[1].number_input("Velocity v (m/s)", 0.001, 100.0, 1.0, key=k + "v")
    D = c[2].number_input("Pipe diameter D (m)", 0.001, 10.0, 0.05, key=k + "d")
    mu = c[3].number_input("Viscosity μ (Pa·s)", 0.00001, 10.0, 0.001, format="%.5f", key=k + "m")
    re = rho * v * D / mu
    regime = "Laminar" if re < 2300 else "Transitional" if re < 4000 else "Turbulent"
    st.metric("Reynolds number", f"{re:,.0f}", regime)


def lmtd(k):
    st.markdown("**Heat exchanger LMTD** (counter-current) and duty Q = U·A·LMTD.")
    c = st.columns(4)
    th_in = c[0].number_input("Hot in (°C)", -50.0, 1000.0, 150.0, key=k + "a")
    th_out = c[1].number_input("Hot out (°C)", -50.0, 1000.0, 90.0, key=k + "b")
    tc_in = c[2].number_input("Cold in (°C)", -50.0, 1000.0, 30.0, key=k + "c")
    tc_out = c[3].number_input("Cold out (°C)", -50.0, 1000.0, 70.0, key=k + "d")
    d1, d2 = th_in - tc_out, th_out - tc_in
    if d1 <= 0 or d2 <= 0:
        st.error("Temperature cross: check your values.")
        return
    lm = d1 if abs(d1 - d2) < 1e-9 else (d1 - d2) / math.log(d1 / d2)
    U = st.number_input("U (W/m²·K)", 1.0, 10000.0, 500.0, key=k + "u")
    A = st.number_input("Area A (m²)", 0.01, 10000.0, 10.0, key=k + "ar")
    st.write(f"LMTD **{lm:.1f} °C** · Heat duty **{U * A * lm / 1000:.1f} kW**")


# =====================================================================
# Aerospace
# =====================================================================
def lift_tool(k):
    st.markdown("**Lift equation** L = ½ ρ v² S C_L")
    c = st.columns(4)
    rho = c[0].number_input("Air density ρ (kg/m³)", 0.01, 2.0, 1.225, key=k + "r")
    v = c[1].number_input("Speed v (m/s)", 1.0, 1000.0, 70.0, key=k + "v")
    S = c[2].number_input("Wing area S (m²)", 0.1, 1000.0, 16.0, key=k + "s")
    cl = c[3].number_input("Lift coefficient C_L", 0.0, 3.0, 0.5, key=k + "c")
    L = 0.5 * rho * v * v * S * cl
    m = st.number_input("Aircraft mass (kg)", 1.0, 600000.0, 1100.0, key=k + "m")
    st.metric("Lift", f"{L / 1000:.1f} kN", "Enough to fly ✅" if L >= m * 9.81 else "Not enough lift ❌")


def rocket_tool(k):
    st.markdown("**Tsiolkovsky rocket equation** Δv = Isp × g₀ × ln(m₀ / m_f)")
    c = st.columns(3)
    isp = c[0].number_input("Specific impulse Isp (s)", 50.0, 500.0, 300.0, key=k + "i")
    m0 = c[1].number_input("Full mass m₀ (t)", 0.1, 5000.0, 100.0, key=k + "m0")
    mf = c[2].number_input("Empty mass m_f (t)", 0.01, 5000.0, 20.0, key=k + "mf")
    if mf >= m0:
        st.error("Empty mass must be less than full mass.")
        return
    dv = isp * 9.80665 * math.log(m0 / mf)
    st.metric("Δv", f"{dv / 1000:.2f} km/s")
    st.caption("Low Earth orbit needs about 9.4 km/s including losses, which is why rockets use stages.")


# =====================================================================
# Audiology
# =====================================================================
def _tone_wav(freq, level_db, secs=1.0, rate=22050):
    amp = 0.9 * 10 ** ((level_db - 90) / 20)
    frames = bytearray()
    for i in range(int(rate * secs)):
        env = min(1, i / 500, (rate * secs - i) / 500)
        val = int(32767 * amp * env * math.sin(2 * math.pi * freq * i / rate))
        frames += val.to_bytes(2, "little", signed=True)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(bytes(frames))
    return buf.getvalue()


def virtual_audiometer(k):
    st.markdown("A **virtual pure-tone audiometer**. Play test tones, then plot an audiogram from hearing thresholds.")
    c1, c2 = st.columns(2)
    f = c1.select_slider("Frequency (Hz)", [250, 500, 1000, 2000, 4000, 8000], 1000, key=k + "f")
    lvl = c2.slider("Level (relative dB)", 10, 90, 60, step=5, key=k + "l")
    st.audio(_tone_wav(f, lvl), format="audio/wav")
    st.caption("Use headphones at a low volume. This is not a calibrated hearing test.")
    st.markdown("**Audiogram**: enter the softest level heard (dB HL) at each frequency.")
    freqs = [250, 500, 1000, 2000, 4000, 8000]
    cols = st.columns(6)
    th = [cols[i].number_input(f"{fq} Hz", -10, 120, [15, 15, 20, 25, 40, 45][i], step=5, key=k + f"t{fq}") for i, fq in enumerate(freqs)]
    st.line_chart(pd.DataFrame({"Frequency (Hz)": [str(x) for x in freqs], "Threshold (dB HL)": th}), x="Frequency (Hz)")
    pta = sum(th[1:4]) / 3
    grade = ("Normal" if pta < 20 else "Mild" if pta < 35 else "Moderate" if pta < 50 else
             "Moderately severe" if pta < 65 else "Severe" if pta < 80 else "Profound" if pta < 95 else "Complete")
    st.metric("Pure-tone average (500, 1000, 2000 Hz)", f"{pta:.0f} dB HL", grade + " (WHO grades)")


# =====================================================================
# Physics, chemistry, maths
# =====================================================================
def projectile(k):
    st.markdown("**Projectile motion**: change speed and angle and see the path.")
    c = st.columns(2)
    v = c[0].slider("Launch speed (m/s)", 1, 100, 30, key=k + "v")
    a = c[1].slider("Angle (°)", 1, 89, 45, key=k + "a")
    g = 9.81
    rad = math.radians(a)
    T = 2 * v * math.sin(rad) / g
    xs = [v * math.cos(rad) * T * i / 50 for i in range(51)]
    ys = [max(0, x * math.tan(rad) - g * x * x / (2 * (v * math.cos(rad)) ** 2)) for x in xs]
    st.line_chart(pd.DataFrame({"Distance (m)": xs, "Height (m)": ys}), x="Distance (m)", y="Height (m)")
    st.write(f"Range **{v * v * math.sin(2 * rad) / g:.1f} m** · Max height **{(v * math.sin(rad)) ** 2 / (2 * g):.1f} m** · Time **{T:.2f} s**")


def ph_tool(k):
    st.markdown("**pH of a strong acid or base**: pH = −log[H⁺]")
    kind = st.radio("Solution", ["Strong acid (e.g. HCl)", "Strong base (e.g. NaOH)"], horizontal=True, key=k + "k")
    conc = st.number_input("Concentration (mol/L)", 1e-10, 10.0, 0.01, format="%.6f", key=k + "c")
    ph = -math.log10(conc) if kind.startswith("Strong acid") else 14 + math.log10(conc)
    st.metric("pH", f"{ph:.2f}", "Acidic" if ph < 7 else "Basic" if ph > 7 else "Neutral")


ELEMENTS = [("H", "Hydrogen", 1, 1.008), ("He", "Helium", 2, 4.003), ("Li", "Lithium", 3, 6.94), ("Be", "Beryllium", 4, 9.012),
            ("B", "Boron", 5, 10.81), ("C", "Carbon", 6, 12.011), ("N", "Nitrogen", 7, 14.007), ("O", "Oxygen", 8, 15.999),
            ("F", "Fluorine", 9, 18.998), ("Ne", "Neon", 10, 20.180), ("Na", "Sodium", 11, 22.990), ("Mg", "Magnesium", 12, 24.305),
            ("Al", "Aluminium", 13, 26.982), ("Si", "Silicon", 14, 28.085), ("P", "Phosphorus", 15, 30.974), ("S", "Sulfur", 16, 32.06),
            ("Cl", "Chlorine", 17, 35.45), ("Ar", "Argon", 18, 39.948), ("K", "Potassium", 19, 39.098), ("Ca", "Calcium", 20, 40.078)]


def molar_mass(k):
    st.markdown("**Molar mass calculator** (elements 1-20). Type a formula like `H2O`, `NaCl`, `C6H12O6`, `CaCO3`.")
    formula = st.text_input("Formula", "C6H12O6", key=k + "f")
    import re
    masses = {e[0]: e[3] for e in ELEMENTS}
    parts = re.findall(r"([A-Z][a-z]?)(\d*)", formula)
    if not parts or "".join(a + b for a, b in parts) != formula:
        st.error("Use element symbols and numbers only, without brackets.")
        return
    total, rows = 0.0, []
    for sym, num in parts:
        if sym not in masses:
            st.error(f"{sym} is not in the 1-20 element list.")
            return
        n = int(num or 1)
        total += masses[sym] * n
        rows.append({"Element": sym, "Count": n, "Mass": round(masses[sym] * n, 3)})
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.metric("Molar mass", f"{total:.3f} g/mol")


def function_plotter(k):
    st.markdown("**Graph plotter**: choose a function and change its numbers.")
    kind = st.selectbox("Function", ["Straight line  y = a·x + b", "Parabola  y = a·x² + b·x + c", "Sine  y = a·sin(b·x)", "Exponential  y = a·e^(b·x)"], key=k + "k")
    c = st.columns(3)
    a = c[0].number_input("a", -100.0, 100.0, 1.0, key=k + "a")
    b = c[1].number_input("b", -100.0, 100.0, 1.0, key=k + "b")
    cc = c[2].number_input("c", -100.0, 100.0, 0.0, key=k + "c")
    xs = [i / 10 for i in range(-100, 101)]
    if kind.startswith("Straight"): ys = [a * x + b for x in xs]
    elif kind.startswith("Parabola"): ys = [a * x * x + b * x + cc for x in xs]
    elif kind.startswith("Sine"): ys = [a * math.sin(b * x) for x in xs]
    else: ys = [a * math.exp(min(b * x, 50)) for x in xs]
    st.line_chart(pd.DataFrame({"x": xs, "y": ys}), x="x", y="y")


# =====================================================================
# Law, UPSC, arts, journalism
# =====================================================================
ARTICLES = {
    "Article 12": "Definition of 'the State' for Fundamental Rights.",
    "Article 14": "Equality before law and equal protection of laws.",
    "Article 15": "No discrimination on grounds of religion, race, caste, sex or place of birth.",
    "Article 17": "Abolition of untouchability.",
    "Article 19": "Six freedoms, including speech and expression, assembly, association, movement, residence and profession.",
    "Article 21": "Protection of life and personal liberty.",
    "Article 21A": "Right to free and compulsory education for children aged 6 to 14.",
    "Article 32": "Right to move the Supreme Court for enforcing Fundamental Rights (writs).",
    "Article 44": "Directive Principle: Uniform Civil Code.",
    "Article 51A": "Fundamental Duties of citizens.",
    "Article 72": "Pardoning power of the President.",
    "Article 112": "Annual Financial Statement (Union Budget).",
    "Article 226": "Power of High Courts to issue writs.",
    "Article 280": "Finance Commission.",
    "Article 324": "Election Commission.",
    "Article 352": "National Emergency.",
    "Article 356": "President's Rule in states.",
    "Article 368": "Power of Parliament to amend the Constitution.",
}


def article_finder(k):
    st.markdown("**Constitution of India: key Articles** quick finder.")
    q = st.text_input("Search by number or word (e.g. 21, liberty, emergency)", key=k + "q").lower()
    rows = [(a, d) for a, d in ARTICLES.items() if not q or q in a.lower() or q in d.lower()]
    for a, d in rows:
        st.markdown(f"**{a}**: {d}")
    st.caption("Read the full bare text on indiacode.nic.in.")


def case_brief(k):
    st.markdown("Write a **case brief** using IRAC: Issue, Rule, Application, Conclusion.")
    name = st.text_input("Case name", "Maneka Gandhi v. Union of India (1978)", key=k + "n")
    facts = st.text_area("Facts", key=k + "f")
    issue = st.text_area("Issue: what legal question must the court answer?", key=k + "i")
    rule = st.text_area("Rule: which law / Article applies?", key=k + "r")
    app = st.text_area("Application: how does the rule apply to these facts?", key=k + "a")
    concl = st.text_area("Conclusion: what did the court decide?", key=k + "c")
    from core.pdf_export import Doc, download, user_name

    def _brief_pdf():
        doc = Doc(f"Case brief: {name}" if name else "Case brief", "Facts · Issue · Rule · Application · Conclusion", kind="CASE BRIEF", user=user_name())
        for head, body in (("Facts", facts), ("Issue", issue), ("Rule", rule), ("Application", app), ("Conclusion", concl)):
            doc.h(head).p(body or "-")
        return doc

    download("⬇ Download brief (PDF)", _brief_pdf, "ORINNCO_case_brief.pdf", key=k + "dl")


def answer_writing(k):
    st.markdown("**Answer-writing practice** (UPSC Mains style). Write, then check the word count and structure.")
    limit = st.radio("Word limit", [150, 250], horizontal=True, key=k + "l")
    q = st.selectbox("Practice question", [
        "Discuss the significance of Article 21 in expanding Fundamental Rights in India.",
        "What are the challenges of urbanisation in India? Suggest measures.",
        "Explain the role of the Finance Commission in Indian federalism.",
        "Discuss the impact of climate change on Indian agriculture."], key=k + "q")
    ans = st.text_area("Your answer", height=220, key=k + "a")
    words = len(ans.split())
    paras = len([p for p in ans.split("\n") if p.strip()])
    st.metric("Words", f"{words} / {limit}", "Within limit" if words <= limit * 1.1 else "Too long")
    tips = []
    if paras < 3: tips.append("Use at least 3 parts: introduction, body, conclusion.")
    if words < limit * 0.7: tips.append("Answer is short; add examples, data or Articles.")
    for t in tips:
        st.info(t)


def readability(k):
    st.markdown("**Writing analyser**: word count, reading time and Flesch reading ease.")
    text = st.text_area("Paste your essay or article", height=200, key=k + "t")
    if not text.strip():
        return
    import re
    words = re.findall(r"[A-Za-z']+", text)
    sentences = max(1, len(re.findall(r"[.!?]+", text)))
    syll = sum(max(1, len(re.findall(r"[aeiouy]+", w.lower()))) for w in words)
    wc = max(1, len(words))
    flesch = 206.835 - 1.015 * (wc / sentences) - 84.6 * (syll / wc)
    c = st.columns(3)
    c[0].metric("Words", len(words))
    c[1].metric("Reading time", f"{max(1, round(len(words) / 200))} min")
    c[2].metric("Flesch reading ease", f"{flesch:.0f}", "Easy" if flesch >= 60 else "Fairly hard" if flesch >= 30 else "Hard")


def timeline_builder(k):
    st.markdown("Build a **timeline** of events (history, a novel, a project).")
    df = st.data_editor(pd.DataFrame([{"Year": 1857, "Event": "First War of Independence"},
                                      {"Year": 1919, "Event": "Jallianwala Bagh massacre"},
                                      {"Year": 1947, "Event": "Independence"},
                                      {"Year": 1950, "Event": "Constitution comes into force"}]),
                        num_rows="dynamic", key=k + "t", width="stretch").dropna()
    for _, r in df.sort_values("Year").iterrows():
        st.markdown(f"**{int(r['Year'])}** ── {html.escape(str(r['Event']))}")


def news_writer(k):
    st.markdown("Write a news story with the **5 Ws + H** and the **inverted pyramid** (most important first).")
    c = st.columns(2)
    who = c[0].text_input("Who?", key=k + "1"); what = c[1].text_input("What?", key=k + "2")
    when = c[0].text_input("When?", key=k + "3"); where = c[1].text_input("Where?", key=k + "4")
    why = c[0].text_input("Why?", key=k + "5"); how = c[1].text_input("How?", key=k + "6")
    headline = st.text_input("Headline (aim for under 70 characters)", key=k + "h")
    if headline:
        st.caption(f"{len(headline)} characters " + ("✅" if len(headline) <= 70 else "⚠️ too long for most news sites"))
    if who and what:
        lead = f"{who} {what}" + (f" in {where}" if where else "") + (f" on {when}" if when else "") + "."
        st.markdown(f"**Suggested lead:** {html.escape(lead)}")
        st.caption("Then add: " + ", ".join(x for x, v in [("why", why), ("how", how)] if v) + " and quotes, background and details last.")


# =====================================================================
# Which domains get these tools
# =====================================================================
EXTRA_TOOLS = {
    "Chemical": [("⛽ Ideal gas law", ideal_gas), ("🌊 Reynolds number (pipe flow)", reynolds), ("🔥 Heat exchanger LMTD", lmtd)],
    "Aerospace / Aeronautical": [("✈️ Lift equation", lift_tool), ("🚀 Rocket equation", rocket_tool), ("🎯 Projectile motion", projectile)],
    "BASLP (Audiology & Speech)": [("🎧 Virtual audiometer & audiogram", virtual_audiometer)],
    "B.Sc Physics / Chemistry / Maths": [("🎯 Projectile motion", projectile), ("🧪 pH calculator", ph_tool),
                                         ("⚛️ Molar mass calculator", molar_mass), ("📈 Graph plotter", function_plotter)],
    "Law (BA LLB / LLB)": [("📜 Constitution Article finder", article_finder), ("⚖️ Case brief (IRAC)", case_brief)],
    "Civil Services (UPSC)": [("✍️ Answer-writing practice", answer_writing), ("📜 Constitution Article finder", article_finder),
                              ("🗓️ Timeline builder", timeline_builder)],
    "Arts & Humanities (BA)": [("📝 Writing analyser", readability), ("🗓️ Timeline builder", timeline_builder)],
    "Mass Communication & Journalism": [("📰 News story writer (5W + H)", news_writer), ("📝 Writing analyser", readability)],
    # extra machines for existing domains
    "MBBS": [("💓 ECG monitor", ecg_monitor)],
    "B.Sc Nursing": [("💓 ECG monitor", ecg_monitor)],
    "GNM": [("💓 ECG monitor", ecg_monitor)],
    "Pharm.D": [("💓 ECG monitor", ecg_monitor)],
    "Biomedical Engineering": [("💓 ECG monitor", ecg_monitor)],
    "BPT (Physiotherapy)": [("💓 ECG monitor", ecg_monitor)],
    "BMLT (Medical Lab Technology)": [("🧫 Micropipette trainer", micropipette), ("🧬 Gel electrophoresis", gel_electrophoresis)],
    "B.Tech Biotechnology": [("🧬 Gel electrophoresis", gel_electrophoresis), ("🧫 Micropipette trainer", micropipette)],
    "B.Sc Biotechnology": [("🧬 Gel electrophoresis", gel_electrophoresis), ("🧫 Micropipette trainer", micropipette)],
    "B.Sc Microbiology": [("🧫 Micropipette trainer", micropipette)],
    "B.Sc Biochemistry": [("🧬 Gel electrophoresis", gel_electrophoresis), ("🧫 Micropipette trainer", micropipette)],
    "B.Sc Genetics": [("🧬 Gel electrophoresis", gel_electrophoresis)],
    "B.Sc Forensic Science": [("🧬 Gel electrophoresis (DNA profiling)", gel_electrophoresis)],
    "Bioinformatics": [("🧬 Gel electrophoresis", gel_electrophoresis)],
    "Mechanical": [("🎯 Projectile motion", projectile)],
    "Electrical (EE)": [("📈 Graph plotter", function_plotter)],
    "AI & Data Science": [("📈 Graph plotter", function_plotter)],
}
