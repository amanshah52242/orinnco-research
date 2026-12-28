"""Virtual Laboratory: one popup (and a full page) with every lab machine.

Search a machine, open it, see its 3D model with a step-by-step tutor, run a virtual test,
see the result and save it. Each machine also has a tutorial (when, what, how much, for whom,
why), details and specifications, and a buy / enquiry form (Laboratory Equipment Directory).
"""
import json
import time
import uuid

import pandas as pd
import streamlit as st

from core import labtools_3d, labtools_store as store
from core import labtools_sim as sim
from core import labtools_sim2, labtools_sim3  # noqa: F401  (register test kinds)
from core.labdata import BY_ID, CATEGORIES, MACHINES, search
from core.labtools_practical import conclusion, practical, record_text
from core.labtools_tests import tests_for

SEL = "lab_sel"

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
[class*="st-key-labgrid"] button { min-height: 44px !important; font-size: 0.85rem !important; line-height: 1.15 !important;
    justify-content: flex-start !important; text-align: left !important; border: 1px solid rgba(56,189,248,0.3) !important;
    background: rgba(15,23,42,0.6) !important; color: #e2e8ff !important; }
[class*="st-key-labgrid"] button:hover { box-shadow: 0 0 12px rgba(56,189,248,0.5) !important; }
[class*="st-key-labgrid"] button p { white-space: normal !important; }
.lab-chip { display:inline-block; margin:2px 6px 2px 0; padding:2px 10px; border-radius:999px; background:#13203d;
    border:1px solid #2b3550; color:#bae6fd; font-size:0.8rem; }
.lab-chip.main { background:#0f3d2a; border-color:#22c55e; color:#bbf7d0; }
.lab-svg { margin: 6px 0 4px; }
.lab-kv b { color:#7dd3fc; }
</style>
"""


def render_button(auto_open=True):
    """The 'Virtual Laboratory' button just below the header."""
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="orinnco_labtools"):
        if st.button(f"🔬 Virtual Laboratory · {len(MACHINES)} machines", key="open_labtools"):
            labtools_dialog()
        elif auto_open and _restore_from_url():
            labtools_dialog()  # the page was refreshed while a machine was open: open it again


# STAY ON THE SAME MACHINE AFTER A REFRESH: the open machine is kept in the address (?machine=id).
def _restore_from_url():
    """Once per session (the first run after a refresh): open the machine named in the address. True if it did."""
    if st.session_state.get("_lab_url_used"):
        return False
    st.session_state["_lab_url_used"] = True
    mid = st.query_params.get("machine")
    if mid in BY_ID and st.session_state.get(SEL) is None:
        st.session_state[SEL] = mid
        return True
    return False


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


def _open(mid):
    st.session_state[SEL] = mid
    st.query_params["machine"] = mid
    _activity("machine_open", mid, BY_ID[mid]["name"] if mid in BY_ID else None, once=True)


def _close():
    st.session_state[SEL] = None
    if "machine" in st.query_params:
        del st.query_params["machine"]


def _chips(m):
    out = [f'<span class="lab-chip main">Most used in {m["domains"][0]}</span>'] + [f'<span class="lab-chip">{d}</span>' for d in m["domains"][1:]]
    return "".join(out)


# ---------------- list / search ----------------
PER_CATEGORY = 8


def _catalog(prefix):
    pre = st.session_state.pop("lab_tools_query", None)
    if pre:
        st.session_state[f"{prefix}_q"] = pre
    c1, c2 = st.columns([3, 2])
    q = c1.text_input("Search", key=f"{prefix}_q", placeholder="🔎 Search a machine by name: PCR, autoclave, HPLC, pipette ...",
                      label_visibility="collapsed")
    cats = ["All categories"] + [f"{i} {c}" for c, i in CATEGORIES]
    cat = c2.selectbox("Category", cats, key=f"{prefix}_cat", label_visibility="collapsed")
    cat_name = None if cat == cats[0] else cat.split(" ", 1)[1]
    found = search(q, cat_name)
    st.caption(f"{len(found)} of {len(MACHINES)} machines · click a machine to open it, use it in 3D, run a test and save the result.")
    if not found:
        st.info("No machine found. Try another word, for example 'centrifuge' or 'microscope'.")
        return
    if q:
        groups = [("Search results", "🔎", found)]
    else:
        groups = [(c, i, [m for m in found if m["category"] == c or c in m["also"]]) for c, i in CATEGORIES]
    shown = st.session_state.setdefault(f"{prefix}_allcats", set())
    for cname, icon, items in groups:
        if not items:
            continue
        st.markdown(f"**{icon} {cname}** · {len(items)}")
        # SPEED: 8 machines per category at first (a few hundred buttons made the popup slow); the rest on request
        full = bool(q) or cat_name or cname in shown or len(items) <= PER_CATEGORY + 2
        with st.container(key=f"labgrid_{prefix}_{cname[:12].replace(' ', '_')}"):
            cols = st.columns(4)
            for k, m in enumerate(items if full else items[:PER_CATEGORY]):
                cols[k % 4].button(f"{m['cat_icon']} {m['name']}", key=f"{prefix}_open_{cname[:6]}_{m['id']}",
                                   on_click=_open, args=(m["id"],), use_container_width=True)
        if not full:
            st.button(f"Show all {len(items)} in {cname} ▾", key=f"{prefix}_more_{cname[:12]}",
                      on_click=lambda c=cname: shown.add(c), type="tertiary")


# ---------------- one machine ----------------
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


def _show_result(m, rec_key, prefix, pr):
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
            # This is the server-generated assessment run. The 3D demo / Next controls
            # are a separate practice experience and never create a college submission.
            run_no = st.session_state.get(f"labrun_{m['id']}", 0) + 1
            st.session_state[f"labrun_{m['id']}"] = run_no
            res = sim.run_test(vm, sample, values, run_no)
            _activity("test_run", m["id"], f"{tlabel}: {sample} -> {res['headline']}")
            if left is not None:
                from core.billing import note_credit_used
                note_credit_used()
            st.session_state[rec_key] = dict(
                res=res, sample=sample, values=values, test=tlabel, ti=ti, skipped=[],
                machine_id=m["id"], run_id=uuid.uuid4().hex, assessment_source="server_run_test",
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


def _machine(mid, prefix):
    m = BY_ID[mid]
    top = st.columns([1, 5])
    top[0].button("← All machines", key=f"{prefix}_back", on_click=_close, use_container_width=True)
    top[1].markdown(f"### {m['cat_icon']} {m['name']}")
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
                if m.get("sim"):
                    st.caption("Practice simulation only. Demo Mode, Exam Mode and Next-step controls in this tab do not submit assignments or award academic completion. College practical submissions require a completed preparation checklist and a server-generated test result in the Use the machine tab.")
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


def render_body(prefix="labdlg"):
    _restore_from_url()
    mid = st.session_state.get(SEL)
    if mid and mid in BY_ID:
        _machine(mid, prefix)
    else:
        st.caption("A complete virtual laboratory: every machine, instrument and apparatus, in 3D with a tutor, real-style tests and results. "
                   "Also a Laboratory Equipment Directory with specifications, prices and enquiries.")
        _catalog(prefix)


def _dialog_body():
    if st.button("⛶ Open as full page", key="labdlg_full"):
        st.switch_page("lab_tools.py")
    render_body("labdlg")


try:  # closing the popup also forgets the open machine, so a refresh does not open it again
    labtools_dialog = st.dialog("🔬 Virtual Laboratory", width=1180, on_dismiss=_close)(_dialog_body)
except TypeError:  # older Streamlit without on_dismiss
    try:
        labtools_dialog = st.dialog("🔬 Virtual Laboratory", width=1180)(_dialog_body)
    except Exception:  # older Streamlit without pixel widths
        labtools_dialog = st.dialog("🔬 Virtual Laboratory", width="large")(_dialog_body)
