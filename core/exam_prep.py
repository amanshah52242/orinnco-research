"""🎓 Academic Learning Center: one popup where a student picks any lab machine and gets
operate in 3D · run a test · auto lab record (PDF) · viva practice · timed exam mode ·
a lab-skill certificate with a QR code · and a report of their weak areas.
"""
import hashlib
import json
import random
import re
import secrets
import time

import streamlit as st

from core.labdata import BY_ID, MACHINES

SEL = "exprep_sel"
PASS = 80                # exam score (%) needed for the lab-skill certificate
PRACTICAL_MACHINES = 3   # Verified Practical Certificate: pass the exam on this many machines with no safety mistakes
HAZARD_PPE = {"Sandals", "Loose scarf"}
PRACTICAL_COURSE = "practical_verified"
EXAM_SECONDS = 6 * 60
CSS = """
<style>
.st-key-orinnco_examprep { align-items: center !important; margin: 0 0 4px; width: 250px !important; }
.st-key-orinnco_examprep > div { width: 250px !important; }
.st-key-orinnco_examprep button {
    box-sizing: border-box !important; width: 250px !important; min-width: 250px !important; max-width: 250px !important;
    height: 36px !important; min-height: 36px !important; max-height: 36px !important;
    border-radius: 999px !important; padding: 4px 12px !important; font-size: 0.875rem !important; white-space: nowrap !important;
    background: linear-gradient(90deg, #db2777, #f59e0b) !important; color: #fff !important; font-weight: 700 !important;
    border: 1px solid rgba(253,186,116,0.7) !important; box-shadow: 0 4px 18px rgba(244,114,182,0.35);
}
.ex-card { background: rgba(15,23,42,0.65); border: 1px solid rgba(56,189,248,0.25); border-radius: 14px; padding: 14px 16px; margin: 4px 0 10px; }
.ex-big { font-size: 2.1rem; font-weight: 800; line-height: 1.1; }
.ex-muted { color: #9fb0d0; font-size: 0.85rem; }
[class*="st-key-exprep_popular"] button { min-height: 44px !important; justify-content: flex-start !important; text-align: left !important; }
[class*="st-key-exprep_popular"] button p { white-space: normal !important; line-height: 1.15 !important; font-size: 0.85rem !important; }
.ex-tag { display:inline-block; margin:2px 6px 2px 0; padding:2px 10px; border-radius:999px; background:#3b1d2e; border:1px solid #f472b6; color:#fbcfe8; font-size:0.8rem; }
</style>
"""
TAG_LABEL = {"principle": "Working principle", "when": "When to use it", "why": "Why it matters", "uses": "What it is used for",
             "who": "Who uses it", "sample": "Samples it handles", "settings": "Machine settings", "next_step": "Order of steps",
             "ppe": "Safety gear", "precaution": "Precautions", "procedure": "Order of steps", "time": "Speed in the exam"}


# ---------------------------------------------------------------- data helpers
def _variant(m):
    """The machine's first test variant, its setup and practical sheet."""
    from core import labtools_sim as sim
    from core import labtools_sim2, labtools_sim3  # noqa: F401  (register test kinds)
    from core.labtools_tests import tests_for
    from core.labtools_practical import practical
    label, vm = tests_for(m)[0]
    setup = sim.setup(vm)
    sample = setup["samples"][0] if setup["samples"] else ""
    return label, vm, setup, practical(vm, setup, sample)


STOP = set("this that with from your when what which into onto than then them they their there these those about after before "
           "being have will would could should only also more most very used uses using make made each every other such over under "
           "instrument machine sample samples".split())


def _words(text):
    return {w for w in re.findall(r"[a-z]{4,}", str(text).lower()) if w not in STOP}


_NAME_RE = {}


def _names_in(text, names):
    low = str(text).lower()
    for n in names:
        n = n.lower()
        if len(n) >= 5 and n in low:
            rx = _NAME_RE.get(n) or _NAME_RE.setdefault(n, re.compile(r"\b" + re.escape(n) + r"\b"))
            if rx.search(low):
                return True
    return False


def _scrub(text, names):
    out = str(text)
    for n in names:
        if n:
            out = re.sub(r"\b" + re.escape(n) + r"\b", "____", out, flags=re.I)
    return out


# ---------------------------------------------------------------- viva
def viva_questions(m, seed=0, n=8):
    """Multiple-choice viva questions built from the machine's own data. Each: dict(q, options, answer, tag, why)."""
    rng = random.Random(f"{m['id']}:{seed}")
    others = [x for x in MACHINES if x["id"] != m["id"]]
    far = [x for x in others if x["kind"] != m["kind"] and x["category"] != m["category"]] or others
    names = [x["name"] for x in MACHINES]
    label, vm, setup, pr = _variant(m)
    own_words = _words(" ".join([m["principle"], m["when"], m["why"], " ".join(m["uses"]), " ".join(pr["precautions"]),
                           " ".join(setup["samples"]), " ".join(d["text"] for d in pr["during"]), m["name"]]))
    qs = []

    def add(q, right, pool, tag, why=""):
        right = _scrub(right, [m["name"]])
        if right.strip("_ .") == "":
            return
        seen = {right.lower()}
        wrong = []
        for w in rng.sample(pool, len(pool)):
            if _names_in(w, names):
                continue  # it names another instrument: skip it rather than give the answer away
            ws = _words(w)
            shared = len(ws & own_words)
            if ws and (shared >= 2 or shared / len(ws) >= 0.5):
                continue  # too close to this machine: it might also be a right answer
            if w and w.lower() not in seen and len(w) < 260:
                seen.add(w.lower())
                wrong.append(w)
            if len(wrong) == 3:
                break
        if len(wrong) < 3:
            return
        opts = wrong + [right]
        rng.shuffle(opts)
        qs.append(dict(q=q, options=opts, answer=opts.index(right), tag=tag, why=why or right))

    name = m["name"]
    add(f"What is the working principle of the {name}?", m["principle"], [x["principle"] for x in far], "principle")
    add(f"When do you use the {name}?", m["when"], [x["when"] for x in far], "when")
    add(f"Why is the {name} important in the lab?", m["why"], [x["why"] for x in far], "why")
    own_uses = {u.lower() for u in m["uses"]}
    if m["uses"]:
        add(f"Which of these is a use of the {name}?", rng.choice([u for u in m["uses"] if not _names_in(u, [name])] or m["uses"]),
            [u for x in far for u in x["uses"] if u.lower() not in own_uses], "uses")
    if setup["samples"] and m["kind"] not in ("glass", "weigh", "mix", "heat", "cold", "filter", "dryer", "desiccate", "vacuum"):
        mine = {s.lower() for s in setup["samples"]}
        pool = []
        for x in rng.sample(far, min(25, len(far))):
            try:
                pool += [s for s in _variant(x)[2]["samples"] if s.lower() not in mine]
            except Exception:
                pass
        add(f"Which sample or task can you run on the {name}?", rng.choice(setup["samples"]), pool, "sample")
    labels = {p["label"].lower() for p in setup["params"]}
    if setup["params"]:
        pool = []
        for x in rng.sample(far, min(25, len(far))):
            try:
                pool += [p["label"] for p in _variant(x)[2]["params"] if p["label"].lower() not in labels]
            except Exception:
                pass
        add(f"Which of these do you set on the {name} before a run?", rng.choice(setup["params"])["label"], pool, "settings")
    steps = [d["text"] for d in pr["during"]]
    if len(steps) >= 4:
        k = rng.randrange(0, len(steps) - 1)
        add(f"On the {name}, what do you do right after: \"{steps[k]}\"?", steps[k + 1],
            [s for i, s in enumerate(steps) if i not in (k, k + 1)], "next_step",
            f"The order is: " + " -> ".join(steps))
    special = [p for p in pr["ppe"] if p in ("Heat-resistant gloves", "Cryo gloves and face shield", "UV face shield", "Lead apron")]
    if special:
        add(f"Which extra safety gear do you need for the {name}?", special[0],
            [p for p in ("Heat-resistant gloves", "Cryo gloves and face shield", "UV face shield", "Lead apron", "Ear defenders",
                         "Welding mask") if p not in special], "ppe")
    generic = ("glove", "coat", "goggle", "label", "clean", "hand", "waste", "spill", "eat", "drink", "hair", "crack",
               "glass", "calibrat", "standard", "check", "record", "log", "unattended", "manual", "train")
    pool = []
    for x in rng.sample(far, min(30, len(far))):
        try:
            pool += [p for p in _variant(x)[3]["precautions"] if not any(g in p.lower() for g in generic)]
        except Exception:
            pass
    own = [p for p in pr["precautions"] if not any(g in p.lower() for g in generic) and not _names_in(p, [m["name"]])] \
        or [p for p in pr["precautions"] if not _names_in(p, [m["name"]])]
    if own:
        add(f"Which precaution is correct for the {name}?", rng.choice(own), pool, "precaution")
    rng.shuffle(qs)
    return qs[:n]


def grade_viva(questions, picks):
    right = sum(1 for q, p in zip(questions, picks) if p == q["answer"])
    weak = sorted({q["tag"] for q, p in zip(questions, picks) if p != q["answer"]})
    return round(100 * right / max(len(questions), 1)), weak


# ---------------------------------------------------------------- exam
def lcs(a, b):
    """Length of the longest common subsequence: how much of the order is right."""
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            dp[i + 1][j + 1] = dp[i][j] + 1 if x == y else max(dp[i][j + 1], dp[i + 1][j])
    return dp[-1][-1]


def grade_exam(right_steps, picked_steps, need_ppe, picked_ppe, verdict_level, seconds):
    """Score out of 100: safety gear 20, step order 35, settings 35, time 10. Returns (score, parts, weak tags)."""
    need, got = set(need_ppe), set(picked_ppe)
    ppe = max(0.0, (len(need & got) - len(got - need)) / max(len(need), 1))
    order = lcs(list(right_steps), list(picked_steps)) / max(len(right_steps), 1)
    sets = {"good": 1.0, "warn": 0.5}.get(verdict_level, 0.0)
    on_time = 1.0 if seconds <= EXAM_SECONDS else 0.0
    parts = {"Safety gear": round(20 * ppe), "Order of steps": round(35 * order), "Machine settings": round(35 * sets),
             "Time": round(10 * on_time)}
    weak = [t for t, ok in (("ppe", ppe >= 0.99), ("procedure", order >= 0.99), ("settings", sets >= 1), ("time", on_time))
            if not ok]
    return sum(parts.values()), parts, weak


def lcs_keep(a, b):
    """Indexes in b that are part of the longest common subsequence with a (the steps that are in the right order)."""
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            dp[i + 1][j + 1] = dp[i][j] + 1 if x == y else max(dp[i][j + 1], dp[i + 1][j])
    keep, i, j = set(), len(a), len(b)
    while i and j:
        if a[i - 1] == b[j - 1]:
            keep.add(j - 1)
            i, j = i - 1, j - 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
    return keep


def exam_metrics(right_steps, picked_steps, need_ppe, picked_ppe, wrong_settings, seconds, score):
    """The exam scorecard: accuracy, time, safety mistakes, missed steps and an error log of
    (type, text) with type safety_violation / missed_step / wrong_order / wrong_setting."""
    need, got = set(need_ppe), set(picked_ppe)
    log = [("safety_violation", f"Did not wear: {p}") for p in sorted(need - got)]
    log += [("safety_violation", f"Unsafe choice in the lab: {p}") for p in sorted(got & HAZARD_PPE)]
    right = list(right_steps)
    picked = [x for x in picked_steps if x in right]
    missed = [x for x in right if x not in picked]
    keep = lcs_keep(right, picked)
    out = [x for k, x in enumerate(picked) if k not in keep]
    log += [("wrong_order", f"Out of order: {x}") for x in out]
    log += [("missed_step", f"Missed step: {x}") for x in missed]
    log += [("wrong_setting", x) for x in wrong_settings]
    safety = sum(1 for t, _ in log if t == "safety_violation")
    return {"accuracy": int(score), "seconds": int(seconds), "safety": safety, "missed": len(missed),
            "wrong_order": len(out), "wrong_setting": len(wrong_settings), "log": log}


def wrong_setting_lines(params, values, target, verdict_level, verdict_text=""):
    """Which machine settings were off target (more than 5 % of the range, or the wrong choice)."""
    if verdict_level == "good":
        return []
    lines = []
    for p in params:
        k = p["key"]
        if k not in target or k not in values:
            continue
        v, t, unit = values[k], target[k], (p.get("unit") or "")
        if p.get("type") == "select" or isinstance(t, str):
            off = v != t
        else:
            span = float(p.get("hi", 0)) - float(p.get("lo", 0))
            off = abs(float(v) - float(t)) > max(float(p.get("step") or 0), 0.05 * span)
        if off:
            lines.append(f"{p.get('label', k)}: you set {v} {unit}".strip() + f", the sample needs about {t} {unit}".rstrip())
    return lines or [f"Settings result: {verdict_text or verdict_level}"]


# ---------------------------------------------------------------- attempts (stored in user_activity, also kept in the session)
def _uid():
    return (st.session_state.get("sb_user") or {}).get("id")


def save_attempt(kind, mid, score, weak, metrics=None):
    d = {"s": int(score), "w": list(weak)[:8]}
    if metrics:  # exam scorecard: accuracy, time, safety mistakes, missed steps, wrong order, wrong settings
        d.update({"t": int(metrics["seconds"]), "sf": int(metrics["safety"]), "ms": int(metrics["missed"]),
                  "wo": int(metrics["wrong_order"]), "ws": int(metrics["wrong_setting"])})
    detail = json.dumps(d, separators=(",", ":"))[:300]
    st.session_state.setdefault("exprep_attempts", []).append(
        {"kind": kind, "machine_id": mid, "detail": detail, "created_at": time.strftime("%Y-%m-%dT%H:%M:%S")})
    try:
        from core.college import log_activity
        log_activity(kind, mid, detail)
    except Exception:
        pass
    st.session_state.pop("exprep_cache", None)


def my_attempts(days=120):
    cache = st.session_state.get("exprep_cache")
    if cache and time.time() - cache[0] < 60:
        return cache[1]
    rows = None
    uid = _uid()
    if uid:
        try:
            import datetime as dt
            from core.college import _db, ready
            if ready():
                since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).isoformat()
                rows = (_db().table("user_activity").select("kind,machine_id,detail,created_at").eq("user_id", uid)
                        .in_("kind", ["viva", "exam"]).gte("created_at", since).order("created_at", desc=True)
                        .limit(500).execute().data) or []
        except Exception:
            rows = None
    if rows is None:
        rows = list(reversed(st.session_state.get("exprep_attempts", [])))
    out = []
    for r in rows:
        try:
            d = json.loads(r.get("detail") or "{}")
            out.append({"kind": r["kind"], "mid": r.get("machine_id"), "score": int(d.get("s", 0)), "weak": d.get("w", []),
                        "at": str(r.get("created_at", ""))[:16].replace("T", " "),
                        "secs": d.get("t"), "safety": d.get("sf"), "missed": d.get("ms")})
        except (ValueError, TypeError):
            continue
    st.session_state["exprep_cache"] = (time.time(), out)
    return out


def best_exam(mid):
    return max([a["score"] for a in my_attempts() if a["kind"] == "exam" and a["mid"] == mid] or [0])


def weak_report(attempts):
    """Aggregate attempts: per machine latest/best scores and the skill areas missed most often."""
    machines, tags = {}, {}
    for a in attempts:  # newest first
        m = machines.setdefault(a["mid"], {"viva": None, "exam": None, "best_exam": 0, "tries": 0})
        m["tries"] += 1
        if m[a["kind"]] is None:
            m[a["kind"]] = a["score"]
        if a["kind"] == "exam":
            m["best_exam"] = max(m["best_exam"], a["score"])
        for t in a["weak"]:
            tags[t] = tags.get(t, 0) + 1
    def latest(v):
        vals = [x for x in (v["viva"], v["exam"]) if x is not None]
        return min(vals) if vals else 100
    todo = sorted(((mid, v) for mid, v in machines.items() if latest(v) < PASS), key=lambda kv: latest(kv[1]))
    return machines, sorted(tags.items(), key=lambda kv: -kv[1]), todo


# ---------------------------------------------------------------- certificate
def _skill_course(mid):
    return f"skill_{mid}"[:60]


def all_my_certificates(uid, force=False):
    """The user's certificates, cached for a minute in the session (the popup reruns often)."""
    cached = st.session_state.get("exprep_certs")
    if cached and not force and cached[0] == uid and time.time() - cached[1] < 60:
        return cached[2]
    from core.certificates import my_certificates
    rows = my_certificates(uid)
    st.session_state["exprep_certs"] = (uid, time.time(), rows)
    return rows


def my_skill_certificates(uid):
    return [c for c in all_my_certificates(uid) if str(c.get("course_id", "")).startswith("skill_")]


def issue_skill_certificate(user, full_name, m, score):
    from core.billing import service_client
    cert_id = "ORN-" + secrets.token_hex(4).upper()
    row = {"id": cert_id, "user_id": user["id"], "full_name": full_name.strip()[:80], "course_id": _skill_course(m["id"]),
           "course_title": f"Lab Skill: {m['name']} - hands-on practical exam", "score": int(score)}
    from core.college_brand import college_stamp
    row.update(college_stamp(user["id"]))
    service_client().table("certificates").insert(row).execute()
    st.session_state.pop("exprep_certs", None)
    return cert_id


KIND_LABEL = {"safety_violation": "🦺 Safety mistake", "missed_step": "⏭️ Missed step", "wrong_order": "🔢 Wrong order",
              "wrong_setting": "⚙️ Wrong setting"}


def show_scorecard(mt):
    """Accuracy, total time, safety mistakes and missed steps, then the error log."""
    c = st.columns(4)
    c[0].metric("Accuracy", f"{mt['accuracy']}%")
    c[1].metric("Total time", f"{mt['seconds'] // 60}:{mt['seconds'] % 60:02d}")
    c[2].metric("Safety mistakes", mt["safety"])
    c[3].metric("Missed steps", mt["missed"])
    if mt["log"]:
        st.markdown("**Error log**")
        st.dataframe([{"Type": KIND_LABEL.get(t, t), "What happened": x} for t, x in mt["log"]], hide_index=True, width="stretch")
    else:
        st.caption("✅ No mistakes recorded.")


def practical_progress(attempts):
    """Best qualifying exam per machine: accuracy 80 % or more and no safety mistakes (only exams with a scorecard)."""
    best = {}
    for a in attempts:
        if a["kind"] != "exam" or a.get("safety") is None or a["score"] < PASS or int(a["safety"]) != 0:
            continue
        b = best.get(a["mid"])
        if not b or (a["score"], -(a.get("secs") or 0)) > (b["score"], -(b.get("secs") or 0)):
            best[a["mid"]] = a
    return best


def issue_practical_certificate(user, full_name, picks):
    """picks: qualifying attempts, one per machine. Saves the certificate and its scorecard."""
    from core.billing import service_client
    picks = sorted(picks, key=lambda a: -a["score"])[:6]
    names = [BY_ID[a["mid"]]["name"] for a in picks if a["mid"] in BY_ID]
    cert_id = "ORN-" + secrets.token_hex(4).upper()
    title = "Verified Practical Certificate: " + ", ".join(names)
    row = {"id": cert_id, "user_id": user["id"], "full_name": full_name.strip()[:80], "course_id": PRACTICAL_COURSE,
           "course_title": title[:240], "score": round(sum(a["score"] for a in picks) / len(picks))}
    from core.college_brand import college_stamp
    row.update(college_stamp(user["id"]))
    service_client().table("certificates").insert(row).execute()
    index = {m["id"]: k for k, m in enumerate(MACHINES)}
    card = [[index[a["mid"]], int(a["score"]), int(a.get("secs") or 0), int(a.get("safety") or 0)] for a in picks if a["mid"] in index]
    from core.college import _log
    _log(user["id"], None, "practical_card", cert_id, json.dumps(card, separators=(",", ":")))
    st.session_state.pop("exprep_certs", None)
    return cert_id


def _practical_cert_box(user):
    from core.certificates import certificate_pdf
    st.markdown("##### 🏆 Verified Practical Certificate")
    st.caption(f"Pass the ⏱️ Exam mode (no hints) on **{PRACTICAL_MACHINES} different machines** with **{PASS}% or more** and "
               "**no safety mistakes**. The certificate and its verify page show every machine with its accuracy, time and safety score.")
    best = practical_progress(my_attempts())
    have = [c for c in all_my_certificates(user["id"]) if c.get("course_id") == PRACTICAL_COURSE] if user.get("id") else []
    st.progress(min(len(best), PRACTICAL_MACHINES) / PRACTICAL_MACHINES,
                text=f"{min(len(best), PRACTICAL_MACHINES)} of {PRACTICAL_MACHINES} machines passed")
    if best:
        st.dataframe([{"Machine": BY_ID.get(mid, {}).get("name", mid), "Accuracy": f"{a['score']}%",
                       "Time": f"{(a.get('secs') or 0) // 60}:{(a.get('secs') or 0) % 60:02d}", "Safety mistakes": a.get("safety") or 0}
                      for mid, a in best.items()], hide_index=True, width="stretch")
    for c in have[:1]:
        st.success(f"Your certificate: **{c['id']}** · {str(c['issued_at'])[:10]}")
        st.download_button("⬇️ Download Verified Practical Certificate (PDF)", certificate_pdf(c), file_name=f"ORINNCO_{c['id']}.pdf",
                           mime="application/pdf", key=f"expc_dl_{c['id']}")
    if len(best) < PRACTICAL_MACHINES:
        return
    if have:
        from core.certificates import practical_scorecard
        covered = len(practical_scorecard(have[0]["id"])) or PRACTICAL_MACHINES
    else:
        covered = 0
    if have and len(best) <= covered:
        return
    with st.form("expc_form"):
        full = st.text_input("Your full name in English letters, as it should appear on the certificate",
                             value=user.get("full_name") or "", max_chars=80)
        go = st.form_submit_button("🏆 Get my Verified Practical Certificate" if not have else
                                   f"🏆 Get an updated certificate ({len(best)} machines)", type="primary")
    if go:
        if len(full.strip()) < 3:
            st.warning("Please enter your full name.")
            return
        try:
            cid = issue_practical_certificate(user, full, list(best.values()))
            st.success(f"Certificate **{cid}** is ready.")
            st.rerun(scope="fragment")
        except Exception:
            st.error("The certificate could not be saved. Please try again.")


# ---------------------------------------------------------------- UI pieces
def _credits_left():
    try:
        from core.billing import lab_credits_left
        return lab_credits_left()
    except Exception:
        return None


def _operate_tab(m, prefix):
    seen = st.session_state.get("college_logged", {})
    already = time.time() - seen.get(f"practical_open:{m['id']}", 0) < 1800
    left = None if already else _credits_left()
    if left == 0:
        from core.billing import render_out_of_credits
        render_out_of_credits("this hands-on practical")
        return
    try:
        from core.college import log_activity
        log_activity("practical_open", m["id"], m["name"], once_per_session=True)
    except Exception:
        pass
    if left is not None:
        from core.billing import note_credit_used
        note_credit_used()
    st.caption("📘 **Practice:** press the machine's own controls; the tutor checks every step and stops unsafe actions. "
               "📝 **Exam:** press *Exam* in the tutor panel for no hints and no step list; every mistake goes into an error log "
               "and you get your accuracy, time, safety mistakes and missed steps at the end.")
    if m.get("sim"):
        from core.lab3d import render_machine
        render_machine(m["sim"])
    else:
        from core import labtools_hands
        labtools_hands.render(m, prefix)


def _record_tab(m):
    from core.labtools_ui import _settings_lines
    from core.labtools_practical import practical
    from core.lab_record import lab_record_pdf
    from core import labtools_sim as sim
    from core.labtools_tests import tests_for
    user = st.session_state.get("sb_user") or {}
    run = st.session_state.get(f"labres_{m['id']}")
    tests = tests_for(m)
    ti = run.get("ti", 0) if run else 0
    label, vm = tests[min(ti, len(tests) - 1)]
    setup = sim.setup(vm)
    pr = practical(vm, setup, run["sample"] if run else None)
    st.markdown("#### 📄 Your practical record, written for you")
    st.caption("Aim, principle, requirements, safety gear, procedure, precautions, your observations, result, conclusion and "
               "the mistakes to fix next time, ready to print for your practical file.")
    if run:
        st.success(f"Using your last test: **{run['test']}** · sample **{run['sample']}** · {run['res']['headline']} ({run['time']})")
    else:
        st.info("Run a test in the **🧪 Run a test** tab first and your readings, result and conclusion are filled in "
                "automatically. You can also download a blank record now and write the readings by hand.")
    c1, c2, c3 = st.columns(3)
    name = c1.text_input("Name on the record", value=user.get("full_name") or "", key=f"exrec_name_{m['id']}", max_chars=60)
    inst = c2.text_input("College / institute", value=user.get("institution") or "", key=f"exrec_inst_{m['id']}", max_chars=80)
    roll = c3.text_input("Roll no. (optional)", key=f"exrec_roll_{m['id']}", max_chars=30)
    from core.glp import TEMPLATES
    template = st.selectbox("Record template", list(TEMPLATES), format_func=TEMPLATES.get, key=f"exrec_tpl_{m['id']}")
    settings = _settings_lines(setup["params"], run["values"]) if run else None
    pdf = lab_record_pdf(vm, pr, run, settings, name, inst, label if len(tests) > 1 else "", roll, template=template)
    if st.download_button("⬇️ Download practical record (PDF)", pdf, file_name=f"ORINNCO_Record_{m['id']}.pdf",
                          mime="application/pdf", type="primary", key=f"exrec_dl_{m['id']}"):
        try:
            from core.college import log_activity
            log_activity("lab_record", m["id"], m["name"])
        except Exception:
            pass


def _viva_tab(m):
    k = f"exviva_{m['id']}"
    seed = st.session_state.setdefault(f"{k}_seed", int(hashlib.md5(str(_uid()).encode()).hexdigest()[:6], 16))
    qs = viva_questions(m, seed)
    st.markdown(f"#### 🎤 Viva practice: {m['name']}")
    st.caption("The questions examiners usually ask in a practical viva. Pick an answer for each, then check your score.")
    done = st.session_state.get(f"{k}_done")
    with st.form(f"{k}_form_{seed}"):
        picks = []
        for i, q in enumerate(qs):
            picks.append(st.radio(f"**Q{i + 1}.** {q['q']}", range(len(q["options"])), index=None,
                                  format_func=lambda j, q=q: q["options"][j], key=f"{k}_{seed}_{i}"))
        go = st.form_submit_button("✅ Check my answers", type="primary")
    if go:
        if any(p is None for p in picks):
            st.warning("Answer every question first.")
        else:
            score, weak = grade_viva(qs, picks)
            save_attempt("viva", m["id"], score, weak)
            st.session_state[f"{k}_done"] = (seed, score, picks)
            done = st.session_state[f"{k}_done"]
    if done and done[0] == seed:
        _, score, picks = done
        (st.success if score >= PASS else st.warning)(f"Your viva score: **{score}%**" +
                                                      (" · Excellent, you are ready! 🎉" if score >= PASS else " · Read the answers below and try again."))
        for i, (q, p) in enumerate(zip(qs, picks)):
            ok = p == q["answer"]
            st.markdown(f"{'✅' if ok else '❌'} **Q{i + 1}.** {q['q']}  \n**Answer:** {q['options'][q['answer']]}"
                        + ("" if ok else f"  \n<span class='ex-muted'>You chose: {q['options'][p]}</span>"), unsafe_allow_html=True)
        if st.button("🔁 New set of questions", key=f"{k}_new"):
            st.session_state[f"{k}_seed"] = seed + 1
            st.session_state.pop(f"{k}_done", None)
            st.rerun(scope="fragment")


def _timer(start):
    end_ms = int((start + EXAM_SECONDS) * 1000)
    show = st.iframe if hasattr(st, "iframe") else __import__("streamlit.components.v1", fromlist=["html"]).html
    show(f"""<div id="t" style="font:700 18px Arial;color:#fde68a;background:#1e1b4b;border:1px solid #f59e0b;
        border-radius:10px;padding:8px 14px;display:inline-block"></div>
        <script>const end={end_ms};function f(){{const s=Math.round((end-Date.now())/1000);const e=document.getElementById('t');
        if(s>0){{e.textContent='⏱️ Time left: '+Math.floor(s/60)+':'+String(s%60).padStart(2,'0');}}
        else{{e.textContent='⏱️ Time is up. Submit now.';e.style.color='#fca5a5';}}}}f();setInterval(f,1000);</script>""", height=52)


def _exam_tab(m, prefix):
    from core import labtools_sim as sim
    from core.labtools_practical import practical
    from core.labtools_ui import _widget
    label, vm, setup, _ = _variant(m)
    k = f"exexam_{m['id']}"
    st.markdown(f"#### ⏱️ Exam mode: {m['name']}")
    st.caption(f"Like the real practical exam: no tutor, no hints, {EXAM_SECONDS // 60} minutes. Choose the safety gear, put the "
               f"steps in order and set the machine for the given sample. Score {PASS}% or more to unlock your certificate.")
    ex = st.session_state.get(k)
    if not ex:
        b = best_exam(m["id"])
        if b:
            st.caption(f"Your best score on this machine so far: **{b}%**")
        if st.button("▶ Start the exam", type="primary", key=f"{k}_start"):
            rng = random.Random()
            pr0 = practical(vm, setup, None)
            steps = []
            for d in pr0["during"]:
                t = d["text"]
                while t in steps:
                    t += " (again)"
                steps.append(t)
            fair = []  # only samples this machine can handle correctly, so full marks are always possible
            try:
                from core.labtools_hands import hands_data
                tg = hands_data(m["id"], 0)["targets"]
                fair = [x for x in setup["samples"] if x in tg and sim.run_test(vm, x, tg[x], 1)["verdict"][0] == "good"]
            except Exception:
                pass
            pool = fair or setup["samples"]
            sample = rng.choice(pool) if pool else ""
            pr = practical(vm, setup, sample)
            decoys = [p for p in ("Lab coat (buttoned)", "Nitrile gloves", "Safety goggles", "Heat-resistant gloves",
                                  "Cryo gloves and face shield", "UV face shield", "Lead apron", "Ear defenders", "Welding mask",
                                  "Sandals", "Loose scarf") if p not in pr["ppe"]]
            ppe_opts = pr["ppe"] + rng.sample(decoys, min(3, len(decoys)))
            rng.shuffle(ppe_opts)
            shuffled = steps[:]
            while len(shuffled) > 2 and shuffled == steps:
                rng.shuffle(shuffled)
            st.session_state[k] = {"start": time.time(), "sample": sample, "steps": steps, "shuffled": shuffled,
                                   "ppe": pr["ppe"], "ppe_opts": ppe_opts, "id": secrets.token_hex(3)}
            st.rerun(scope="fragment")
        return
    if ex.get("result"):
        r = ex["result"]
        mt = r.get("metrics")
        (st.success if r["score"] >= PASS else st.warning)(
            f"Exam score: **{r['score']}%** · time {r['secs'] // 60}:{r['secs'] % 60:02d}"
            + (" · Passed! Get your certificate in the 🏅 Certificate tab. 🎉" if r["score"] >= PASS else " · Practise and try again."))
        if mt:
            show_scorecard(mt)
        st.caption("Marks: " + " · ".join(f"{a} {b}" for a, b in r["parts"].items()) + " (out of 20 · 35 · 35 · 10)")
        for line in r["feedback"]:
            st.markdown(line)
        if st.button("🔁 Take the exam again", key=f"{k}_again"):
            st.session_state.pop(k, None)
            st.rerun(scope="fragment")
        return
    _timer(ex["start"])
    st.markdown(f"**Your sample:** {ex['sample'] or 'as needed'}")
    with st.form(f"{k}_form_{ex['id']}"):
        st.markdown("**1 · Safety gear** - pick everything you must wear for this machine")
        ppe = st.multiselect("Safety gear", ex["ppe_opts"], key=f"{k}_ppe_{ex['id']}", label_visibility="collapsed")
        st.markdown("**2 · Order of steps** - click the steps in the order you do them")
        order = st.multiselect("Steps in order", ex["shuffled"], key=f"{k}_ord_{ex['id']}", label_visibility="collapsed",
                               placeholder="Click the first step, then the next ...")
        st.markdown("**3 · Machine settings** - set the machine for your sample (no hints)")
        values = {}
        for p in setup["params"]:
            p2 = dict(p, help="")
            values[p["key"]] = _widget(p2, f"{k}_{ex['id']}", "")
        go = st.form_submit_button("📝 Submit my exam", type="primary")
    if go:
        secs = int(time.time() - ex["start"])
        res = sim.run_test(vm, ex["sample"], values, 1)
        score, parts, weak = grade_exam(ex["steps"], order, ex["ppe"], ppe, res["verdict"][0], secs)
        fb = []
        missed, extra = sorted(set(ex["ppe"]) - set(ppe)), sorted(set(ppe) - set(ex["ppe"]))
        if missed:
            fb.append("🦺 **Safety gear you missed:** " + ", ".join(missed))
        if extra:
            fb.append("🦺 **Not needed here:** " + ", ".join(extra))
        if order != ex["steps"]:
            fb.append("🔢 **Correct order of steps:**  \n" + "  \n".join(f"{i}. {s}" for i, s in enumerate(ex["steps"], 1)))
        fb.append(f"⚙️ **Settings result:** {res['headline']} - {res['verdict'][1]}")
        if res["verdict"][0] != "good":
            try:
                from core.labtools_hands import hands_data
                tgt = hands_data(m["id"], 0)["targets"].get(ex["sample"]) or {}
                units = {p["key"]: (p.get("unit") or "") for p in setup["params"]}
                labels = {p["key"]: p["label"] for p in setup["params"]}
                if tgt:
                    fb.append("✅ **Correct settings for this sample:** " + " · ".join(
                        f"{labels.get(k_, k_)}: {v} {units.get(k_, '')}".strip() for k_, v in tgt.items()))
            except Exception:
                pass
        fb += [f"⚠️ {n}" for n in res.get("notes", [])]
        if secs > EXAM_SECONDS:
            fb.append(f"⏱️ You took longer than {EXAM_SECONDS // 60} minutes.")
        try:
            from core.labtools_hands import hands_data
            tgt0 = hands_data(m["id"], 0)["targets"].get(ex["sample"]) or {}
        except Exception:
            tgt0 = {}
        wrong = wrong_setting_lines(setup["params"], values, tgt0, res["verdict"][0], res["verdict"][1])
        metrics = exam_metrics(ex["steps"], order, ex["ppe"], ppe, wrong, secs, score)
        save_attempt("exam", m["id"], score, weak, metrics)
        ex["result"] = {"score": score, "parts": parts, "feedback": fb, "secs": secs, "metrics": metrics}
        st.rerun(scope="fragment")


def _certificate_tab(m):
    from core import billing
    st.markdown(f"#### 🏅 Lab skill certificate: {m['name']}")
    st.caption(f"Pass the ⏱️ exam with {PASS}% or more and get a certificate with a QR code that anyone can scan to verify it. "
               "Add it to your CV or LinkedIn.")
    user = st.session_state.get("sb_user") or {}
    if not user.get("id"):
        st.info("Sign in to earn certificates.")
        return
    if not billing.certificates_ready():
        st.info("Certificates are not available right now. Please try again later.")
        return
    try:
        mine = [c for c in my_skill_certificates(user["id"]) if c.get("course_id") == _skill_course(m["id"])]
    except Exception:
        mine = []
    from core.certificates import certificate_pdf
    if mine:
        c = mine[0]
        st.success(f"You have this certificate: **{c['id']}** · score {c['score']}% · {str(c['issued_at'])[:10]}")
        st.download_button("⬇️ Download certificate (PDF)", certificate_pdf(c), file_name=f"ORINNCO_{c['id']}.pdf",
                           mime="application/pdf", key=f"excert_dl_{m['id']}")
        return
    best = best_exam(m["id"])
    if best < PASS:
        st.warning(f"Your best exam score here is **{best}%**. Score {PASS}% or more in the ⏱️ Exam mode tab to unlock it.")
        return
    st.success(f"You passed the exam with **{best}%**. 🎉")
    with st.form(f"excert_form_{m['id']}"):
        full = st.text_input("Your full name in English letters, as it should appear on the certificate",
                             value=user.get("full_name") or "", max_chars=80)
        go = st.form_submit_button("🏅 Get my certificate", type="primary")
    if go:
        if len(full.strip()) < 3:
            st.warning("Please enter your full name.")
            return
        try:
            cid = issue_skill_certificate(user, full, m, best)
            try:
                from core.college import log_activity
                log_activity("certificate", m["id"], f"Lab Skill: {m['name']}")
            except Exception:
                pass
            st.success(f"Certificate **{cid}** is ready.")
            st.rerun(scope="fragment")
        except Exception:
            st.error("The certificate could not be saved. Please try again.")


def _weak_tab():
    st.markdown("#### 📊 My weak areas")
    att = my_attempts()
    if not att:
        st.info("Take a 🎤 viva or ⏱️ exam on any machine and your report appears here: which machines need practice "
                "and which skills you miss most often.")
        return
    machines, tags, todo = weak_report(att)
    c1, c2, c3 = st.columns(3)
    c1.metric("Machines practised", len(machines))
    c2.metric("Viva + exam attempts", len(att))
    c3.metric("Certificates unlocked", sum(1 for v in machines.values() if v["best_exam"] >= PASS))
    if tags:
        st.markdown("**Skills you miss most often**")
        st.markdown("".join(f"<span class='ex-tag'>{TAG_LABEL.get(t, t)} · {n}×</span>" for t, n in tags[:8]),
                    unsafe_allow_html=True)
    if todo:
        st.markdown("**Practise these next**")
        for mid, v in todo[:6]:
            m = BY_ID.get(mid)
            if not m:
                continue
            bits = [f"viva {v['viva']}%" if v["viva"] is not None else "", f"exam {v['exam']}%" if v["exam"] is not None else ""]
            cc = st.columns([4, 1])
            cc[0].markdown(f"{m['cat_icon']} **{m['name']}** · last " + " · ".join(b for b in bits if b))
            cc[1].button("Practise", key=f"exweak_go_{mid}", on_click=_pick, args=(mid,), use_container_width=True)
    else:
        st.success("No weak machine right now. Great work! Try a new machine to keep growing.")
    with st.expander("All my attempts"):
        st.dataframe([{"When": a["at"], "Machine": BY_ID.get(a["mid"], {}).get("name", a["mid"]),
                       "Type": "Viva" if a["kind"] == "viva" else "Exam", "Score %": a["score"],
                       "Missed": ", ".join(TAG_LABEL.get(t, t) for t in a["weak"])} for a in att],
                     hide_index=True, width="stretch")


def _certs_tab():
    st.markdown("#### 🏅 My certificates")
    user = st.session_state.get("sb_user") or {}
    if user.get("id"):
        try:
            _practical_cert_box(user)
        except Exception:
            pass
        st.divider()
    try:
        certs = all_my_certificates(user["id"]) if user.get("id") else []
    except Exception:
        certs = []
    if not certs:
        st.info(f"No certificate yet. Pass a 📜 certificate course, or a machine's ⏱️ exam with {PASS}% or more.")
        return
    from core.certificates import certificate_pdf
    for c in certs:
        cc = st.columns([4, 1])
        cc[0].markdown(f"**{c['course_title']}** · {c['score']}% · {str(c['issued_at'])[:10]} · ID `{c['id']}`")
        cc[1].download_button("⬇️ PDF", certificate_pdf(c), file_name=f"ORINNCO_{c['id']}.pdf", mime="application/pdf",
                              key=f"excerts_{c['id']}", use_container_width=True)


# ---------------------------------------------------------------- certificate courses
CSEL = "course_sel"


def _open_course(cid):
    st.session_state[CSEL] = cid


def _courses_tab():
    from core import courses as CO
    n = {k: len(CO.by_kind(k)) for k in ("machine", "program", "track")}
    st.markdown(f"#### 📜 Certificate courses · {len(CO.COURSES)} courses")
    st.caption(f"{n['machine']} machine courses, {n['program']} professional programs and {n['track']} career tracks. Learn the "
               f"modules, practise in 3D, then pass the final test with {CO.PASS}% or more to get a certificate with a QR code.")
    c1, c2, c3 = st.columns([2, 2, 3])
    kinds = {"machine": f"🔧 Machine courses ({n['machine']})", "program": f"🏛️ Professional programs ({n['program']})",
             "track": f"🎯 Career tracks ({n['track']})"}
    kind = c1.selectbox("Type", list(kinds), format_func=kinds.get, key="course_kind", label_visibility="collapsed")
    cats = [""] + ([c for c, _ in CATEGORIES_LIST()] if kind != "track" else [])
    cat = c2.selectbox("Category", cats, format_func=lambda c: c or "All categories", key="course_cat",
                       label_visibility="collapsed", disabled=kind == "track")
    q = c3.text_input("Search", key="course_q", placeholder="🔎 Search a course: centrifuge, HPLC, microbiology ...",
                      label_visibility="collapsed")
    found = CO.search(q, kind, cat or None)
    limit = st.session_state.get("course_limit", 24)
    st.caption(f"{len(found)} courses")
    with st.container(key="exprep_popular_courses"):
        cols = st.columns(3)
        for i, c in enumerate(found[:limit]):
            label = f"{c['icon']} {c['title']}" + ("" if c["kind"] == "machine" else f" · {len(c['machines'])} machines")
            cols[i % 3].button(label, key=f"course_open_{c['id']}", on_click=_open_course, args=(c["id"],),
                               use_container_width=True)
    if len(found) > limit:
        st.button(f"Show more ({len(found) - limit} more)", key="course_more",
                  on_click=lambda: st.session_state.__setitem__("course_limit", limit + 48))


def CATEGORIES_LIST():
    from core.labdata import CATEGORIES
    return CATEGORIES


def _machine_modules(m):
    from core import labtools_sim as sim
    from core.labtools_practical import practical
    from core.labtools_tests import tests_for
    tests = tests_for(m)
    label, vm = tests[0]
    setup = sim.setup(vm)
    pr = practical(vm, setup, None)
    with st.expander("📘 Module 1 · What it is and how it works", expanded=True):
        st.markdown(f"**Principle:** {m['principle']}")
        st.markdown(f"**Who uses it:** {m['who']}")
    with st.expander("🎯 Module 2 · When, why and what for"):
        st.markdown(f"**When to use it:** {m['when']}")
        st.markdown(f"**Why it matters:** {m['why']}")
        st.markdown(f"**How much sample:** {m['amount']}")
        st.markdown("**Used for:**\n" + "\n".join(f"- {u}" for u in m["uses"]))
    with st.expander("🧪 Module 3 · Tests and machine settings"):
        st.markdown("**Tests this machine can perform:** " + ", ".join(t for t, _ in tests))
        if setup["samples"]:
            st.markdown("**Typical samples / tasks:** " + ", ".join(setup["samples"]))
        for p in setup["params"]:
            if p["type"] == "select":
                st.markdown(f"- **{p['label']}:** " + " / ".join(map(str, p["options"])))
            else:
                st.markdown(f"- **{p['label']}:** {p['lo']} to {p['hi']} {p.get('unit') or ''}")
    with st.expander("📋 Module 4 · Standard operating procedure (SOP)"):
        n = 0
        for part, items in (("Before", pr["before"]), ("Operating the machine", [d["text"] for d in pr["during"]]),
                            ("After", pr["after"])):
            st.markdown(f"**{part}**")
            for x in items:
                n += 1
                st.markdown(f"{n}. {x}")
    with st.expander("🦺 Module 5 · Safety gear and precautions"):
        st.markdown("**Safety gear:** " + ", ".join(pr["ppe"]))
        for i, x in enumerate(pr["precautions"], 1):
            st.markdown(f"{i}. {x}")
    with st.expander("🛒 Module 6 · Specifications and buying guide"):
        for x in m.get("specs") or []:
            st.markdown(f"- {x}")
        if m.get("price"):
            st.markdown(f"**Approximate price in India:** {m['price']}")
        if m.get("makers"):
            st.markdown("**Common makers:** " + ", ".join(m["makers"][:6]))
    st.button("🎮 Practise this machine in 3D (exam mode, viva, lab record)", key=f"course_practise_{m['id']}",
              on_click=lambda: (st.session_state.__setitem__(SEL, m["id"]), st.session_state.__setitem__(CSEL, None)))


def _course_view(cid):
    from core import billing
    from core import courses as CO
    from core.certificates import certificate_pdf
    c = CO.get(cid)
    top = st.columns([1, 5])
    top[0].button("← Courses", key="course_back", on_click=_open_course, args=(None,), use_container_width=True)
    top[1].markdown(f"### {c['icon']} {c['title']}")
    st.caption(f"{CO.KIND_LABEL[c['kind']]} · {len(c['machines'])} machine{'s' if len(c['machines']) > 1 else ''} · "
               f"final test of up to {c['questions']} questions · pass mark {CO.PASS}% · certificate with QR verification")
    if c["kind"] == "machine":
        _machine_modules(BY_ID[c["machines"][0]])
    else:
        st.markdown(f"**Machines in this course ({len(c['machines'])})** - open each one, read it, and practise it in 3D.")
        for mid in c["machines"]:
            m = BY_ID[mid]
            with st.expander(f"{m['cat_icon']} {m['name']}"):
                st.markdown(f"**Principle:** {m['principle']}")
                st.markdown(f"**When to use it:** {m['when']}")
                st.markdown(f"**Why it matters:** {m['why']}")
                st.button("Open the full machine course", key=f"course_sub_{cid}_{mid}", on_click=_open_course, args=("mc_" + mid,))
    st.divider()
    st.markdown("#### 📝 Final test")
    user = st.session_state.get("sb_user") or {}
    if not user.get("id"):
        st.info("Sign in to take the final test.")
        return
    if not billing.certificates_ready():
        st.info("📜 Certificates are coming soon.")
        return
    try:
        mine = [x for x in all_my_certificates(user["id"]) if x.get("course_id") == cid]
    except Exception:
        mine = []
    if mine:
        x = mine[0]
        st.success(f"🎉 You completed this course: certificate **{x['id']}** · score {x['score']}% · {str(x['issued_at'])[:10]}")
        st.download_button("⬇️ Download certificate (PDF)", certificate_pdf(x), file_name=f"ORINNCO_{x['id']}.pdf",
                           mime="application/pdf", key=f"course_dl_{cid}")
        return
    if not billing.is_pro():
        billing.render_locked("Certificate courses")
        return
    k = f"cquiz_{cid}"
    seed = st.session_state.setdefault(f"{k}_seed", random.randrange(1, 10 ** 6))
    qs = CO.quiz(c, seed)
    with st.form(f"{k}_form_{seed}"):
        full = st.text_input("Your full name in English letters (as it should appear on the certificate)",
                             value=user.get("full_name") or "", max_chars=80, key=f"{k}_name")
        picks = [st.radio(f"**{i + 1}.** {q['q']}", range(len(q["options"])), index=None,
                          format_func=lambda j, q=q: q["options"][j], key=f"{k}_{seed}_{i}") for i, q in enumerate(qs)]
        go = st.form_submit_button("📝 Submit final test", type="primary")
    if go:
        if len(full.strip()) < 3:
            st.warning("Please type your full name.")
        elif any(p is None for p in picks):
            st.warning("Please answer every question.")
        else:
            score, weak = grade_viva(qs, picks)
            if c["kind"] == "machine":
                save_attempt("viva", c["machines"][0], score, weak)
            if score < CO.PASS:
                st.error(f"You scored {score}%. You need {CO.PASS}%. Read the modules again and retry with new questions.")
                st.session_state[f"{k}_seed"] = seed + 1
            else:
                try:
                    cert_id = CO.issue(user, full, c, score)
                    st.session_state.pop("exprep_certs", None)
                    try:
                        from core.college import log_activity
                        log_activity("certificate", c["machines"][0] if c["kind"] == "machine" else None, c["title"][:120])
                    except Exception:
                        pass
                    st.success(f"🎉 You passed with {score}%. Certificate **{cert_id}** is ready.")
                    st.rerun(scope="fragment")
                except Exception:
                    st.error("You passed, but the certificate could not be saved. Please try again.")


def _pick(mid):
    st.session_state[SEL] = mid


def _machine(m, prefix="exprep"):
    from core.labtools_ui import _use_tab
    top = st.columns([1, 5])
    top[0].button("← Machines", key=f"{prefix}_back", on_click=_pick, args=(None,), use_container_width=True)
    top[1].markdown(f"### {m['cat_icon']} {m['name']}")
    from core import qa_audit, troubleshoot
    names = ["🎮 Operate in 3D", "🧪 Run a test", "📄 Lab record", "🎤 Viva practice", "⏱️ Exam mode", "🏅 Certificate"]
    if troubleshoot.has_cases(m["id"]):
        names.insert(4, "🛠️ Troubleshoot")
    if qa_audit.has_cases(m["id"]):
        names.insert(5, "🔎 QA Audit")
    tabs = dict(zip(names, st.tabs(names, key=f"{prefix}_tabs_{m['id']}", on_change="rerun")))

    def is_open(n):
        return tabs[n].open is not False
    if is_open(names[0]):
        with tabs[names[0]]:
            _operate_tab(m, prefix)
    if is_open(names[1]):
        with tabs[names[1]]:
            st.caption("Set up the test, run it and get your observation, result and conclusion. "
                       "The 📄 Lab record tab then fills your practical record with these readings.")
            _use_tab(m, prefix)
    if is_open(names[2]):
        with tabs[names[2]]:
            _record_tab(m)
    if is_open(names[3]):
        with tabs[names[3]]:
            _viva_tab(m)
    if "🛠️ Troubleshoot" in tabs and is_open("🛠️ Troubleshoot"):
        with tabs["🛠️ Troubleshoot"]:
            troubleshoot.render(m)
    if "🔎 QA Audit" in tabs and is_open("🔎 QA Audit"):
        with tabs["🔎 QA Audit"]:
            qa_audit.render(m)
    if is_open("⏱️ Exam mode"):
        with tabs["⏱️ Exam mode"]:
            _exam_tab(m, prefix)
    if is_open("🏅 Certificate"):
        with tabs["🏅 Certificate"]:
            _certificate_tab(m)


def _body():
    st.markdown(CSS, unsafe_allow_html=True)
    mid = st.session_state.get(SEL)
    if mid in BY_ID:
        _machine(BY_ID[mid])
        return
    cid = st.session_state.get(CSEL)
    if cid:
        from core import courses as CO
        if CO.get(cid):
            _course_view(cid)
            return
    st.caption("Get ready for your practical exam on any of the lab machines: operate it in 3D, run a test, download your "
               "practical record, practise the viva, take a timed exam, and earn certificates from 200+ certificate courses.")
    names = ["🧪 Choose a machine", "📜 Certificate courses", "📊 My weak areas", "🏅 My certificates"]
    try:  # SPEED: only the open tab is built
        tabs = st.tabs(names, key="exprep_home_tabs", on_change="rerun")
    except TypeError:
        tabs = st.tabs(names)
    t1, t4, t2, t3 = tabs

    def is_open(t):
        return getattr(t, "open", None) is not False
    if is_open(t4):
        with t4:
            _courses_tab()
    if is_open(t1):
        with t1:
            opts = sorted(MACHINES, key=lambda x: x["name"])
            def on_pick():
                i = st.session_state.get("exprep_pick")
                if i is not None:
                    st.session_state[SEL] = opts[i]["id"]
                    st.session_state["exprep_pick"] = None
            st.selectbox("Machine", range(len(opts)), index=None, placeholder="🔎 Search a machine: centrifuge, PCR, HPLC ...",
                         format_func=lambda i: f"{opts[i]['cat_icon']} {opts[i]['name']}", key="exprep_pick",
                         label_visibility="collapsed", on_change=on_pick)
            st.markdown("**Popular for practical exams**")
            popular = [x for x in ("compound-microscope", "laboratory-centrifuge", "autoclave", "micropipette",
                                   "pcr-machine-thermal-cycler", "gel-electrophoresis-unit", "uv-visible-spectrophotometer", "ph-meter",
                                   "colorimeter", "hot-air-oven", "laminar-air-flow-cabinet", "incubator") if x in BY_ID]
            if len(popular) < 8:
                popular += [x["id"] for x in MACHINES if x.get("sim") and x["id"] not in popular]
            cols = st.container(key="exprep_popular").columns(4)
            for i, pid in enumerate(popular[:12]):
                p = BY_ID[pid]
                cols[i % 4].button(f"{p['cat_icon']} {p['name']}", key=f"exprep_pop_{pid}", on_click=_pick, args=(pid,),
                                   use_container_width=True)
    if is_open(t2):
        with t2:
            _weak_tab()
    if is_open(t3):
        with t3:
            _certs_tab()


def _dismiss():
    st.session_state[SEL] = None
    st.session_state[CSEL] = None


try:
    exam_dialog = st.dialog("🎓 Academic Learning Center", width=1180, on_dismiss=_dismiss)(_body)
except TypeError:
    exam_dialog = st.dialog("🎓 Exam Prep & Certificate Courses", width="large")(_body)


def render_button():
    """The '🎓 Academic Learning Center' button under the header, next to Laboratory Tools."""
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="orinnco_examprep"):
        if st.button("🎓 Academic Learning Center", key="open_examprep"):
            exam_dialog()
