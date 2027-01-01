"""Virtual Laboratory: a page with every lab machine (lab_tools.py) and one page per machine (machine_page.py).

Search a machine, open its page, see its 3D model with a step-by-step tutor, run a virtual test,
see the result and save it. Each machine also has a tutorial (when, what, how much, for whom,
why), details and specifications, and a buy / enquiry form (Laboratory Equipment Directory).
"""
import hashlib
import json
import logging
import time
import uuid

import pandas as pd
import streamlit as st

from core import keep_place, labtools_3d, labtools_store as store
from core import labtools_sim as sim
from core import labtools_sim2, labtools_sim3  # noqa: F401  (register test kinds)
from core.labdata import BY_ID, CATEGORIES, MACHINES, search
from core.labtools_practical import conclusion, practical, record_text
from core.labtools_tests import tests_for

log = logging.getLogger("orinnco.lab")

PAGE, MACHINE_PAGE = "lab_tools.py", "machine_page.py"
PARAM = "machine"  # the open machine is in the address, so a refresh or a shared link opens the same one
BACK = "lab_back"
GROUP = "lab_group_open"

CSS = """
<style>
.st-key-orinnco_labtools { align-items: center !important; margin: 0 0 4px; width: 250px !important; }
.st-key-orinnco_labtools > div { width: 250px !important; }
.st-key-orinnco_labtools button {
    box-sizing: border-box !important; width: 250px !important; min-width: 250px !important; max-width: 250px !important;
    height: 36px !important; min-height: 36px !important; max-height: 36px !important;
    border-radius: 999px !important; padding: 4px 12px !important;
    font-size: 0.875rem !important; line-height: 1.2 !important; white-space: nowrap !important;
    background: linear-gradient(90deg, #0e7490, #6d28d9) !important; color: #fff !important; font-weight: 700 !important;
    border: 1px solid rgba(125,211,252,0.6) !important; box-shadow: 0 4px 18px rgba(56,189,248,0.35);
}
.lab-hero { padding: 24px 28px; border-radius: 18px; margin-bottom: 16px; color: #eef6ff; border: 1px solid #315078;
    background: linear-gradient(120deg, #0b1022, #12345a 60%, #312e81); }
.lab-hero .k { letter-spacing: .14em; font-size: .75rem; color: #7dd3fc; font-weight: 700; }
.lab-hero h1 { font-size: clamp(1.5rem, 4vw, 2rem); margin: 0 0 8px; padding: 0; color: #fff; }
.lab-hero p { color: #d5e8ff; margin: 0; }
[class*="st-key-lab_group_"] button { min-height: 128px !important; border-radius: 14px !important; padding: 12px 16px !important;
    border: 1px solid rgba(56,189,248,.35) !important; color: #fff !important;
    background: linear-gradient(135deg, rgba(23,39,71,.92), rgba(36,28,67,.92)) !important; }
[class*="st-key-lab_group_"] button:hover { border-color: #7dd3fc !important; box-shadow: 0 8px 22px rgba(56,189,248,.22) !important; }
[class*="st-key-lab_group_"] button[kind="primary"] { border-color: #22d3ee !important;
    background: linear-gradient(135deg, #0e7490, #6d28d9) !important; }
[class*="st-key-lab_group_"] button p { white-space: normal !important; line-height: 1.45 !important; }
[class*="st-key-labgrid"] { gap: 8px !important; padding: 0 0 10px 14px; border-left: 2px solid rgba(34,211,238,.5); }
[class*="st-key-labgrid"] button { min-height: 44px !important; line-height: 1.2 !important; }
[class*="st-key-labgrid"] button p { white-space: normal !important; }
.lab-chip { display:inline-block; margin:2px 6px 2px 0; padding:2px 10px; border-radius:999px; background:#13203d;
    border:1px solid #2b3550; color:#bae6fd; font-size:0.8rem; }
.lab-chip.main { background:#0f3d2a; border-color:#22c55e; color:#bbf7d0; }
.lab-svg { margin: 6px 0 4px; }
.lab-kv b { color:#7dd3fc; }
</style>
"""


TASK = "_lab_college_task"   # the college task the student pressed "Start" for
STUDENT_HOME = "institutional.py"


def render_button():
    """The 'Virtual Laboratory' button just below the header. It opens the page with every machine."""
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="orinnco_labtools"):
        if st.button(f"🔬 Virtual Laboratory · {len(MACHINES)} machines", key="open_labtools"):
            from core.topbar import open_target
            open_target(("page", PAGE))


def open_machine(mid, back=PAGE, task=None):
    """Go to one machine's own page. back: the page its back button returns to. task: the college task to do there."""
    from core.topbar import open_target
    st.session_state[TASK] = {"mid": mid, "task": str(task)} if task else None
    st.session_state[BACK] = back
    st.session_state["_lab_seen"] = True
    st.session_state.pop(GROUP, None)  # back on the list, every group is closed again
    open_target(("machine", mid))


def _activity(kind, mid=None, detail=None, once=False):
    """Record what the student did, for their college's dashboard (never stops the lab)."""
    try:
        from core.college import log_activity
        log_activity(kind, mid, detail, once_per_session=once)
    except Exception:
        pass


def _credits_left():
    """Free lab credits left this month, or None for unlimited (any plan, or while everything is free)."""
    try:
        from core.billing import lab_credits_left
        return lab_credits_left()
    except Exception:
        return None


def _chips(m):
    out = [f'<span class="lab-chip main">Most used in {m["domains"][0]}</span>'] + [f'<span class="lab-chip">{d}</span>' for d in m["domains"][1:]]
    return "".join(out)


# ---------------- the page with every machine ----------------
INTRO = {
    "General Laboratory Equipment": "Everyday machines of every lab: heating, cooling, weighing, mixing and sterilising.",
    "Microscopy and Imaging Instruments": "See cells, tissues and surfaces, from the light microscope to the electron microscope.",
    "Centrifugation Instruments": "Separate blood, cells and molecules by spinning.",
    "Spectroscopy and Analytical Instruments": "Measure and identify substances with light and mass.",
    "Chromatography Instruments": "Separate a mixture into its parts.",
    "Molecular Biology and Biotechnology Instruments": "Copy, separate and read DNA, RNA and protein.",
    "Microbiology Instruments": "Grow, count and identify microbes safely.",
    "Clinical Biochemistry and Diagnostic Instruments": "Test blood and other patient samples.",
    "Food Science and Food Testing Instruments": "Check the quality and safety of food.",
    "Bioprocess and Industrial Biotechnology Equipment": "Grow cells and recover products on a large scale.",
    "Basic Laboratory Apparatus (Glassware & Plasticware)": "The glassware and plasticware behind every experiment.",
    "Medical Diagnostic Devices": "Record and image the human body.",
}


def _buttons(items, group):
    with st.container(key=f"labgrid_{group}"):
        for m in items:
            if st.button(m["name"], key=f"lab_open_{m['id']}", width="stretch"):
                open_machine(m["id"])


def render_catalog():
    """Every machine on one page: a card for each category with its machines as buttons."""
    import html
    pre = st.session_state.pop("lab_tools_query", None)
    if pre:
        st.session_state["lab_q"] = pre
    q = st.text_input("Search", key="lab_q", placeholder="🔎 Search a machine by name: PCR, autoclave, HPLC, pipette ...",
                      label_visibility="collapsed")
    found = search(q, None)
    st.caption(f"{len(found)} of {len(MACHINES)} machines match." if q else "Click a group to see its machines, then click a machine to open its own page.")
    if not found:
        st.info("No machine found. Try another word, for example 'centrifuge' or 'microscope'.")
        return
    if q:
        for k, col in enumerate(st.columns(3)):
            with col:
                _buttons(found[k::3], f"found{k}")
        return
    names = [c for c, _ in CATEGORIES]
    keep_place.bind("group", GROUP, names, None)
    keep_place.save("group", GROUP, None)
    cols, opened = st.columns(3), st.session_state.get(GROUP)
    for n, (cname, icon) in enumerate(CATEGORIES):
        items = [m for m in found if m["category"] == cname]
        if not items:
            continue
        with cols[n % 3]:  # the machines open right below their own button, also on a phone
            is_open = opened == cname
            st.button(f"{icon} **{cname}**  \n:small[{INTRO.get(cname, '')}]  \n{len(items)} machines {'▴' if is_open else '▾'}", key=f"lab_group_{n}", width="stretch",
                      type="primary" if is_open else "secondary", on_click=_toggle_group, args=(cname,))
            if is_open:
                _buttons(items, f"cat{n}")


def _toggle_group(cname):
    """Only one group is open at a time; a second click closes it."""
    st.session_state[GROUP] = None if st.session_state.get(GROUP) == cname else cname


def _widget(p, prefix, mid):
    key = f"{prefix}_{mid}_{p['key']}"
    lab = p["label"] + (f" ({p['unit']})" if p.get("unit") and p["type"] == "slider" else "")
    if p["type"] == "select":
        return st.selectbox(lab, p["options"], index=p["options"].index(p["default"]), key=key, help=p.get("help") or None)
    is_float = any(isinstance(x, float) for x in (p["lo"], p["hi"], p["default"], p["step"]))
    conv = float if is_float else int
    return st.slider(lab, conv(p["lo"]), conv(p["hi"]), conv(p["default"]), conv(p["step"]), key=key, help=p.get("help") or None)


def _settings_lines(params, values):
    out = []
    for p in params:
        v = values.get(p["key"], p["default"])
        out.append(f"{p['label']}: {v}{(' ' + p['unit']) if p['type'] == 'slider' and p.get('unit') else ''}")
    return out


def _show_result(m, rec_key, prefix, pr, submit=True):
    data = st.session_state.get(rec_key)
    if not data:
        st.info("Get ready (step 1), set up the test on the right and press **▶ Run test**. The observation, result and conclusion appear here, and you can save them.")
        return
    res, sample, values = data["res"], data["sample"], data["values"]
    lvl, text = res["verdict"]
    st.markdown(f"#### 📊 Observation and result: {res['headline']}")
    st.caption(f"Test: {data['test']} · Sample: {sample} · Run {data['run']} · {data['time']}")
    {"good": st.success, "warn": st.warning, "bad": st.error}.get(lvl, st.info)(text)
    if res.get("metrics"):
        cols = st.columns(min(4, len(res["metrics"])))
        for k, (a, b) in enumerate(res["metrics"]):
            cols[k % len(cols)].metric(a, b)
    left, right = st.columns([3, 2]) if res.get("svg") and res.get("chart") else (st.container(), st.container())
    if res.get("chart") is not None:
        ch = res["chart"]
        with left:
            st.caption(ch.get("title", ""))
            (st.bar_chart if ch.get("kind") == "bar" else st.line_chart)(ch["data"], height=280)
    if res.get("svg"):
        with right:
            st.markdown(f'<div class="lab-svg">{res["svg"]}</div>', unsafe_allow_html=True)
    if res.get("table"):
        st.markdown("**Observation table**")
        st.dataframe(pd.DataFrame(res["table"]), hide_index=True, width="stretch")
    for n in res.get("notes", []):
        st.caption(f"⚠️ {n}")
    if data.get("skipped"):
        st.caption("⚠️ You started before finishing the preparation: " + ", ".join(data["skipped"]) + ". In a real lab this is a safety or quality mistake.")
    if res.get("explain"):
        st.info(f"💡 {res['explain']}")
    st.markdown(f"**📝 Conclusion:** {conclusion(m, sample, res)}")
    rec = store.result_record(m, sample, values, res)
    rec["created_at"] = data["time"]
    c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
    title = c1.text_input("Result name", value=f"{m['name']} · {data['test']} · {sample}"[:150], key=f"{prefix}_title_{m['id']}", label_visibility="collapsed")
    if c2.button("💾 Save result", key=f"{prefix}_save_{m['id']}", type="primary", use_container_width=True):
        ok, msg = store.save_result(m, sample, dict(values, test=data["test"]), res, title)
        (st.success if ok else st.info)(msg)
        if ok:
            _activity("result_saved", m["id"], title)
    from core.pdf_export import download, lab_doc, data_doc
    concl = conclusion(m, sample, res)
    download("⬇️ Practical record (PDF)", lambda: lab_doc(m["name"], rec, pr, concl, sample), f"ORINNCO_{m['id']}_practical_record.pdf",
             key=f"{prefix}_dl_{m['id']}", container=c3, use_container_width=True)
    ch = res.get("chart")
    if ch is not None and isinstance(ch.get("data"), pd.DataFrame):
        download("⬇️ Data (PDF)", lambda: data_doc(m["name"], ch["data"], sample), f"ORINNCO_{m['id']}_data.pdf",
                 key=f"{prefix}_csv_{m['id']}", container=c4, use_container_width=True)
    elif res.get("table"):
        download("⬇️ Data (PDF)", lambda: data_doc(m["name"], pd.DataFrame(res["table"]), sample), f"ORINNCO_{m['id']}_data.pdf",
                 key=f"{prefix}_csv_{m['id']}", container=c4, use_container_width=True)
    from core.bio_handoff import send_box
    send_box(m, prefix)
    if not submit:
        return
    try:  # a student with homework / classwork on this machine can submit this result to their college
        from core.college_ui import render_submit_box
        render_submit_box(m, data, prefix)
    except ImportError:
        pass


def _prep_panel(m, pr, kp):
    """Step 1 of the practical: aim, requirements and precautions as a checklist. Returns the list of skipped items."""
    st.markdown(f"**🎯 Aim:** {pr['aim']}")
    with st.expander("📦 Step 1 · Get ready: requirements, safety gear and precautions", expanded=True):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Requirements** (tick each item as you collect it)")
            got = [st.checkbox(x, key=f"{kp}_need_{i}") for i, x in enumerate(pr["need"])]
            st.button("✅ Collect everything", key=f"{kp}_all", on_click=_collect_all, args=(kp, len(pr["need"]), len(pr["ppe"])))
        with c2:
            st.markdown("**Safety gear** (put it on)")
            ppe = [st.checkbox(x, key=f"{kp}_ppe_{i}") for i, x in enumerate(pr["ppe"])]
            st.markdown("**⚠️ Precautions**")
            for i, x in enumerate(pr["precautions"], 1):
                st.markdown(f"{i}. {x}")
            read = st.checkbox("I have read and will follow the precautions", key=f"{kp}_read")
        done = sum(got) + sum(ppe) + int(read)
        total = len(got) + len(ppe) + 1
        st.progress(done / total, text=f"Ready: {done} of {total}" + (" · You are ready to start ✅" if done == total else ""))
    skipped = []
    if not all(got):
        skipped.append("not all requirements collected")
    if not all(ppe):
        skipped.append("safety gear not worn")
    if not read:
        skipped.append("precautions not read")
    return skipped


def _collect_all(kp, n_need, n_ppe):
    for i in range(n_need):
        st.session_state[f"{kp}_need_{i}"] = True
    for i in range(n_ppe):
        st.session_state[f"{kp}_ppe_{i}"] = True


def _use_tab(m, prefix):
    tests = tests_for(m)
    labels = [t for t, _ in tests]
    if len(tests) > 1:
        st.markdown(f"**🧪 This machine can perform {len(tests)} tests.** Choose one:")
        ti = st.radio("Test to perform", range(len(tests)), format_func=lambda i: labels[i], key=f"{prefix}_test_{m['id']}",
                      horizontal=True, label_visibility="collapsed")
    else:
        ti = 0
        st.markdown(f"**🧪 Test:** {labels[0]}")
    tlabel, vm = tests[ti]
    setup = sim.setup(vm)
    kp = f"{prefix}_{m['id']}_t{ti}"
    rec_key = f"labres_{m['id']}"
    sample_now = st.session_state.get(f"{kp}_sample") or (setup["samples"][0] if setup["samples"] else "")
    pr = practical(vm, setup, sample_now)
    skipped = _prep_panel(vm, pr, kp)
    st.markdown("**🔧 Step 2 · Operate the machine.** Follow the tutor in 3D (▶ Do next step), set the test on the right and press ▶ Run test.")
    view, form_col = st.columns([3, 2])
    holder = view.empty()
    with form_col:
        with st.form(f"{kp}_form", border=True):
            sample = st.selectbox("Sample / task", setup["samples"], key=f"{kp}_sample")
            values = {p["key"]: _widget(p, kp, "") for p in setup["params"]}
            go = st.form_submit_button("▶ Run test", type="primary", use_container_width=True)
        left = _credits_left()
        if go and left == 0:
            from core.billing import render_out_of_credits
            render_out_of_credits("this test")
            go = False
        elif left is not None:
            from core.billing import render_credit_note
            render_credit_note(left - 1 if go else left)
        if go and skipped:
            st.session_state.pop(rec_key, None)
            st.error("Practical locked: complete every preparation item and confirm the safety precautions before running the test. Missing: " + ", ".join(skipped) + ".")
            go = False
        if go:
            # Ordinary machine tests are practice results only. College assignments
            # use the separate browser-action exam flow below _machine().
            run_no = st.session_state.get(f"labrun_{m['id']}", 0) + 1
            st.session_state[f"labrun_{m['id']}"] = run_no
            res = sim.run_test(vm, sample, values, run_no)
            _activity("test_run", m["id"], f"{tlabel}: {sample} -> {res['headline']}")
            if left is not None:
                from core.billing import note_credit_used
                note_credit_used()
            st.session_state[rec_key] = dict(
                res=res, sample=sample, values=values, test=tlabel, ti=ti, skipped=[],
                machine_id=m["id"], run_id=uuid.uuid4().hex, assessment_source="practice_run",
                prepared=True, time=pd.Timestamp.now("UTC").strftime("%Y-%m-%d %H:%M UTC"), run=run_no
            )
    data = st.session_state.get(rec_key)
    if data and data.get("ti") != ti:
        data = None
    elif data and skipped:
        # A previously generated result is no longer eligible if the student
        # unchecks any required preparation / PPE item before submission.
        data["prepared"] = False
        data["skipped"] = list(skipped)
        st.session_state[rec_key] = data
    with holder.container():
        settings = [f"Test: {tlabel}"] + _settings_lines(setup["params"], data["values"] if data else {p["key"]: p["default"] for p in setup["params"]})
        result = None
        if data:
            r = data["res"]
            result = {"line1": r["headline"][:22], "line2": (r["metrics"][0][1] if r.get("metrics") else "")[:22]}
        labtools_3d.render(vm, setup["steps"], settings=settings, result=result, autoplay=bool(go), height=470,
                           intro=f"Aim: {pr['aim'][:150]}")
    st.markdown("**📊 Step 3 · Observation, result and conclusion**")
    if data:
        _show_result(vm, rec_key, prefix, practical(vm, setup, data["sample"]))
    else:
        _show_result(vm, "__none__", prefix, pr)


def _tutorial_tab(m):
    tests = tests_for(m)
    st.markdown(f"### 🧑‍🏫 How to use the {m['name']}")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**❓ What is it?**  \n{m['principle']}")
        st.markdown(f"**⏰ When to use it?**  \n{m['when']}")
        st.markdown(f"**📏 How much sample?**  \n{m['amount']}")
    with c2:
        st.markdown(f"**👩‍🎓 Who uses it?**  \n{m['who']}")
        st.markdown(f"**💡 Why is it important?**  \n{m['why']}")
        st.markdown("**🧭 Used for**  \n" + "\n".join(f"- {u}" for u in m["uses"]))
    st.markdown(f"#### 🧪 Tests this machine can perform ({len(tests)})")
    for label, vm in tests:
        smp = sim.setup(vm)["samples"]
        st.markdown(f"- **{label}**: " + ", ".join(smp[:6]) + (" …" if len(smp) > 6 else ""))
    names = [t for t, _ in tests]
    ti = st.selectbox("Show the full practical for", range(len(tests)), format_func=lambda i: names[i], key=f"tut_{m['id']}") if len(tests) > 1 else 0
    vm = tests[ti][1]
    setup = sim.setup(vm)
    pr = practical(vm, setup)
    st.markdown(f"#### 🎯 Aim\n{pr['aim']}")
    st.markdown(f"#### 📖 Principle\n{pr['principle']}")
    c1, c2 = st.columns(2)
    c1.markdown("#### 📦 Requirements\n" + "\n".join(f"- {x}" for x in pr["need"]))
    c2.markdown("#### 🥽 Safety gear\n" + "\n".join(f"- {x}" for x in pr["ppe"]))
    st.markdown("#### ⚠️ Precautions\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(pr["precautions"], 1)))
    st.markdown("#### 📝 Procedure")
    n = 0
    for part, items in (("A. Before you start", [(x, "") for x in pr["before"]]), ("B. Operating the machine", [(d["text"], d["why"]) for d in pr["during"]]),
                        ("C. After the test", [(x, "") for x in pr["after"]])):
        st.markdown(f"**{part}**")
        for text, why in items:
            n += 1
            st.markdown(f"{n}. {text}" + (f"  \n<span style='color:#94a3b8'>Why: {why}</span>" if why else ""), unsafe_allow_html=True)
    rec = []
    for p in setup["params"]:
        if p.get("good"):
            rec.append(f"- **{p['label']}:** " + (", ".join(p["good"]) if p["type"] == "select" else f"{p['good'][0]} to {p['good'][1]} {p.get('unit', '')}")
                       + (f" · {p['help']}" if p.get("help") else ""))
    if rec:
        st.markdown("#### ✅ Correct settings and common mistakes")
        st.markdown("\n".join(rec))
    st.markdown("#### 📊 Observation, result and conclusion\nRun the test in the 'Use the machine' tab. The observation table, result and conclusion are filled in for you, and you can download the full practical record.")
    from core.pdf_export import download, lab_doc
    download("⬇️ Download this practical (aim, requirements, precautions, procedure) · PDF", lambda: lab_doc(vm["name"], pr=pr),
             f"ORINNCO_{m['id']}_practical.pdf", key=f"tutdl_{m['id']}_{ti}")


def _about_tab(m):
    st.markdown(f"### 📋 {m['name']}")
    st.markdown(_chips(m), unsafe_allow_html=True)
    st.markdown(f"**Category:** {m['cat_icon']} {m['category']}" + (f" (also in {', '.join(m['also'])})" if m["also"] else ""))
    st.markdown(f"**Working principle:** {m['principle']}")
    st.markdown("**Uses and applications:**\n" + "\n".join(f"- {u}" for u in m["uses"]))
    st.markdown("**Technical specifications (typical):**")
    st.dataframe(pd.DataFrame([{"Specification": s} for s in m["specs"]]), hide_index=True, width="stretch")
    c1, c2 = st.columns(2)
    c1.metric("Estimated price range (India)", m["price"])
    c2.markdown(f"**Manufacturers and suppliers:**  \n{m['makers']}")
    st.caption("Prices are approximate guides for 2026 and change with model, brand and features. They are not quotes.")


def _buy_tab(m, prefix):
    st.markdown(f"### 🛒 Buy or enquire: {m['name']}")
    st.markdown(f"**Estimated price:** {m['price']} · **Brands:** {m['makers']}")
    st.caption("Fill this form and ORINNCO will connect you with verified suppliers for a quote. Your details are only shared with suppliers for this enquiry.")
    kind = st.radio("I am", ["Buyer (student, lab, college, hospital)", "Supplier / manufacturer (list my product)"], key=f"{prefix}_kind_{m['id']}", horizontal=True)
    with st.form(f"{prefix}_enq_{m['id']}", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Your name *")
        email = c2.text_input("Email *")
        phone = c1.text_input("Phone")
        org = c2.text_input("College / lab / company")
        city = c1.text_input("City")
        qty = c2.number_input("Quantity needed" if kind.startswith("Buyer") else "Units you can supply per month", 0, 100000, 1)
        msg = st.text_area("Message", placeholder="Model, budget, delivery time, or product details …", max_chars=1500)
        sent = st.form_submit_button("📨 Send enquiry", type="primary")
    if sent:
        if len(name.strip()) < 2 or "@" not in email:
            st.warning("Please enter your name and a valid email.")
        else:
            try:
                store.save_enquiry({"kind": "buyer" if kind.startswith("Buyer") else "supplier", "machine_id": m["id"], "machine_name": m["name"],
                                    "contact_name": name.strip()[:100], "email": email.strip()[:150], "phone": phone.strip()[:20] or None,
                                    "organisation": org.strip()[:150] or None, "city": city.strip()[:100] or None, "quantity": int(qty), "message": msg.strip() or None})
                st.success("Thank you! Your enquiry was sent. We will contact you soon.")
            except Exception:
                st.error("The enquiry could not be sent right now. Please try again later.")


def _saved_tab(m, prefix):
    rows = store.list_results(m["id"])
    if not st.session_state.get("sb_user"):
        st.info("Sign in to keep results in your account. Results saved now stay only for this session.")
    if not rows:
        st.caption("No saved results for this machine yet. Run a test and press 💾 Save result.")
        return
    for r in rows:
        with st.expander(f"{r.get('title') or r['machine_name']} · {str(r.get('created_at'))[:16]}"):
            st.markdown(f"**Result:** {r['headline']}  \n**Verdict:** {r['verdict']}  \n**Sample:** {r.get('sample') or '-'}")
            if r.get("metrics"):
                st.dataframe(pd.DataFrame(r["metrics"], columns=["Measurement", "Value"]), hide_index=True, width="stretch")
            if r.get("settings"):
                st.caption("Settings: " + ", ".join(f"{k} = {v}" for k, v in r["settings"].items()))
            c1, c2 = st.columns(2)
            from core.pdf_export import download, lab_doc
            download("⬇️ Report (PDF)", lambda r=r: lab_doc(r["machine_name"], rec=r), f"ORINNCO_{r['machine_id']}_{str(r['id'])[:8]}_report.pdf",
                     key=f"{prefix}_rdl_{r['id']}", container=c1)
            if c2.button("🗑️ Delete", key=f"{prefix}_del_{r['id']}"):
                try:
                    store.delete_result(r["id"])
                    st.rerun(scope="fragment")
                except Exception:
                    st.error("Could not delete. Please try again.")


def _safety_mistakes(mistake_events, steps):
    """Working without protection, or a dangerous action. A step in the wrong order ("Not yet. First: ...") is an ordinary
    mistake, also when the text of the right step happens to mention gloves."""
    safety_words = (
        "unsafe", "never ", "danger", "safety", "ppe", "lab coat", "gloves", "goggles",
        "scald", "unbalanced", "high voltage", "hot ", "without gloves", "touch the rotor",
        "touching wires", "while the centrifuge is spinning", "while it is running", "stop the run before"
    )

    def unsafe(e):
        text, i = str(e.get("detail", "")).lower(), e.get("step_index")
        if text.startswith("not yet."):
            return isinstance(i, int) and 0 <= i < len(steps) and steps[i]["act"] == "ppe"
        return any(word in text for word in safety_words)
    return sum(1 for e in mistake_events if unsafe(e))


def _verify_action_assessment(m, ti, events):
    """Validate the browser-reported action sequence against the server's machine protocol."""
    from core import labtools_hands, labtools_sim as sim
    from core.labtools_tests import tests_for

    tests = tests_for(m)
    if ti < 0 or ti >= len(tests):
        return None, "Invalid practical selection."
    test_label, vm = tests[ti]
    setup = sim.setup(vm)
    hands = labtools_hands.hands_data(m["id"], ti)
    steps = hands["steps"]
    if not isinstance(events, list):
        return None, "No machine action record has reached the server yet."

    step_events, mistake_events = [], []
    finish = None
    sample = None
    invalid = None
    for event in events:
        if finish is not None:
            invalid = "The assessment sent events after completion. Restart the assessment."
            break
        if not isinstance(event, dict) or event.get("machine") != m["id"]:
            invalid = "The machine event could not be verified."
            break
        kind = event.get("kind")
        event_sample = event.get("sample")
        if event_sample not in hands["samples"]:
            invalid = "The practical sample is invalid."
            break
        if sample is None:
            sample = event_sample
        elif sample != event_sample:
            invalid = "The sample was changed during the practical. Restart the assessment."
            break
        if kind == "step":
            idx = event.get("step_index")
            if not isinstance(idx, int) or idx != len(step_events) or idx >= len(steps):
                invalid = "The machine actions were not completed in the required order. Restart the assessment."
                break
            if event.get("action") != steps[idx]["act"]:
                invalid = "A machine action did not match the required protocol step."
                break
            if event.get("mistakes") != len(mistake_events):
                invalid = "The action and mistake counters do not match. Restart the assessment."
                break
            step_events.append(event)
        elif kind == "mistake":
            if event.get("mistakes") != len(mistake_events) + 1:
                invalid = "The mistake counter does not match the event log. Restart the assessment."
                break
            mistake_events.append(event)
        elif kind == "finish":
            if finish is not None:
                invalid = "Duplicate assessment completion event."
                break
            finish = event
        else:
            invalid = "Unknown machine assessment event."
            break
    if invalid:
        return None, invalid
    if finish is None:
        wrong = len({e.get("step_index") for e in mistake_events})
        return {"progress": len(step_events), "total": len(steps), "mistakes": len(mistake_events),
                "lost": bool(_safety_mistakes(mistake_events, steps)) or 100 * (len(steps) - wrong) / max(1, len(steps)) < 79.5}, None
    if len(step_events) != len(steps) or finish.get("steps") != len(steps):
        return None, "The practical is incomplete. Every machine action must be performed in sequence."
    if finish.get("mistakes") != len(mistake_events):
        return None, "The assessment event log is incomplete. Restart and repeat the practical."
    elapsed = int(finish.get("elapsed") or 0)
    if elapsed < max(10, len(steps) * 2):
        return None, "The practical was completed too quickly to verify. Restart and perform each action carefully."

    previous_elapsed = None
    for step_event in step_events:
        try:
            current_elapsed = int(step_event.get("elapsed", 0))
        except (TypeError, ValueError):
            return None, "The machine timing record is invalid."
        if previous_elapsed is not None and current_elapsed < previous_elapsed + 1:
            return None, "Machine actions were entered too quickly. Restart and perform each step carefully."
        previous_elapsed = current_elapsed

    values = finish.get("settings")
    if not isinstance(values, dict):
        return None, "The machine settings could not be verified."
    target = hands["targets"].get(sample, {})
    accuracy = 100
    step_mistakes = {e.get("step_index") for e in mistake_events}
    accuracy = round(100 * (len(steps) - len(step_mistakes.intersection(set(range(len(steps)))))) / max(1, len(steps)))
    for param in hands["params"]:
        key = param["key"]
        actual, expected = values.get(key), target.get(key)
        if param["type"] == "select":
            if actual != expected:
                return None, f"Incorrect setting: {param['label']}. Match the sample protocol and restart the assessment."
        else:
            try:
                tolerance = max(float(param.get("step") or 1), (float(param["hi"]) - float(param["lo"])) * 0.015) + 1e-9
                if abs(float(actual) - float(expected)) > tolerance:
                    return None, f"Incorrect setting: {param['label']}. Match the sample protocol and restart the assessment."
            except (TypeError, ValueError):
                return None, f"Could not verify the {param['label']} setting."

    safety_mistakes = _safety_mistakes(mistake_events, steps)
    if accuracy < 80 or safety_mistakes:
        return {"progress": len(steps), "total": len(steps), "accuracy": accuracy,
                "mistakes": len(mistake_events), "safety_mistakes": safety_mistakes,
                "elapsed": elapsed}, "Assessment not passed. You need at least 80% accuracy and zero safety mistakes. Restart to try again."

    return {
        "test_label": test_label, "vm": vm, "setup": setup, "sample": sample, "values": values,
        "accuracy": accuracy, "steps_total": len(steps), "steps_completed": len(step_events),
        "mistakes": len(mistake_events), "safety_mistakes": safety_mistakes,
        "elapsed": elapsed, "event_log": [
            {"step": int(e.get("step_index", -1)) + 1, "action": str(e.get("action", ""))}
            for e in step_events
        ],
    }, None


def _assigned_practical(m, prefix, tasks):
    """College students with an open task must use the action-verified assessment flow."""
    from core import labtools_hands, labtools_sim as sim
    from core.college_ui import _due_text
    from core.labtools_practical import practical

    labels = [
        f"{a.get('title') or 'Practical'} · {_due_text(a)}"
        for a, _submission in tasks
    ]
    wanted = (st.session_state.get(TASK) or {}).get("task")
    chosen = st.selectbox("Assigned practical", range(len(tasks)), format_func=labels.__getitem__,
                          index=next((i for i, (a, _s) in enumerate(tasks) if str(a["id"]) == wanted), 0),
                          key=f"{prefix}_assigned_task_{m['id']}") if len(tasks) > 1 else 0
    assignment = tasks[chosen][0]
    st.markdown(f"**Assigned by your college:** {assignment.get('title') or 'Machine practical'}")
    st.info("**How to submit:** 1. Press the action buttons in the machine window in the order written below, and set the machine as the protocol "
            "card says. 2. When every step is done, **📤 Submit to my college** appears right under the machine window. 3. Press it.\n\n"
            "To pass: at least 80% correct steps and no safety mistake. You can restart as often as you like.")
    nonce_key = f"{prefix}_assessment_nonce_{assignment['id']}"
    if nonce_key not in st.session_state:
        st.session_state[nonce_key] = 0
    if st.button("↻ Restart assessment", key=f"{prefix}_assessment_restart_{assignment['id']}"):
        st.session_state[nonce_key] += 1
        st.session_state.pop(f"labres_{m['id']}", None)
        st.rerun()
    with st.expander("📖 Steps in the right order", expanded=True):
        shown = int(st.session_state.get(f"{prefix}_{assignment['id']}_{st.session_state[nonce_key]}_hands_test_{m['id']}") or 0)
        labels_of = labtools_hands.action_labels()
        st.markdown("\n".join(f"{i}. **{labels_of.get(s['act'], s['act'])}**: {s['text']}" for i, s in enumerate(labtools_hands.hands_data(m["id"], shown)["steps"], 1)))
    attempt = labtools_hands.render(
        m, f"{prefix}_{assignment['id']}_{st.session_state[nonce_key]}",
        assessment=True
    )
    events = attempt.get("events", []) if isinstance(attempt, dict) else []
    ti = int(attempt.get("test_index", 0)) if isinstance(attempt, dict) else 0
    verified, error = _verify_action_assessment(m, ti, events)
    if error:
        st.warning(error)
        if verified and verified.get("progress") is not None:
            st.caption(f"Verified machine actions: {verified['progress']} / {verified['total']}")
        return
    if not verified or verified.get("progress") is not None:
        progress = verified.get("progress", 0) if verified else 0
        total = verified.get("total", 0) if verified else 0
        st.progress(progress / total if total else 0, text=f"📤 Submit opens after the last step · {progress} of {total or '-'} steps done")
        if verified and verified.get("lost"):
            st.warning("There are too many mistakes, or a safety mistake, in this attempt, so it cannot be submitted. "
                       "Press **↻ Restart assessment** above and try again.")
        return

    event_fingerprint = hashlib.sha256(
        json.dumps(events, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    rec_key = f"labres_{m['id']}"
    current_record = st.session_state.get(rec_key) or {}
    if current_record.get("assessment_fingerprint") != event_fingerprint:
        run_key = f"labrun_{m['id']}"
        run_no = st.session_state.get(run_key, 0) + 1
        st.session_state[run_key] = run_no
        result = sim.run_test(verified["vm"], verified["sample"], verified["values"], run_no)
        st.session_state[rec_key] = dict(
            res=result, sample=verified["sample"], values=verified["values"],
            test=verified["test_label"], ti=ti, skipped=[], machine_id=m["id"],
            assignment_id=assignment["id"], assessment_fingerprint=event_fingerprint,
            run_id=uuid.uuid4().hex, assessment_source="browser_action_exam_verified",
            prepared=True, time=pd.Timestamp.now("UTC").strftime("%Y-%m-%d %H:%M UTC"),
            run=run_no, assessment={
                "steps_verified": True, "accuracy": verified["accuracy"],
                "steps_total": verified["steps_total"], "steps_completed": verified["steps_completed"],
                "mistakes": verified["mistakes"], "safety_mistakes": verified["safety_mistakes"],
                "missed_steps": 0, "elapsed": verified["elapsed"], "event_log": verified["event_log"],
            }
        )
    st.success(f"Practical passed · {verified['accuracy']}% accuracy · {verified['steps_completed']} / {verified['steps_total']} actions · no safety violations.")
    from core.college_ui import render_submit_box
    if st.session_state.get("_lab_shown_submit") != event_fingerprint:   # once: bring the button into view
        st.session_state["_lab_shown_submit"] = event_fingerprint
        st.html(f"<script>/* {event_fingerprint[:12]} */ setTimeout(() => {{ const b = document.querySelector('[class*=\"_cp_submit_\"]'); "
                "if (b) b.scrollIntoView({block: 'center', behavior: 'smooth'}); }, 600);</script>", unsafe_allow_javascript=True)
    render_submit_box(m, st.session_state[rec_key], prefix)   # first thing under the machine, before the long result
    _show_result(m, rec_key, prefix, practical(verified["vm"], verified["setup"], verified["sample"]), submit=False)


def _task_notice(m, prefix, tasks):
    """Above the ordinary machine page: homework on this machine that was sent in but is not graded yet."""
    from core import college as C
    if st.session_state.pop("_college_sent", None) == m["id"]:
        st.success("🎉 Submitted. Your teacher can see this result now.")
    for a, s in tasks:
        with st.container(border=True):
            st.markdown(f"✅ **{a['title']}** was submitted on {C.ist(s['submitted_at'])} and waits for your teacher. "
                        "Tests you run below are for practice only.")
            x, y = st.columns(2)
            if x.button("🔁 Do it again and replace my submission", key=f"{prefix}_again_{a['id']}", width="stretch"):
                st.session_state[TASK] = {"mid": m["id"], "task": str(a["id"])}
                key = f"{prefix}_assessment_nonce_{a['id']}"
                st.session_state[key] = st.session_state.get(key, 0) + 1
                st.session_state.pop(f"labres_{m['id']}", None)
                st.rerun()
            if y.button("🎓 Back to Student Dashboard", key=f"{prefix}_home_{a['id']}", width="stretch"):
                from core.topbar import open_target
                open_target(("page", STUDENT_HOME))


def _machine(mid, prefix):
    m = BY_ID[mid]
    # Students with an active college task are routed into the server-verified assessment.
    # The ordinary machine/demo tabs are not rendered for that assignment.
    tasks = []
    try:
        from core import college as C
        if C.is_student_member(C.my_membership() if C.ready() else None):
            _college, tasks = C.open_tasks_for_machine(mid)
    except Exception:
        # If the college service is temporarily unavailable, keep the lab usable.
        # Submission remains protected by the server-side college checks.
        log.warning("college tasks of this machine not read", exc_info=True)
    chosen = st.session_state.get(TASK) or {}
    again = [(a, s) for a, s in tasks if s and chosen.get("mid") == mid and chosen.get("task") == str(a["id"])]
    todo = again or [(a, s) for a, s in tasks if not s]
    if todo:
        _assigned_practical(m, prefix, todo)
        return
    _task_notice(m, prefix, tasks)
    st.markdown(_chips(m) + f'<span class="lab-chip">{m["category"]}</span>', unsafe_allow_html=True)
    # every machine has a hands-on simulation: a fully custom one (core/lab3d.py) or the generic one (core/labtools_hands.py)
    names = ["🧪 Use the machine", "🎮 Hands-on simulation", "🧑‍🏫 Tutorial", "📋 About & specs", "🛒 Buy / Enquiry", "💾 My saved results"]
    # SPEED: lazy tabs. Only the open tab is built, so the two 3D scenes (three.js) never load at
    # the same time and "My saved results" asks the database only when that tab is opened.
    tabs = dict(zip(names, st.tabs(names, key=f"{prefix}_tabs_{m['id']}", on_change="rerun")))

    def is_open(name):
        return tabs[name].open is not False  # None (older Streamlit) means "build every tab"

    if is_open("🧪 Use the machine"):
        with tabs["🧪 Use the machine"]:
            _use_tab(m, prefix)
    if is_open("🎮 Hands-on simulation"):
        blocked = False
        if tabs["🎮 Hands-on simulation"].open:
            seen = st.session_state.get("college_logged", {})
            already = time.time() - seen.get(f"practical_open:{m['id']}", 0) < 1800  # opened in the last 30 min: no new credit
            left = None if already else _credits_left()
            if left == 0:
                blocked = True
            else:
                _activity("practical_open", m["id"], m["name"], once=True)
                if left is not None:
                    from core.billing import note_credit_used
                    note_credit_used()
        if blocked:
            with tabs["🎮 Hands-on simulation"]:
                from core.billing import render_out_of_credits
                render_out_of_credits("this hands-on practical")
        else:
            with tabs["🎮 Hands-on simulation"]:
                st.caption("Practice only — Demo Mode, Exam Mode and Next-step controls in this tab do not submit college assignments or award academic completion. When your teacher gives homework on this machine, this page opens the practical that can be submitted.")
                if m.get("sim"):
                    from core.lab3d import render_machine
                    render_machine(m["sim"])
                else:
                    from core import labtools_hands
                    labtools_hands.render(m, prefix)
    if is_open("🧑‍🏫 Tutorial"):
        with tabs["🧑‍🏫 Tutorial"]:
            _tutorial_tab(m)
    if is_open("📋 About & specs"):
        with tabs["📋 About & specs"]:
            _about_tab(m)
    if is_open("🛒 Buy / Enquiry"):
        with tabs["🛒 Buy / Enquiry"]:
            _buy_tab(m, prefix)
    if is_open("💾 My saved results"):
        with tabs["💾 My saved results"]:
            _saved_tab(m, prefix)


def render_machine_page():
    """One machine and nothing else. The back button returns to the page the student came from."""
    import html
    mid = st.query_params.get(PARAM)
    back = st.session_state.get(BACK) or PAGE
    if st.button({PAGE: "← All machines", STUDENT_HOME: "← Student Dashboard"}.get(back, "← Back to the demonstration"), key="lab_back_btn"):
        from core.topbar import open_target
        open_target(("page", back))
    if mid not in BY_ID:
        st.warning("This machine was not found. Please choose one from the list of machines.")
        return
    m = BY_ID[mid]
    st.markdown(f'<div class="lab-hero"><div class="k">{html.escape(m["category"].upper())}</div>'
                f'<h1>{m["cat_icon"]} {html.escape(m["name"])}</h1><p>{html.escape(m["principle"])}</p></div>', unsafe_allow_html=True)
    _activity("machine_open", mid, m["name"], once=True)
    _machine(mid, "labpage")
