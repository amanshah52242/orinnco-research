"""Laboratory Tools: one popup (and a full page) with every lab machine.

Search a machine, open it, see its 3D model with a step-by-step tutor, run a virtual test,
see the result and save it. Each machine also has a tutorial (when, what, how much, for whom,
why), details and specifications, and a buy / enquiry form (Laboratory Equipment Directory).
"""
import json
import time

import pandas as pd
import streamlit as st

from core import labtools_3d, labtools_store as store
from core import labtools_sim as sim
from core import labtools_sim2, labtools_sim3  # noqa: F401  (register test kinds)
from core.labdata import BY_ID, CATEGORIES, MACHINES, search

SEL = "lab_sel"

CSS = """
<style>
.st-key-orinnco_labtools { align-items: center !important; margin: 0 0 4px; }
.st-key-orinnco_labtools > div { width: auto !important; }
.st-key-orinnco_labtools button {
    border-radius: 999px !important; padding: 4px 22px !important; min-height: 36px !important;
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


def render_button():
    """The 'Laboratory Tools' button just below the header."""
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="orinnco_labtools"):
        if st.button(f"🧪 Laboratory Tools · {len(MACHINES)} machines", key="open_labtools"):
            labtools_dialog()


def _open(mid):
    st.session_state[SEL] = mid


def _close():
    st.session_state[SEL] = None


def _chips(m):
    out = [f'<span class="lab-chip main">Most used in {m["domains"][0]}</span>'] + [f'<span class="lab-chip">{d}</span>' for d in m["domains"][1:]]
    return "".join(out)


# ---------------- list / search ----------------
def _catalog(prefix):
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
    for cname, icon, items in groups:
        if not items:
            continue
        st.markdown(f"**{icon} {cname}** · {len(items)}")
        with st.container(key=f"labgrid_{prefix}_{cname[:12].replace(' ', '_')}"):
            cols = st.columns(4)
            for k, m in enumerate(items):
                cols[k % 4].button(f"{m['cat_icon']} {m['name']}", key=f"{prefix}_open_{cname[:6]}_{m['id']}", help=f"Most used in: {', '.join(m['domains'][:3])}",
                                   on_click=_open, args=(m["id"],), use_container_width=True)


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


def _show_result(m, rec_key, prefix):
    data = st.session_state.get(rec_key)
    if not data:
        st.info("Set up the test on the right and press **▶ Run test**. The result appears here, and you can save it.")
        return
    res, sample, values = data["res"], data["sample"], data["values"]
    lvl, text = res["verdict"]
    st.markdown(f"#### 📊 Result: {res['headline']}")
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
        st.dataframe(pd.DataFrame(res["table"]), hide_index=True, width="stretch")
    for n in res.get("notes", []):
        st.caption(f"⚠️ {n}")
    if res.get("explain"):
        st.info(f"💡 {res['explain']}")
    rec = store.result_record(m, sample, values, res)
    rec["created_at"] = data["time"]
    c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
    title = c1.text_input("Result name", value=f"{m['name']} · {sample}"[:150], key=f"{prefix}_title_{m['id']}", label_visibility="collapsed")
    if c2.button("💾 Save result", key=f"{prefix}_save_{m['id']}", type="primary", use_container_width=True):
        ok, msg = store.save_result(m, sample, values, res, title)
        (st.success if ok else st.info)(msg)
    c3.download_button("⬇️ Report", store.report_text(rec), file_name=f"orinnco_{m['id']}_result.txt", key=f"{prefix}_dl_{m['id']}", use_container_width=True)
    ch = res.get("chart")
    if ch is not None and isinstance(ch.get("data"), pd.DataFrame):
        c4.download_button("⬇️ Data (CSV)", ch["data"].to_csv(), file_name=f"orinnco_{m['id']}_data.csv", key=f"{prefix}_csv_{m['id']}", use_container_width=True)
    elif res.get("table"):
        c4.download_button("⬇️ Data (CSV)", pd.DataFrame(res["table"]).to_csv(index=False), file_name=f"orinnco_{m['id']}_data.csv",
                           key=f"{prefix}_csv_{m['id']}", use_container_width=True)


def _use_tab(m, setup, prefix):
    rec_key = f"labres_{m['id']}"
    view, form_col = st.columns([3, 2])
    holder = view.empty()
    with form_col:
        st.markdown("**🧪 Set up your test**")
        with st.form(f"{prefix}_form_{m['id']}", border=True):
            sample = st.selectbox("Sample / task", setup["samples"], key=f"{prefix}_{m['id']}_sample")
            values = {p["key"]: _widget(p, prefix, m["id"]) for p in setup["params"]}
            go = st.form_submit_button("▶ Run test", type="primary", use_container_width=True)
        if go:
            bar = st.progress(0.0, text="Starting…")
            for k, s in enumerate(setup["steps"]):
                bar.progress((k + 1) / len(setup["steps"]), text=f"Step {k + 1}: {s['text'][:70]}")
                time.sleep(0.12)
            run_no = st.session_state.get(f"labrun_{m['id']}", 0) + 1
            st.session_state[f"labrun_{m['id']}"] = run_no
            res = sim.run_test(m, sample, values, run_no)
            st.session_state[rec_key] = dict(res=res, sample=sample, values=values, time=pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), run=run_no)
            bar.empty()
    data = st.session_state.get(rec_key)
    with holder.container():
        settings = _settings_lines(setup["params"], data["values"] if data else {p["key"]: p["default"] for p in setup["params"]})
        result = None
        if data:
            r = data["res"]
            result = {"line1": r["headline"][:22], "line2": (r["metrics"][0][1] if r.get("metrics") else "")[:22]}
        labtools_3d.render(m, setup["steps"], settings=settings, result=result, autoplay=bool(go), height=470,
                           intro=f"It is used most in {m['domains'][0]}. {m['principle'][:160]}")
    _show_result(m, rec_key, prefix)


def _tutorial_tab(m, setup):
    st.markdown(f"### 🧑‍🏫 How to use the {m['name']}")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**❓ What is it? (kya)**  \n{m['principle']}")
        st.markdown(f"**⏰ When to use it? (kab)**  \n{m['when']}")
        st.markdown(f"**📏 How much sample? (kitna)**  \n{m['amount']}")
    with c2:
        st.markdown(f"**👩‍🎓 For whom? (kiske liye)**  \n{m['who']}")
        st.markdown(f"**💡 Why is it important? (kyu)**  \n{m['why']}")
        st.markdown("**🧭 Used for**  \n" + "\n".join(f"- {u}" for u in m["uses"]))
    st.markdown("#### 📝 Step-by-step procedure")
    for k, s in enumerate(setup["steps"], 1):
        st.markdown(f"**{k}.** {s['text']}" + (f"  \n<span style='color:#94a3b8'>Why: {s['why']}</span>" if s.get("why") else ""), unsafe_allow_html=True)
    rec = []
    for p in setup["params"]:
        if p.get("good"):
            rec.append(f"- **{p['label']}:** " + (", ".join(p["good"]) if p["type"] == "select" else f"{p['good'][0]} to {p['good'][1]} {p.get('unit', '')}")
                       + (f" · {p['help']}" if p.get("help") else ""))
    if rec:
        st.markdown("#### ✅ Correct settings and common mistakes")
        st.markdown("\n".join(rec))
    st.caption("Practise these steps on the 3D machine (tab 'Use the machine'): press 'Do next step' and the tutor explains each one, by voice too.")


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
            c1.download_button("⬇️ Report", store.report_text(r), file_name=f"orinnco_{r['machine_id']}_{str(r['id'])[:8]}.txt", key=f"{prefix}_rdl_{r['id']}")
            if c2.button("🗑️ Delete", key=f"{prefix}_del_{r['id']}"):
                try:
                    store.delete_result(r["id"])
                    st.rerun(scope="fragment")
                except Exception:
                    st.error("Could not delete. Please try again.")


def _machine(mid, prefix):
    m = BY_ID[mid]
    setup = sim.setup(m)
    top = st.columns([1, 5])
    top[0].button("← All machines", key=f"{prefix}_back", on_click=_close, use_container_width=True)
    top[1].markdown(f"### {m['cat_icon']} {m['name']}")
    st.markdown(_chips(m) + f'<span class="lab-chip">{m["category"]}</span>', unsafe_allow_html=True)
    names = ["🧪 Use the machine", "🧑‍🏫 Tutorial", "📋 About & specs", "🛒 Buy / Enquiry", "💾 My saved results"]
    if m.get("sim"):
        names.insert(1, "🎮 Hands-on simulation")
    tabs = dict(zip(names, st.tabs(names)))
    with tabs["🧪 Use the machine"]:
        _use_tab(m, setup, prefix)
    if m.get("sim"):
        with tabs["🎮 Hands-on simulation"]:
            st.caption("A fully interactive version: you press the machine's own buttons and the tutor checks every action.")
            from core.lab3d import render_machine
            render_machine(m["sim"])
    with tabs["🧑‍🏫 Tutorial"]:
        _tutorial_tab(m, setup)
    with tabs["📋 About & specs"]:
        _about_tab(m)
    with tabs["🛒 Buy / Enquiry"]:
        _buy_tab(m, prefix)
    with tabs["💾 My saved results"]:
        _saved_tab(m, prefix)


def render_body(prefix="labdlg"):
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


try:
    labtools_dialog = st.dialog("🧪 Laboratory Tools", width=1180)(_dialog_body)
except Exception:  # older Streamlit without pixel widths
    labtools_dialog = st.dialog("🧪 Laboratory Tools", width="large")(_dialog_body)
