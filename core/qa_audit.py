"""🔎 QA Audit Mode: a filled run log hides 3 deviations. The student clicks a row, picks the reason and flags it.
The habits come from ALCOA+ data-integrity principles. This is practice, not a compliance certification."""
import json

import streamlit as st

from core.troubleshoot import group_of

REASONS = {
    "expired_cal": "Expired calibration",
    "expired_reagent": "Expired reagent or standard",
    "missing_blank": "Missing blank or control",
    "overwrite": "Manual overwrite / audit trail gap",
    "late_entry": "Entry not made at the time of the work",
    "no_name": "Work not linked to one person",
    "sop_limit": "Result or setting outside the SOP limit",
}

# rows: (time UTC, step, entry, recorded by). bad: {row number: (reason, why it matters)}
CASES = {
    "hplc": [
        {"title": "Caffeine assay by HPLC", "date": "2026-12-14",
         "sop": ["Calibration must be valid on the day of the run.", "Degas the mobile phase and equilibrate until the baseline is flat.",
                 "Inject one blank before the standards.", "System suitability: RSD of 5 standard injections 2.0% or less.",
                 "A changed result needs the old value, the reason, a name and a time."],
         "rows": [("08:30", "Instrument check", "ORIN-HPLC-01, calibration due 2026-11-30", "A. Rao"),
                  ("08:40", "Mobile phase", "Water : methanol 60 : 40, filtered 0.45 µm, degassed 15 min, expiry 2026-12-20", "A. Rao"),
                  ("08:55", "Equilibration", "1.0 mL/min for 30 min, baseline flat", "A. Rao"),
                  ("09:30", "First injection", "Standard 1, 10 µL. No injection recorded before it", "A. Rao"),
                  ("10:20", "System suitability", "5 standard injections, RSD 0.8%", "A. Rao"),
                  ("10:35", "Sample injection", "Sample S-014, 10 µL, retention time 4.2 min", "A. Rao"),
                  ("10:50", "Integration", "Peak area 15230 replaced by 16890. No reason or old chromatogram kept", "A. Rao"),
                  ("11:10", "Shutdown", "Column washed 30 min, stored in methanol", "A. Rao")],
         "bad": {1: ("expired_cal", "Calibration ended on 2026-11-30, two weeks before the run, so the readings cannot be trusted."),
                 4: ("missing_blank", "Without a blank first, carry-over or a dirty mobile phase could be counted as sample."),
                 7: ("overwrite", "The original value must stay readable, with who changed it, when and why.")}},
        {"title": "Paracetamol tablet assay by HPLC", "date": "2026-12-16",
         "sop": ["Calibration must be valid on the day of the run.", "Use standards before their expiry date.",
                 "Inject one blank before the standards.", "System suitability: RSD of 5 standard injections 2.0% or less.",
                 "Every entry carries the name of the person who did the work."],
         "rows": [("07:50", "Instrument check", "ORIN-HPLC-01, calibration due 2027-02-28", "M. Silva"),
                  ("08:05", "Mobile phase", "Buffer : methanol 75 : 25, filtered 0.45 µm, degassed 15 min", "M. Silva"),
                  ("08:20", "Reference standard", "Paracetamol RS, expiry 2026-10-31", "M. Silva"),
                  ("09:00", "Blank injection", "Mobile phase, 10 µL, no peaks", "M. Silva"),
                  ("09:50", "System suitability", "5 standard injections, RSD 4.6%. Run continued", "M. Silva"),
                  ("10:10", "Sample injection", "Sample T-102, 10 µL, retention time 3.6 min", "Lab user (shared login)"),
                  ("10:40", "Result", "98.7% of label claim, chromatogram file saved", "M. Silva")],
         "bad": {3: ("expired_reagent", "An expired standard may have lost strength, so every result calculated from it is doubtful."),
                 5: ("sop_limit", "RSD 4.6% is above the 2.0% limit. The run should stop until the cause is found."),
                 6: ("no_name", "A shared login does not show who did the work, so the entry is not attributable.")}},
    ],
    "uvvis": [
        {"title": "Protein by Bradford assay, 595 nm", "date": "2026-12-10",
         "sop": ["Calibration must be valid on the day of the run.", "Zero with a reagent blank before reading standards.",
                 "Write each reading when it is taken.", "Standard curve R² must be 0.990 or more.",
                 "A changed result needs the old value, the reason, a name and a time."],
         "rows": [("09:00", "Instrument check", "ORIN-UV-01, calibration due 2027-01-15", "L. Chen"),
                  ("09:10", "Wavelength", "Set to 595 nm after 20 min warm-up", "L. Chen"),
                  ("09:15", "Zero", "Not done. Readings started with standard 1", "L. Chen"),
                  ("09:40", "Standard curve", "5 standards, 0.1 to 1.0 mg/mL, R² = 0.996", "L. Chen"),
                  ("09:55", "Sample P-07", "Absorbance 0.412. Entry written on 2026-12-12 from memory", "L. Chen"),
                  ("10:05", "Sample P-08", "Absorbance 0.388 changed to 0.460 with correction fluid", "L. Chen"),
                  ("10:20", "Clean-up", "Cuvettes rinsed, instrument switched off", "L. Chen")],
         "bad": {3: ("missing_blank", "Without zeroing on a reagent blank, the colour of the reagent is counted as protein."),
                 5: ("late_entry", "Data must be written when the work is done. A value from memory two days later is not reliable."),
                 6: ("overwrite", "Correction fluid hides the original value. Strike it once, then add the reason, name and time.")}},
        {"title": "DNA purity, 260 / 280 nm", "date": "2026-12-18",
         "sop": ["Calibration must be valid on the day of the run.", "Use a quartz cuvette and zero with the same buffer as the sample.",
                 "Report absorbance only between 0.1 and 1.0. Dilute if it is higher.", "Use buffers before their expiry date."],
         "rows": [("13:00", "Instrument check", "ORIN-UV-01, calibration due 2026-12-01", "S. Khan"),
                  ("13:10", "Buffer", "TE buffer pH 8.0, expiry 2026-09-30", "S. Khan"),
                  ("13:20", "Zero", "TE buffer in a quartz cuvette, 0.000 at 260 nm and 280 nm", "S. Khan"),
                  ("13:30", "Sample D-21", "A260 = 0.520, A280 = 0.284, ratio 1.83", "S. Khan"),
                  ("13:40", "Sample D-22", "A260 = 2.870, reported without dilution", "S. Khan"),
                  ("13:55", "Clean-up", "Quartz cuvette rinsed with water, stored dry", "S. Khan")],
         "bad": {1: ("expired_cal", "Calibration ended on 2026-12-01, so wavelength and absorbance accuracy are not proven."),
                 2: ("expired_reagent", "An expired buffer can be contaminated and absorb UV light itself."),
                 5: ("sop_limit", "2.870 is far above the 1.0 limit, where very little light reaches the detector. Dilute and read again.")}},
    ],
    "pcr": [
        {"title": "HBB gene PCR, 30 cycles", "date": "2026-12-15",
         "sop": ["Block temperature check must be valid on the day of the run.", "Every run has a no-template control (NTC) and a positive control.",
                 "Annealing for this primer pair: 55 °C, allowed 53 to 57 °C.", "Use enzymes and primers before their expiry date.",
                 "Every entry carries the name of the person who did the work."],
         "rows": [("08:45", "Instrument check", "ORIN-PCR-01, temperature check due 2027-03-01", "J. Okafor"),
                  ("09:00", "Master mix", "Buffer, dNTPs, primers, Taq, water. Taq expiry 2026-08-31", "J. Okafor"),
                  ("09:20", "Plate layout", "Samples 1 to 6 and a positive control. NTC: none", "J. Okafor"),
                  ("09:30", "Program", "95 °C 30 s, 64 °C 30 s, 72 °C 45 s, 30 cycles", "J. Okafor"),
                  ("11:15", "Run end", "All 30 cycles complete, held at 4 °C", "J. Okafor"),
                  ("11:40", "Gel", "2% agarose, ladder lane clear, image file saved", "J. Okafor")],
         "bad": {2: ("expired_reagent", "Old Taq may be weak, so a missing band could be an enzyme problem and not a true negative."),
                 3: ("missing_blank", "Without a no-template control, contamination cannot be told apart from a true band."),
                 4: ("sop_limit", "64 °C is above the allowed 53 to 57 °C, so primers may not bind.")}},
        {"title": "Bacterial 16S PCR", "date": "2026-12-17",
         "sop": ["Block temperature check must be valid on the day of the run.", "Every run has a no-template control (NTC) and a positive control.",
                 "Annealing for this primer pair: 55 °C, allowed 53 to 57 °C.", "Write each entry when the work is done.",
                 "A changed result needs the old value, the reason, a name and a time."],
         "rows": [("10:00", "Instrument check", "ORIN-PCR-01, temperature check due 2026-10-15", "E. Garcia"),
                  ("10:15", "Master mix", "Buffer, dNTPs, primers, Taq, water. All expiry dates in 2027", "E. Garcia"),
                  ("10:30", "Plate layout", "Samples 1 to 4, positive control and NTC", "E. Garcia"),
                  ("10:40", "Program", "95 °C 30 s, 55 °C 30 s, 72 °C 90 s, 30 cycles", "E. Garcia"),
                  ("12:50", "Gel", "Bands near 1500 bp in samples 1 to 4, NTC empty. Entry written 2026-12-20", "E. Garcia"),
                  ("13:00", "Result sheet", "Sample 3 changed from 'negative' to 'positive'. No reason given", "E. Garcia")],
         "bad": {1: ("expired_cal", "The temperature check was overdue by two months, so the real block temperature is not known."),
                 5: ("late_entry", "The gel was run on 2026-12-17 but recorded three days later. Records are made at the time of the work."),
                 6: ("overwrite", "A changed result with no reason, name or time breaks the audit trail.")}},
    ],
}


def has_cases(mid):
    return group_of(mid) in CASES


def grade(case, flags):
    """flags: {row: reason}. Full marks for the right row and reason, half for the row alone; a wrong flag costs 10."""
    bad = case["bad"]
    right = [r for r in bad if flags.get(r) == bad[r][0]]
    row_only = [r for r in bad if r in flags and flags[r] != bad[r][0]]
    missed = [r for r in bad if r not in flags]
    false = [r for r in flags if r not in bad]
    points = (len(right) + 0.5 * len(row_only)) / len(bad) * 100 - 10 * len(false)
    return {"score": max(0, round(points)), "right": right, "row_only": row_only, "missed": missed, "false": false}


def findings(case, flags):
    """Table rows for the result screen and the PDF."""
    out = []
    for r in sorted(set(case["bad"]) | set(flags)):
        given = REASONS.get(flags.get(r), "Not flagged")
        if r in case["bad"]:
            reason, why = case["bad"][r]
            state = "Found" if flags.get(r) == reason else "Row found, wrong reason" if r in flags else "Missed"
            out.append({"Row": r, "Result": state, "Your reason": given, "Correct reason": REASONS[reason], "Why it matters": why})
        else:
            out.append({"Row": r, "Result": "Not a deviation", "Your reason": given, "Correct reason": "-",
                        "Why it matters": "This entry follows the SOP."})
    return out


def report(machine_name, case, flags, result):
    from core.glp import glp_rows
    from core.pdf_export import Doc, user_name
    doc = Doc(f"{machine_name} · QA audit practice", case["title"], kind="QA AUDIT PRACTICE", user=user_name())
    doc.h("SOP / GLP record").kv(glp_rows(machine_name, "Audit", user_name(), sample=case["title"]))
    doc.h("Score").kv([("Score", f"{result['score']}%"), ("Deviations found", f"{len(result['right'])} of {len(case['bad'])}"),
                       ("Wrong flags", str(len(result["false"])))])
    doc.h("Run log").table([dict(zip(("Row", "Time (UTC)", "Step", "Entry", "Recorded by"), (i, *r))) for i, r in enumerate(case["rows"], 1)],
                           ["Row", "Time (UTC)", "Step", "Entry", "Recorded by"], widths=[11, 20, 33, 86, 32])
    if doc.pdf.get_y() > 190:  # keep the heading and its table together
        doc.pdf.add_page()
    cols = ["Row", "Result", "Your reason", "Correct reason", "Why it matters"]
    doc.h("Findings").table(findings(case, flags), cols, widths=[11, 27, 36, 36, 72])
    return doc.note("Practice log with invented names and data, based on ALCOA+ data-integrity principles. It is not a compliance certificate.")


def render(m):
    cases = CASES[group_of(m["id"])]
    k = f"qa_{m['id']}"
    i = st.session_state.get(f"{k}_i", 0) % len(cases)
    c = cases[i]
    flags = st.session_state.setdefault(f"{k}_flags_{i}", {})
    done = st.session_state.get(f"{k}_done_{i}")
    st.markdown(f"#### 🔎 QA Audit Mode: {m['name']}")
    st.caption("You are the auditor. This run log hides **3 deviations**. Select a row, choose the reason and press Flag Deviation. "
               "Based on ALCOA+ data-integrity principles. Names and data are invented for practice.")
    st.markdown(f"**Log {i + 1} of {len(cases)}: {c['title']}** · run date {c['date']}")
    with st.expander("📋 SOP rules for this run", expanded=True):
        st.markdown("\n".join(f"- {x}" for x in c["sop"]))
    rows = [{"Row": n, "Time (UTC)": t, "Step": s, "Recorded by": w, "Entry": e,
             "Flag": "🚩 " + REASONS[flags[n]] if n in flags else ""} for n, (t, s, e, w) in enumerate(c["rows"], 1)]
    if done:
        st.dataframe(rows, hide_index=True, width="stretch")
        a, b, d = st.columns(3)
        a.metric("Score", f"{done['score']}%")
        b.metric("Deviations found", f"{len(done['right'])} of {len(c['bad'])}")
        d.metric("Wrong flags", len(done["false"]))
        icon = {"Found": "✅", "Missed": "❌", "Row found, wrong reason": "🟡", "Not a deviation": "⚪"}
        for f in findings(c, flags):
            answer = "" if f["Correct reason"] in ("-", f["Your reason"]) else f" Correct reason: **{f['Correct reason']}**."
            st.markdown(f"{icon[f['Result']]} **Row {f['Row']} · {f['Result']}.** You: {f['Your reason']}.{answer} {f['Why it matters']}")
        from core.pdf_export import download
        x, y, z = st.columns(3)
        download("⬇️ Audit report (PDF)", lambda: report(m["name"], c, dict(flags), done), f"ORINNCO_{m['id']}_qa_audit.pdf",
                 key=f"{k}_pdf_{i}", container=x, use_container_width=True)
        if y.button("🔁 Try this log again", key=f"{k}_again", use_container_width=True):
            st.session_state.pop(f"{k}_done_{i}", None)
            st.session_state[f"{k}_flags_{i}"] = {}
            st.rerun(scope="fragment")
        if z.button("Next log ▶", key=f"{k}_next", use_container_width=True):
            st.session_state[f"{k}_i"] = i + 1
            st.rerun(scope="fragment")
        return
    event = st.dataframe(rows, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", key=f"{k}_table_{i}")
    picked = event.selection.rows[0] + 1 if event.selection.rows else None
    if picked:
        t, s, e, w = c["rows"][picked - 1]
        st.info(f"**Row {picked} · {t} UTC · {s}** (recorded by {w})  \n{e}")
    left, right = st.columns([3, 1], vertical_alignment="bottom")
    label = f"Reason for row {picked}: {c['rows'][picked - 1][1]}" if picked else "Reason (select a row in the log first)"
    reason = left.selectbox(label, list(REASONS), format_func=REASONS.get, index=None, key=f"{k}_reason_{i}", disabled=not picked)
    if right.button("🚩 Flag Deviation", key=f"{k}_flag", disabled=not (picked and reason), use_container_width=True):
        flags[picked] = reason
        st.rerun(scope="fragment")
    for n in sorted(flags):
        a, b = st.columns([5, 1], vertical_alignment="center")
        a.markdown(f"🚩 Row {n}, {c['rows'][n - 1][1]}: **{REASONS[flags[n]]}**")
        if b.button("Remove", key=f"{k}_rm_{i}_{n}"):
            flags.pop(n)
            st.rerun(scope="fragment")
    if st.button("✅ Submit audit", type="primary", key=f"{k}_submit", disabled=not flags):
        res = grade(c, flags)
        st.session_state[f"{k}_done_{i}"] = res
        try:
            from core.college import log_activity
            log_activity("qa_audit", m["id"], json.dumps({"case": i, "s": res["score"]}))
        except Exception:
            pass
        st.rerun(scope="fragment")
