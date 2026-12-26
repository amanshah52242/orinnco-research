"""Interactive learning tools and virtual labs for Education Hub domains.

Each tool is a small function. TOOLS_BY_FIELD maps a domain name (as in core/edu_data.py)
to the tools shown in that domain's "Tools & Virtual Lab" tab. All machines are SIMULATIONS
for learning: real devices differ, so always follow your lab manual and supervisor.
"""
import html
import math

import pandas as pd
import streamlit as st


def _svg(markup):
    """Draw an inline SVG (kept on one line so Markdown doesn't treat it as code)."""
    st.markdown(" ".join(markup.split()), unsafe_allow_html=True)


# =====================================================================
# Virtual lab machines (BMLT, Microbiology, Biotech...)
# =====================================================================
def virtual_microscope(k):
    st.markdown("Learn how a **compound light microscope** is used. Choose an objective, add oil if needed, then focus.")
    c1, c2 = st.columns([1, 1.3])
    with c1:
        sample = st.selectbox("Slide", ["Blood smear (RBCs)", "Gram-stained bacteria", "Onion peel cells"], key=k + "s")
        obj = st.radio("Objective lens", ["4x", "10x", "40x", "100x (oil)"], horizontal=True, key=k + "o")
        oil = st.checkbox("Immersion oil added", key=k + "oil")
        light = st.slider("Light (diaphragm)", 0, 100, 60, key=k + "l")
        coarse = st.slider("Coarse focus", 0, 100, 20, key=k + "c")
        fine = st.slider("Fine focus", -10, 10, 0, key=k + "f")
    mag = int(obj.split("x")[0]) * 10
    target = {"4x": 50, "10x": 55, "40x": 60, "100x (oil)": 62}[obj]
    blur = min(abs(coarse + fine * 0.5 - target) / 4, 12)
    if obj.startswith("100") and not oil:
        blur = max(blur, 6)
    zoom = {"4x": 0.4, "10x": 0.7, "40x": 1.2, "100x (oil)": 1.9}[obj]
    colour = {"Blood smear (RBCs)": "#e11d48", "Gram-stained bacteria": "#7c3aed", "Onion peel cells": "#a16207"}[sample]
    shapes = ""
    import random
    rnd = random.Random(sample)
    for _ in range(26):
        x, y = rnd.randint(20, 280), rnd.randint(20, 280)
        if sample.startswith("Blood"):
            r = 9 * zoom
            shapes += f"<circle cx='{x}' cy='{y}' r='{r}' fill='{colour}' opacity='0.75'/><circle cx='{x}' cy='{y}' r='{r/2.5}' fill='#fecdd3' opacity='0.8'/>"
        elif sample.startswith("Gram"):
            shapes += f"<rect x='{x}' y='{y}' width='{14*zoom}' height='{5*zoom}' rx='{2.5*zoom}' fill='{colour}' transform='rotate({rnd.randint(0,180)} {x} {y})'/>"
        else:
            shapes += f"<rect x='{x}' y='{y}' width='{40*zoom}' height='{18*zoom}' fill='none' stroke='{colour}' stroke-width='2'/><circle cx='{x+8*zoom}' cy='{y+9*zoom}' r='{3*zoom}' fill='{colour}'/>"
    bright = 0.3 + light / 100 * 0.9
    with c2:
        _svg(f"""<svg viewBox='0 0 300 300' width='100%' style='max-width:360px;border-radius:50%;background:#fff;
             filter:blur({blur:.1f}px) brightness({bright:.2f});border:10px solid #111'>{shapes}</svg>""")
        st.caption(f"Total magnification: {mag}x (eyepiece 10x × objective {obj.split()[0]})")
    if obj.startswith("100") and not oil:
        st.warning("At 100x you must add a drop of immersion oil, otherwise the image stays blurred.")
    elif blur < 1.2:
        st.success("In focus! Well done.")
    else:
        st.info("Not in focus yet. Use coarse focus first, then fine focus.")
    with st.expander("Correct steps"):
        st.markdown("1. Start with the 4x objective and the stage lowered.\n2. Place the slide and clip it.\n"
                    "3. Focus with coarse, then fine focus.\n4. Move to 10x and 40x, using only fine focus.\n"
                    "5. For 100x, add immersion oil and use fine focus only.\n6. Clean the oil lens after use.")


def virtual_centrifuge(k):
    st.markdown("Load tubes, **balance the rotor**, set speed and run. An unbalanced centrifuge can be dangerous.")
    slots = st.multiselect("Slots with a tube (rotor has 8 slots, 1 to 8)", list(range(1, 9)), default=[1, 5], key=k + "slots")
    c1, c2, c3 = st.columns(3)
    rpm = c1.number_input("Speed (RPM)", 500, 15000, 3000, 100, key=k + "rpm")
    radius = c2.number_input("Rotor radius (cm)", 5.0, 20.0, 10.0, 0.5, key=k + "r")
    minutes = c3.number_input("Time (min)", 1, 60, 10, key=k + "t")
    # balance check: vector sum of tube positions
    vx = sum(math.cos(2 * math.pi * (s - 1) / 8) for s in slots)
    vy = sum(math.sin(2 * math.pi * (s - 1) / 8) for s in slots)
    balanced = len(slots) > 0 and abs(vx) < 1e-6 and abs(vy) < 1e-6
    rcf = 1.118e-5 * radius * rpm ** 2
    svg = "".join(
        f"<circle cx='{100+60*math.cos(2*math.pi*i/8 - math.pi/2):.1f}' cy='{100+60*math.sin(2*math.pi*i/8 - math.pi/2):.1f}' r='14' "
        f"fill='{'#38bdf8' if i+1 in slots else '#1e293b'}' stroke='#94a3b8'/>"
        f"<text x='{100+60*math.cos(2*math.pi*i/8 - math.pi/2):.1f}' y='{105+60*math.sin(2*math.pi*i/8 - math.pi/2):.1f}' "
        f"fill='white' font-size='12' text-anchor='middle'>{i+1}</text>" for i in range(8))
    a, b = st.columns([1, 1.4])
    with a:
        _svg(f"<svg viewBox='0 0 200 200' width='220'><circle cx='100' cy='100' r='90' fill='#0f172a' stroke='#475569' stroke-width='4'/>{svg}</svg>")
    with b:
        st.metric("Relative Centrifugal Force (RCF)", f"{rcf:,.0f} × g")
        st.caption("RCF = 1.118 × 10⁻⁵ × radius (cm) × RPM²")
        if st.button("▶ Start run", key=k + "run", type="primary"):
            if not slots:
                st.error("Load at least one pair of tubes.")
            elif not balanced:
                st.error("❌ Unbalanced! Place tubes opposite each other (e.g. 1 and 5, 3 and 7), with equal volumes.")
            else:
                st.success(f"✅ Balanced. Spinning at {rpm} RPM ({rcf:,.0f} × g) for {minutes} min. Wait for the rotor to stop before opening the lid.")
    st.caption("Typical serum separation: about 1,000-2,000 × g for 10 minutes. Follow your lab SOP.")


def virtual_spectrophotometer(k):
    st.markdown("A **spectrophotometer** measures how much light a sample absorbs. Beer-Lambert law: **A = ε × l × c**.")
    c1, c2, c3 = st.columns(3)
    wl = c1.slider("Wavelength (nm)", 340, 700, 540, key=k + "wl")
    eps = c2.number_input("Molar absorptivity ε (L·mol⁻¹·cm⁻¹)", 100.0, 100000.0, 15000.0, key=k + "e")
    path = c3.number_input("Cuvette path length (cm)", 0.1, 5.0, 1.0, key=k + "p")
    blanked = st.checkbox("Blank (reagent only) measured and set to zero", key=k + "b")
    conc_um = st.slider("Sample concentration (µmol/L)", 0, 200, 40, key=k + "c")
    a = eps * path * conc_um / 1e6
    peak_factor = math.exp(-((wl - 540) / 60) ** 2)  # demo: sample absorbs most at 540 nm
    shown = a * peak_factor + (0 if blanked else 0.12)
    t = 10 ** (-shown) * 100
    m1, m2 = st.columns(2)
    m1.metric("Absorbance (A)", f"{shown:.3f}")
    m2.metric("Transmittance", f"{t:.1f} %")
    if not blanked:
        st.warning("Measure the blank first, otherwise the reading includes reagent colour (+0.12 here).")
    if shown > 2:
        st.warning("Absorbance above about 2 is unreliable. Dilute the sample.")
    st.markdown("**Standard curve**")
    df = pd.DataFrame({"Concentration (µmol/L)": list(range(0, 201, 20))})
    df["Absorbance"] = [eps * path * c / 1e6 * peak_factor for c in df["Concentration (µmol/L)"]]
    st.line_chart(df, x="Concentration (µmol/L)", y="Absorbance")
    st.caption("This demo sample absorbs most at 540 nm. Real methods state their own wavelength.")


def hemocytometer(k):
    st.markdown("Count cells in the **Neubauer chamber** large squares, then calculate cells per mL.")
    counts = st.text_input("Cells counted in each large square (comma separated)", "52, 48, 55, 50", key=k + "c")
    dil = st.number_input("Dilution factor", 1, 1000, 2, key=k + "d")
    try:
        nums = [float(x) for x in counts.split(",") if x.strip()]
        avg = sum(nums) / len(nums)
        per_ml = avg * dil * 1e4
        st.metric("Cells per mL", f"{per_ml:,.0f}")
        st.caption(f"Average {avg:.1f} per square × dilution {dil} × 10⁴ (each large square is 0.1 µL).")
    except (ValueError, ZeroDivisionError):
        st.error("Enter numbers separated by commas.")


def virtual_autoclave(k):
    st.markdown("Run a **sterilisation cycle**. Standard: **121 °C, 15 psi (about 1.05 bar), 15-20 minutes**.")
    c1, c2, c3 = st.columns(3)
    temp = c1.number_input("Temperature (°C)", 100, 140, 121, key=k + "t")
    psi = c2.number_input("Pressure (psi)", 0, 30, 15, key=k + "p")
    mins = c3.number_input("Hold time (min)", 1, 60, 15, key=k + "m")
    loose = st.checkbox("Bottle caps loosened and load not packed too tightly", key=k + "l")
    tape = st.checkbox("Autoclave indicator tape applied", key=k + "i")
    if st.button("▶ Run cycle", key=k + "run", type="primary"):
        problems = []
        if temp < 121: problems.append("temperature below 121 °C")
        if psi < 15: problems.append("pressure below 15 psi")
        if mins < 15: problems.append("hold time below 15 minutes")
        if not loose: problems.append("caps not loosened (bottles can crack)")
        if problems:
            st.error("Sterilisation NOT reliable: " + "; ".join(problems) + ".")
        else:
            st.success("✅ Cycle complete. Let pressure return to zero before opening." + (" Indicator tape stripes turned dark." if tape else " Tip: use indicator tape to confirm."))


# =====================================================================
# Medical, nursing, pharmacy
# =====================================================================
def bmi_tool(k):
    c1, c2 = st.columns(2)
    w = c1.number_input("Weight (kg)", 10.0, 250.0, 60.0, key=k + "w")
    h = c2.number_input("Height (cm)", 80.0, 230.0, 165.0, key=k + "h")
    bmi = w / (h / 100) ** 2
    cat = "Underweight" if bmi < 18.5 else "Normal" if bmi < 25 else "Overweight" if bmi < 30 else "Obese"
    st.metric("BMI", f"{bmi:.1f}", cat)
    st.caption("WHO adult categories. Asian guidelines use lower cut-offs (overweight from 23).")


def vitals_checker(k):
    st.markdown("Enter a patient's vital signs to check them against normal adult ranges.")
    c = st.columns(5)
    hr = c[0].number_input("Pulse /min", 20, 220, 78, key=k + "hr")
    rr = c[1].number_input("Resp. rate /min", 4, 60, 16, key=k + "rr")
    sbp = c[2].number_input("Systolic BP", 50, 250, 120, key=k + "s")
    dbp = c[3].number_input("Diastolic BP", 30, 150, 80, key=k + "d")
    t = c[4].number_input("Temp °C", 33.0, 43.0, 37.0, key=k + "t")
    spo2 = st.slider("SpO₂ %", 70, 100, 98, key=k + "o")
    checks = [("Pulse", 60 <= hr <= 100, "60-100"), ("Respiration", 12 <= rr <= 20, "12-20"),
              ("Blood pressure", sbp < 130 and dbp < 85 and sbp >= 90, "90-129 / below 85"),
              ("Temperature", 36.1 <= t <= 37.5, "36.1-37.5 °C"), ("SpO₂", spo2 >= 95, "95-100 %")]
    for name, ok, rng in checks:
        (st.success if ok else st.warning)(f"{name}: {'normal' if ok else 'outside normal'} (normal {rng})")
    st.caption("For learning only. Clinical decisions follow your hospital protocol.")


def dose_calculator(k):
    st.markdown("**Weight-based dose** and **liquid volume** calculator.")
    c1, c2, c3 = st.columns(3)
    w = c1.number_input("Weight (kg)", 1.0, 200.0, 20.0, key=k + "w")
    mgkg = c2.number_input("Dose (mg/kg)", 0.1, 100.0, 15.0, key=k + "d")
    strength = c3.number_input("Syrup strength (mg per 5 mL)", 1.0, 1000.0, 250.0, key=k + "s")
    dose = w * mgkg
    vol = dose / strength * 5
    st.metric("Dose", f"{dose:.1f} mg", f"{vol:.1f} mL of syrup")
    st.caption("Example only. Always check the maximum dose and a drug reference.")


def iv_drip(k):
    st.markdown("**IV drip rate** = volume (mL) × drop factor ÷ time (min)")
    c1, c2, c3 = st.columns(3)
    vol = c1.number_input("Volume (mL)", 10, 5000, 500, key=k + "v")
    hrs = c2.number_input("Time (hours)", 0.5, 24.0, 4.0, key=k + "h")
    df = c3.selectbox("Drop factor (drops/mL)", [10, 15, 20, 60], index=2, key=k + "f")
    st.metric("Drip rate", f"{vol * df / (hrs * 60):.0f} drops/min", f"{vol / hrs:.0f} mL/hour")


def half_life(k):
    st.markdown("How a drug level falls over time: **C = C₀ × (1/2)^(t / t½)**")
    c1, c2 = st.columns(2)
    c0 = c1.number_input("Starting concentration (mg/L)", 1.0, 1000.0, 100.0, key=k + "c")
    th = c2.number_input("Half-life (hours)", 0.5, 100.0, 6.0, key=k + "h")
    hours = list(range(0, int(th * 6) + 1))
    st.line_chart(pd.DataFrame({"Hours": hours, "Concentration": [c0 * 0.5 ** (t / th) for t in hours]}), x="Hours", y="Concentration")
    st.caption(f"After 5 half-lives ({5*th:.0f} h) about 97% of the drug is eliminated.")


def dilution_tool(k):
    st.markdown("**C₁V₁ = C₂V₂**: how much stock do you need?")
    c = st.columns(3)
    c1 = c[0].number_input("Stock concentration C₁", 0.001, 1e6, 10.0, key=k + "a")
    c2 = c[1].number_input("Final concentration C₂", 0.001, 1e6, 1.0, key=k + "b")
    v2 = c[2].number_input("Final volume V₂ (mL)", 0.1, 1e5, 100.0, key=k + "c")
    if c2 > c1:
        st.error("Final concentration cannot be higher than stock.")
    else:
        v1 = c2 * v2 / c1
        st.success(f"Take {v1:.2f} mL of stock and add {v2 - v1:.2f} mL of diluent.")


def bmr_tool(k):
    st.markdown("**BMR** (Mifflin-St Jeor) and daily calorie need.")
    c = st.columns(4)
    sex = c[0].selectbox("Sex", ["Male", "Female"], key=k + "s")
    w = c[1].number_input("Weight (kg)", 20.0, 200.0, 60.0, key=k + "w")
    h = c[2].number_input("Height (cm)", 100.0, 220.0, 165.0, key=k + "h")
    age = c[3].number_input("Age", 10, 100, 25, key=k + "a")
    act = st.select_slider("Activity", ["Sedentary", "Light", "Moderate", "Active", "Very active"], "Light", key=k + "act")
    bmr = 10 * w + 6.25 * h - 5 * age + (5 if sex == "Male" else -161)
    f = {"Sedentary": 1.2, "Light": 1.375, "Moderate": 1.55, "Active": 1.725, "Very active": 1.9}[act]
    st.metric("BMR", f"{bmr:.0f} kcal/day", f"Daily need ≈ {bmr * f:.0f} kcal")


def xray_tool(k):
    st.markdown("**X-ray exposure basics**: mAs = mA × time, and the inverse square law.")
    c = st.columns(3)
    ma = c[0].number_input("Tube current (mA)", 10, 1000, 200, key=k + "m")
    s = c[1].number_input("Exposure time (s)", 0.001, 5.0, 0.1, key=k + "t")
    d1 = c[2].number_input("Distance (cm)", 50, 400, 100, key=k + "d")
    d2 = st.slider("New distance (cm)", 50, 400, 180, key=k + "d2")
    mas = ma * s
    st.metric("mAs", f"{mas:.1f}")
    st.write(f"Intensity at {d2} cm is **{(d1/d2)**2*100:.0f}%** of that at {d1} cm. "
             f"To keep the same exposure, use about **{mas*(d2/d1)**2:.1f} mAs**.")


def lens_tool(k):
    st.markdown("**Lens power**: P (dioptres) = 1 ÷ focal length (metres).")
    f = st.number_input("Focal length (cm, negative for concave)", -500.0, 500.0, 50.0, key=k + "f")
    if f == 0:
        st.error("Focal length cannot be zero.")
    else:
        p = 100 / f
        st.metric("Power", f"{p:+.2f} D", "Convex (long-sight)" if p > 0 else "Concave (short-sight)")


# =====================================================================
# Engineering
# =====================================================================
def logic_gates(k):
    st.markdown("Toggle inputs and see the output of each **logic gate**.")
    c1, c2 = st.columns(2)
    a = c1.toggle("Input A", key=k + "a")
    b = c2.toggle("Input B", key=k + "b")
    rows = {"AND": a and b, "OR": a or b, "NAND": not (a and b), "NOR": not (a or b), "XOR": a != b, "NOT A": not a}
    st.dataframe(pd.DataFrame({"Gate": rows.keys(), "Output": [int(v) for v in rows.values()]}), hide_index=True)


def number_converter(k):
    n = st.number_input("Decimal number", 0, 10**9, 42, key=k + "n")
    c = st.columns(3)
    c[0].metric("Binary", bin(n)[2:])
    c[1].metric("Octal", oct(n)[2:])
    c[2].metric("Hex", hex(n)[2:].upper())


def sorting_visualizer(k):
    st.markdown("See **bubble sort** step by step.")
    raw = st.text_input("Numbers", "5, 2, 9, 1, 6", key=k + "n")
    try:
        arr = [int(x) for x in raw.split(",")]
    except ValueError:
        st.error("Enter whole numbers separated by commas.")
        return
    steps, a = [list(arr)], list(arr)
    for i in range(len(a)):
        for j in range(len(a) - i - 1):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                steps.append(list(a))
    step = st.slider("Step", 0, len(steps) - 1, 0, key=k + "s") if len(steps) > 1 else 0
    st.bar_chart(pd.DataFrame({"value": steps[step]}))
    st.caption(f"Step {step} of {len(steps)-1}: {steps[step]}")


def ohms_law(k):
    st.markdown("**Ohm's law** V = I × R, and resistors in series / parallel.")
    c = st.columns(2)
    v = c[0].number_input("Voltage (V)", 0.0, 1000.0, 12.0, key=k + "v")
    r = c[1].number_input("Resistance (Ω)", 0.1, 1e6, 100.0, key=k + "r")
    st.metric("Current", f"{v / r * 1000:.2f} mA", f"Power {v * v / r:.2f} W")
    rs = st.text_input("Resistor values (Ω, comma separated)", "100, 220, 330", key=k + "rs")
    try:
        vals = [float(x) for x in rs.split(",")]
        st.write(f"Series: **{sum(vals):.1f} Ω** · Parallel: **{1 / sum(1 / x for x in vals):.1f} Ω**")
    except (ValueError, ZeroDivisionError):
        st.error("Enter positive numbers.")


def beam_tool(k):
    st.markdown("**Simply supported beam** with a uniform load: max bending moment = wL²/8, max shear = wL/2.")
    c = st.columns(2)
    w = c[0].number_input("Load w (kN/m)", 0.1, 500.0, 10.0, key=k + "w")
    L = c[1].number_input("Span L (m)", 0.5, 50.0, 6.0, key=k + "l")
    xs = [L * i / 40 for i in range(41)]
    st.line_chart(pd.DataFrame({"x (m)": xs, "Bending moment (kN·m)": [w * x * (L - x) / 2 for x in xs]}), x="x (m)")
    st.write(f"Max moment **{w * L * L / 8:.1f} kN·m** at mid-span · Max shear **{w * L / 2:.1f} kN** at supports.")


def stress_strain(k):
    st.markdown("**Stress = Force / Area**, **Strain = ΔL / L**, **Young's modulus E = Stress / Strain**.")
    c = st.columns(4)
    F = c[0].number_input("Force (N)", 1.0, 1e7, 10000.0, key=k + "f")
    A = c[1].number_input("Area (mm²)", 0.1, 1e5, 100.0, key=k + "a")
    L = c[2].number_input("Length (mm)", 1.0, 1e5, 1000.0, key=k + "l")
    dL = c[3].number_input("Extension (mm)", 0.0001, 100.0, 0.5, key=k + "d")
    stress = F / A
    strain = dL / L
    st.write(f"Stress **{stress:.1f} MPa** · Strain **{strain:.5f}** · E **{stress / strain / 1000:.1f} GPa** (steel is about 200 GPa)")


def floor_plan_designer(k):
    st.markdown("Design a simple **floor plan**. Edit the rooms (positions and sizes in metres); the plan updates live.")
    default = pd.DataFrame([
        {"Room": "Living", "x": 0.0, "y": 0.0, "Width": 5.0, "Depth": 4.0},
        {"Room": "Kitchen", "x": 5.0, "y": 0.0, "Width": 3.0, "Depth": 3.0},
        {"Room": "Bedroom", "x": 0.0, "y": 4.0, "Width": 4.0, "Depth": 3.5},
        {"Room": "Bath", "x": 5.0, "y": 3.0, "Width": 2.0, "Depth": 2.0},
    ])
    rooms = st.data_editor(default, num_rows="dynamic", key=k + "rooms", width="stretch")
    rooms = rooms.dropna()
    if rooms.empty:
        return
    scale = 40
    maxx = max((rooms["x"] + rooms["Width"]).max(), 1)
    maxy = max((rooms["y"] + rooms["Depth"]).max(), 1)
    colours = ["#38bdf8", "#a78bfa", "#34d399", "#f472b6", "#facc15", "#fb7185", "#60a5fa"]
    shapes = ""
    for i, r in rooms.reset_index(drop=True).iterrows():
        x, y, w, d = r["x"] * scale, r["y"] * scale, r["Width"] * scale, r["Depth"] * scale
        shapes += (f"<rect x='{x}' y='{y}' width='{w}' height='{d}' fill='{colours[i % 7]}' fill-opacity='0.25' "
                   f"stroke='{colours[i % 7]}' stroke-width='3'/>"
                   f"<text x='{x + w/2}' y='{y + d/2}' fill='#e2e8ff' font-size='13' text-anchor='middle'>{html.escape(str(r['Room']))}</text>"
                   f"<text x='{x + w/2}' y='{y + d/2 + 16}' fill='#94a3b8' font-size='11' text-anchor='middle'>"
                   f"{r['Width']:g}×{r['Depth']:g} m</text>")
    grid = "".join(f"<line x1='{i*scale}' y1='0' x2='{i*scale}' y2='{maxy*scale}' stroke='#1e293b'/>" for i in range(int(maxx) + 1))
    grid += "".join(f"<line x1='0' y1='{i*scale}' x2='{maxx*scale}' y2='{i*scale}' stroke='#1e293b'/>" for i in range(int(maxy) + 1))
    _svg(f"<svg viewBox='-10 -10 {maxx*scale+20} {maxy*scale+20}' width='100%' style='max-width:700px;background:#0b1022;border-radius:12px'>{grid}{shapes}</svg>")
    total = (rooms["Width"] * rooms["Depth"]).sum()
    st.write(f"Total room area **{total:.1f} m²** ({total * 10.764:.0f} sq ft) · Plot used **{maxx:.1f} × {maxy:.1f} m**")
    st.caption("Grid squares are 1 m. Tip: a bedroom is usually at least 9.5 m² (check your local building bylaws).")


# =====================================================================
# Management & commerce
# =====================================================================
def break_even(k):
    st.markdown("**Break-even point** = Fixed costs ÷ (Price − Variable cost per unit)")
    c = st.columns(3)
    fc = c[0].number_input("Fixed costs (₹)", 0.0, 1e9, 100000.0, key=k + "f")
    p = c[1].number_input("Price per unit (₹)", 0.1, 1e6, 500.0, key=k + "p")
    vc = c[2].number_input("Variable cost per unit (₹)", 0.0, 1e6, 300.0, key=k + "v")
    if p <= vc:
        st.error("Price must be higher than variable cost.")
        return
    be = fc / (p - vc)
    st.metric("Break-even", f"{math.ceil(be):,} units", f"₹{be * p:,.0f} sales")
    units = list(range(0, int(be * 2) + 2, max(1, int(be / 10) or 1)))
    st.line_chart(pd.DataFrame({"Units": units, "Revenue": [u * p for u in units], "Total cost": [fc + u * vc for u in units]}), x="Units")


def swot_builder(k):
    st.markdown("Build a **SWOT analysis** for any business idea.")
    c1, c2 = st.columns(2)
    s = c1.text_area("💪 Strengths (internal)", "Low cost\nSkilled team", key=k + "s")
    w = c2.text_area("⚠️ Weaknesses (internal)", "Small budget", key=k + "w")
    o = c1.text_area("🚀 Opportunities (external)", "Growing market", key=k + "o")
    t = c2.text_area("🛑 Threats (external)", "Big competitors", key=k + "t")
    from core.pdf_export import Doc, download, user_name

    def _swot_pdf():
        doc = Doc("SWOT analysis", "Strengths, weaknesses, opportunities and threats", kind="SWOT ANALYSIS", user=user_name())
        for head, body in (("Strengths (internal)", s), ("Weaknesses (internal)", w), ("Opportunities (external)", o), ("Threats (external)", t)):
            doc.h(head).bullets([x.strip(" -•") for x in str(body).splitlines() if x.strip()] or ["-"])
        return doc

    download("⬇ Download SWOT (PDF)", _swot_pdf, "ORINNCO_SWOT_analysis.pdf", key=k + "dl")


def emi_tool(k):
    st.markdown("**Loan EMI** and **compound interest**.")
    c = st.columns(3)
    P = c[0].number_input("Amount (₹)", 1000.0, 1e9, 500000.0, key=k + "p")
    r = c[1].number_input("Interest % per year", 0.1, 40.0, 10.0, key=k + "r")
    n = c[2].number_input("Years", 1, 40, 5, key=k + "n")
    mr = r / 1200
    emi = P * mr * (1 + mr) ** (n * 12) / ((1 + mr) ** (n * 12) - 1)
    st.write(f"EMI **₹{emi:,.0f}/month** · Total paid **₹{emi * n * 12:,.0f}** · Interest **₹{emi * n * 12 - P:,.0f}**")
    st.write(f"If you invest ₹{P:,.0f} at {r}% compounded yearly for {n} years: **₹{P * (1 + r / 100) ** n:,.0f}**")


def profit_loss(k):
    st.markdown("Simple **profit & loss statement**.")
    c = st.columns(2)
    sales = c[0].number_input("Sales revenue (₹)", 0.0, 1e10, 1000000.0, key=k + "s")
    cogs = c[1].number_input("Cost of goods sold (₹)", 0.0, 1e10, 600000.0, key=k + "c")
    opex = c[0].number_input("Operating expenses (₹)", 0.0, 1e10, 250000.0, key=k + "o")
    tax = c[1].number_input("Tax rate %", 0.0, 60.0, 25.0, key=k + "t")
    gross = sales - cogs
    ebit = gross - opex
    net = ebit * (1 - tax / 100) if ebit > 0 else ebit
    st.dataframe(pd.DataFrame({"Item": ["Gross profit", "Operating profit (EBIT)", "Net profit"],
                               "₹": [f"{gross:,.0f}", f"{ebit:,.0f}", f"{net:,.0f}"],
                               "Margin": [f"{gross/sales*100:.1f}%" if sales else "-", f"{ebit/sales*100:.1f}%" if sales else "-",
                                          f"{net/sales*100:.1f}%" if sales else "-"]}), hide_index=True)


# =====================================================================
# Biotech / life sciences: link to ORINNCO research tools
# =====================================================================
def orinnco_research_tools(k):
    st.markdown("Use ORINNCO's real research tools to practise:")
    for path, label in [("app_pages/BLAST_Explorer.py", "🧬 BLAST Explorer: find similar sequences"),
                        ("app_pages/DNA_RNA_Analyzer.py", "🔬 DNA / RNA Analyzer"),
                        ("app_pages/Protein_Sequence_Explorer.py", "🧪 Protein Sequence Explorer"),
                        ("app_pages/Protein_3D_Structure_Explorer.py", "🌀 Protein 3D Structure Explorer"),
                        ("app_pages/Active_Site_Explorer.py", "🎯 Active Site Explorer")]:
        st.page_link(path, label=label)


def primer_tm(k):
    st.markdown("**PCR primer Tm** (Wallace rule for short primers): Tm = 2 × (A+T) + 4 × (G+C)")
    seq = st.text_input("Primer sequence", "AGCTTGCAGGCATTCGATCG", key=k + "s").upper().replace(" ", "")
    if seq and set(seq) <= set("ATGC"):
        at, gc = seq.count("A") + seq.count("T"), seq.count("G") + seq.count("C")
        st.write(f"Length **{len(seq)}** · GC content **{gc / len(seq) * 100:.0f}%** · Tm **{2*at + 4*gc} °C**")
        st.caption("Good primers: 18-25 bases, 40-60% GC, Tm 52-65 °C.")
    else:
        st.error("Use only A, T, G, C.")


# =====================================================================
# Which tools each domain gets
# =====================================================================
LAB_SET = [("🔬 Virtual microscope", virtual_microscope), ("🌀 Virtual centrifuge", virtual_centrifuge),
           ("🌈 Virtual spectrophotometer", virtual_spectrophotometer), ("🧮 Hemocytometer cell count", hemocytometer),
           ("♨️ Virtual autoclave", virtual_autoclave), ("💧 Dilution calculator", dilution_tool)]
BIO_SET = [("🧪 ORINNCO research tools", orinnco_research_tools), ("🧬 PCR primer Tm", primer_tm),
           ("🔬 Virtual microscope", virtual_microscope), ("🌀 Virtual centrifuge", virtual_centrifuge),
           ("🌈 Virtual spectrophotometer", virtual_spectrophotometer), ("💧 Dilution calculator", dilution_tool)]
CLINICAL = [("❤️ Vital signs checker", vitals_checker), ("⚖️ BMI calculator", bmi_tool), ("💊 Dose calculator", dose_calculator)]
BUSINESS = [("📈 Break-even analysis", break_even), ("🧭 SWOT builder", swot_builder),
            ("🏦 EMI & compound interest", emi_tool), ("📊 Profit & loss", profit_loss)]
CS_SET = [("🔢 Number system converter", number_converter), ("🔌 Logic gate simulator", logic_gates),
          ("📶 Sorting visualiser", sorting_visualizer)]

TOOLS_BY_FIELD = {
    "MBBS": CLINICAL + [("📉 Drug half-life", half_life), ("🔬 Virtual microscope", virtual_microscope)],
    "BDS": CLINICAL[:2] + [("💊 Dose calculator", dose_calculator)],
    "BAMS (Ayurveda)": [("⚖️ BMI calculator", bmi_tool), ("❤️ Vital signs checker", vitals_checker)],
    "BHMS (Homoeopathy)": [("⚖️ BMI calculator", bmi_tool), ("❤️ Vital signs checker", vitals_checker)],
    "BUMS (Unani)": [("⚖️ BMI calculator", bmi_tool), ("❤️ Vital signs checker", vitals_checker)],
    "BSMS (Siddha)": [("⚖️ BMI calculator", bmi_tool)],
    "BNYS (Naturopathy & Yoga)": [("⚖️ BMI calculator", bmi_tool), ("🔥 BMR & calories", bmr_tool)],
    "B.Sc Nursing": CLINICAL + [("💧 IV drip rate", iv_drip)],
    "GNM": CLINICAL + [("💧 IV drip rate", iv_drip)],
    "ANM": [("❤️ Vital signs checker", vitals_checker), ("⚖️ BMI calculator", bmi_tool)],
    "B.Pharm": [("💊 Dose calculator", dose_calculator), ("📉 Drug half-life", half_life), ("💧 Dilution calculator", dilution_tool),
                ("🌈 Virtual spectrophotometer", virtual_spectrophotometer)],
    "D.Pharm": [("💊 Dose calculator", dose_calculator), ("💧 Dilution calculator", dilution_tool)],
    "Pharm.D": [("💊 Dose calculator", dose_calculator), ("📉 Drug half-life", half_life), ("💧 IV drip rate", iv_drip)],
    "BPT (Physiotherapy)": [("⚖️ BMI calculator", bmi_tool), ("❤️ Vital signs checker", vitals_checker)],
    "BOT (Occupational Therapy)": [("⚖️ BMI calculator", bmi_tool)],
    "BMLT (Medical Lab Technology)": LAB_SET,
    "B.Sc Radiology & Imaging": [("☢️ X-ray exposure & inverse square law", xray_tool)],
    "B.Optom (Optometry)": [("👓 Lens power", lens_tool)],
    "B.Sc Nutrition & Dietetics": [("🔥 BMR & calories", bmr_tool), ("⚖️ BMI calculator", bmi_tool)],
    "B.V.Sc & AH (Veterinary)": [("💊 Dose calculator", dose_calculator), ("🔬 Virtual microscope", virtual_microscope)],
    "B.Tech Biotechnology": BIO_SET,
    "B.Sc Biotechnology": BIO_SET,
    "B.Sc Microbiology": [("🔬 Virtual microscope", virtual_microscope), ("♨️ Virtual autoclave", virtual_autoclave),
                          ("🧮 Hemocytometer cell count", hemocytometer), ("💧 Dilution calculator", dilution_tool)],
    "B.Sc Biochemistry": [("🌈 Virtual spectrophotometer", virtual_spectrophotometer), ("💧 Dilution calculator", dilution_tool),
                          ("🧪 ORINNCO research tools", orinnco_research_tools)],
    "B.Sc Genetics": [("🧬 PCR primer Tm", primer_tm), ("🧪 ORINNCO research tools", orinnco_research_tools)],
    "Bioinformatics": [("🧪 ORINNCO research tools", orinnco_research_tools), ("🧬 PCR primer Tm", primer_tm)],
    "B.Sc Forensic Science": [("🔬 Virtual microscope", virtual_microscope), ("🧬 PCR primer Tm", primer_tm)],
    "B.Sc Life Sciences (Zoology / Botany)": [("🔬 Virtual microscope", virtual_microscope)],
    "Computer Science (CSE)": CS_SET,
    "AI & Data Science": [("📶 Sorting visualiser", sorting_visualizer), ("🔢 Number system converter", number_converter)],
    "Information Technology (IT)": CS_SET,
    "Electronics & Communication (ECE)": [("⚡ Ohm's law & resistors", ohms_law), ("🔌 Logic gate simulator", logic_gates),
                                          ("🔢 Number system converter", number_converter)],
    "Electrical (EE)": [("⚡ Ohm's law & resistors", ohms_law)],
    "Mechanical": [("🧱 Stress & strain", stress_strain)],
    "Civil": [("🏠 Floor plan designer", floor_plan_designer), ("🌉 Beam bending moment", beam_tool), ("🧱 Stress & strain", stress_strain)],
    "Biomedical Engineering": [("⚡ Ohm's law & resistors", ohms_law), ("❤️ Vital signs checker", vitals_checker)],
    "Architecture (B.Arch)": [("🏠 Floor plan designer", floor_plan_designer), ("🌉 Beam bending moment", beam_tool)],
    "Design (B.Des)": [("🏠 Floor plan designer", floor_plan_designer)],
    "BCA (Computer Applications)": CS_SET,
    "B.Com / CA / CS / CMA": BUSINESS,
    "BBA / MBA (Management)": BUSINESS,
    "Hotel Management": [("📈 Break-even analysis", break_even), ("📊 Profit & loss", profit_loss)],
    "B.Sc Agriculture": [("💧 Dilution calculator", dilution_tool), ("📈 Break-even analysis", break_even)],
}


def render_domain_tools(field_name):
    from core.billing import lock_label, render_locked, tool_locked  # PRO_GATE
    from core.edu_tools2 import EXTRA_TOOLS
    from core.lab3d import tools_for
    tools = tools_for(field_name, TOOLS_BY_FIELD.get(field_name, []), EXTRA_TOOLS.get(field_name, []))
    if not tools:
        st.info("Interactive tools for this domain are coming soon. Meanwhile, try the Student Learning Hub.")
        st.page_link("student_hub.py", label="🎓 Student Learning Hub")
        return
    st.caption("🧪 These are learning SIMULATIONS. Real machines and methods differ: always follow your lab manual, "
               "teacher or supervisor.")
    names = [t[0] for t in tools]
    choice = st.radio("Tool", names, format_func=lambda n, _t=dict(tools): lock_label(n, _t[n]), horizontal=True, key="tool_pick_" + field_name, label_visibility="collapsed")
    fn = dict(tools)[choice]
    if tool_locked(fn):  # PRO_GATE
        with st.container(border=True):
            st.subheader(choice)
            render_locked(choice)
        return
    with st.container(border=True):
        st.subheader(choice)
        fn("t_" + field_name + "_" + fn.__name__ + "_")
