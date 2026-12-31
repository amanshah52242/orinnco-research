// ORINNCO daily challenge and flashcards. Runs on the student's phone; progress is saved only in this browser.
(function () {
  "use strict";
  const KEY = "orinnco-practice", PER_DAY = 5, GAPS = [0, 1, 3, 7, 16, 35], ROUND = 15;
  const EPOCH = Date.UTC(2027, 0, 1) / 864e5;
  const $ = id => document.getElementById(id);
  const T = {
    install: ["Install app", "ऐप इंस्टॉल करें"], iostip: ['On iPhone or iPad: press Share, then "Add to Home Screen".', 'iPhone या iPad पर: Share दबाएँ, फिर "Add to Home Screen" चुनें।'],
    how: ['To install: press Install app above. If you do not see it, open the browser menu (⋮) and choose "Install app" or "Add to Home screen". On iPhone, use Share in Safari.', 'इंस्टॉल के लिए ऊपर "ऐप इंस्टॉल करें" दबाएँ। न दिखे तो ब्राउज़र का मेनू (⋮) खोलकर "Install app" या "Add to Home screen" चुनें। iPhone पर Safari में Share दबाएँ।'],
    today: ["Today", "आज"], cards: ["Flashcards", "फ्लैशकार्ड"], me: ["My progress", "मेरी प्रगति"], open: ["Open ORINNCO", "ORINNCO खोलें"],
    mic: ["3D microscope", "3D माइक्रोस्कोप"], pcr: ["3D PCR", "3D PCR"], priv: ["Privacy", "प्राइवेसी"],
    title: ["Today's challenge", "आज का चैलेंज"], intro: ["5 questions on lab machines and the human body. New ones every day.", "लैब मशीनों और शरीर पर 5 सवाल। हर दिन नए।"],
    en: ["", "मशीनों के सवाल अभी अंग्रेज़ी में हैं।"], start: ["Start", "शुरू करें"], go: ["Continue", "आगे जारी रखें"], next: ["Next", "अगला"], finish: ["See my score", "मेरा स्कोर देखें"],
    right: ["Correct!", "सही जवाब!"], wrong: ["Not this one. The right answer is marked in green.", "यह नहीं। सही जवाब हरे रंग में है।"], qn: ["Question {a} of {b}", "सवाल {a} / {b}"],
    done: ["Done for today", "आज का हो गया"], back: ["New questions come tomorrow.", "नए सवाल कल आएँगे।"], share: ["Share on WhatsApp", "WhatsApp पर भेजें"],
    learn: ["Practise with flashcards", "फ्लैशकार्ड से अभ्यास"], streak: ["{n} day streak", "{n} दिन की स्ट्रीक"], one: ["1 day streak", "1 दिन की स्ट्रीक"],
    pick: ["Choose a set", "सेट चुनें"], cintro: ["Cards you know come back later. Cards you miss come back soon.", "जो कार्ड आता है वह देर से लौटेगा, जो नहीं आता वह जल्दी।"],
    dueN: ["{n} to do", "{n} बाकी"], none: ["done for today", "आज का पूरा"], flip: ["Tap to see the answer", "जवाब के लिए टैप करें"], again: ["Not yet", "अभी नहीं"], know: ["I know it", "आता है"],
    left: ["{n} left in this round", "इस राउंड में {n} बाकी"], sets: ["All sets", "सभी सेट"], rdone: ["Round finished", "राउंड पूरा"], more: ["Next round", "अगला राउंड"],
    rtext: ["You knew {a} of {b} cards the first time.", "आपको {b} में से {a} कार्ड पहली बार में आए।"], alld: ["Nothing more to do in this set today.", "इस सेट में आज और कुछ नहीं।"],
    ndays: ["days practised", "दिन अभ्यास"], nbest: ["best streak", "सबसे लंबी स्ट्रीक"], ncard: ["cards you know", "कार्ड आते हैं"], badges: ["Badges", "बैज"],
    keep: ["Your progress is saved only in this browser. Clearing the browser removes it.", "आपकी प्रगति सिर्फ़ इसी ब्राउज़र में है। ब्राउज़र साफ़ करने पर मिट जाएगी।"], reset: ["Delete my progress", "मेरी प्रगति मिटाएँ"], sure: ["Press again to delete", "मिटाने के लिए फिर दबाएँ"],
    fail: ["The questions could not open. Check the internet and try again.", "सवाल नहीं खुले। इंटरनेट देखकर फिर कोशिश करें।"], retry: ["Try again", "फिर कोशिश करें"],
    tell: ["I scored {s}/5 in today's ORINNCO lab challenge. Can you beat it?", "आज के ORINNCO लैब चैलेंज में मेरा स्कोर {s}/5 है। क्या आप हरा सकते हैं?"],
    bones: ["Bones and teeth", "हड्डियाँ और दाँत"], organs: ["Organs", "अंग"], principle: ["How it works", "कैसे काम करता है"], uses: ["Uses", "उपयोग"], when: ["When to use it", "कब इस्तेमाल करें"],
    shape: ["Shape", "आकार"], place: ["Where it is", "कहाँ है"], work: ["What it does", "क्या काम करता है"], joins: ["Joins with", "किससे जुड़ता है"], tissue: ["Tissue", "ऊतक"], clinic: ["Clinical note", "क्लिनिकल नोट"],
  };
  let S = { lang: 0, days: {}, box: {}, run: null }, D = null, byId = {}, deck = null, round = null, canSave = true;
  try { S = Object.assign(S, JSON.parse(localStorage.getItem(KEY)) || {}); } catch (e) {}
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { canSave = false; } };
  const t = (k, v) => { let s = T[k][S.lang] || T[k][0]; for (const x in v || {}) s = s.replace("{" + x + "}", v[x]); return s; };

  // ---- days (the phone's own calendar)
  const dayNo = (d = new Date()) => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5;
  const streak = () => { let n = dayNo(), c = 0; if (S.days[n] === undefined) n--; while (S.days[n] !== undefined) { c++; n--; } return c; };
  const best = () => { let b = 0, c = 0, p = null; Object.keys(S.days).map(Number).sort((a, z) => a - z).forEach(d => { c = d - 1 === p ? c + 1 : 1; p = d; b = Math.max(b, c); }); return b; };
  const known = () => Object.values(S.box).filter(b => b[0] >= 2).length;
  const todays = n => { const q = D.questions, at = ((n - EPOCH) * PER_DAY % q.length + q.length) % q.length; return Array.from({ length: PER_DAY }, (_, i) => q[(at + i) % q.length]); };

  // ---- small page builder (text only, never HTML from the data)
  function el(tag, props, ...kids) {
    const e = document.createElement(tag);
    for (const k in props || {}) { const v = props[k]; if (k === "on") e.addEventListener("click", v); else if (k === "cls") e.className = v; else if (k in e && k !== "role") e[k] = v; else e.setAttribute(k, v); }
    kids.flat(Infinity).forEach(c => c !== null && c !== undefined && e.append(c));
    return e;
  }
  const put = (id, ...kids) => { $(id).replaceChildren(...kids.flat().filter(Boolean)); };
  const btn = (k, on, cls = "btn", v) => el("button", { type: "button", cls, on }, t(k, v));

  function week() {
    const n = dayNo(), names = S.lang ? ["र", "सो", "मं", "बु", "गु", "शु", "श"] : ["S", "M", "T", "W", "T", "F", "S"];
    return el("div", { cls: "week" }, Array.from({ length: 7 }, (_, i) => {
      const d = n - 6 + i, s = S.days[d];
      return el("div", {}, el("i", { cls: (s !== undefined ? "on" : "") + (d === n ? " now" : "") }, s === undefined ? "" : String(s)), names[new Date(d * 864e5).getUTCDay()]);
    }));
  }
  const streakText = () => { const n = streak(); return n ? "🔥 " + (n === 1 ? t("one") : t("streak", { n })) : ""; };

  // ---- today
  function drawToday() {
    const n = dayNo();
    if (S.days[n] !== undefined) return drawDone(n);
    if (S.run && S.run.day === n) return S.run.open ? drawQuestion() : intro("go");
    S.run = null; intro("start");
  }
  function intro(label) {
    put("today", el("h1", {}, t("title")), el("p", { cls: "muted" }, t("intro") + " " + (S.lang ? t("en") : "")), week(), streak() ? el("p", {}, streakText()) : null,
      el("div", { cls: "acts" }, btn(label, () => { S.run = S.run || { day: dayNo(), at: 0, ok: 0, pick: null }; S.run.open = 1; save(); drawQuestion(); })));
  }
  function drawQuestion(focus) {
    const r = S.run, qs = todays(r.day), q = qs[r.at], hi = S.lang && q.qh, opts = hi ? q.oh.map((h, i) => h + " (" + q.o[i] + ")") : q.o;
    const say = el("p", { cls: "say", role: "status" }), acts = el("div", { cls: "acts" });
    const list = opts.map((o, i) => el("button", { type: "button", cls: "opt", on: () => { if (r.pick !== null) return; r.pick = i; if (i === q.a) r.ok++; save(); mark(true); } }, o));
    function mark(fresh) {
      list.forEach((b, i) => { b.disabled = true; if (i === q.a) b.classList.add("right"); else if (i === r.pick) b.classList.add("wrong"); });
      const good = r.pick === q.a; say.className = "say " + (good ? "good" : "no"); say.textContent = good ? "✓ " + t("right") : "✕ " + t("wrong");
      const last = r.at === PER_DAY - 1, b = btn(last ? "finish" : "next", () => {
        if (last) { S.days[r.day] = r.ok; S.run = null; save(); drawToday(); } else { r.at++; r.pick = null; save(); drawQuestion(true); }
        scrollTo(0, 0);
      });
      acts.replaceChildren(b); if (fresh) b.focus({ preventScroll: false });
    }
    const h = el("h1", { cls: "q", tabIndex: -1 }, hi ? q.qh : q.q);
    put("today", el("p", { cls: "muted" }, t("qn", { a: r.at + 1, b: PER_DAY })), el("div", { cls: "bar" }, el("i", { style: "width:" + 100 * r.at / PER_DAY + "%" })), h, el("div", { cls: "opts" }, list), say, acts);
    if (r.pick !== null) mark(false);
    if (focus) h.focus({ preventScroll: true });
  }
  function drawDone(n) {
    const s = S.days[n], msg = t("tell", { s }) + " https://orinnco.com/practice/";
    put("today", el("h1", {}, t("done")), el("p", { cls: "score" }, s + "/" + PER_DAY), el("p", {}, streakText()), week(), el("p", { cls: "muted" }, t("back")),
      el("div", { cls: "acts" }, el("a", { cls: "btn", href: "https://wa.me/?text=" + encodeURIComponent(msg), target: "_blank", rel: "noopener" }, t("share")), btn("learn", () => tab("cards"), "btn line")));
  }

  // ---- flashcards
  const due = c => { const b = S.box[c.i]; return !b || b[1] <= dayNo(); };
  const deckName = d => T[d] ? t(d) : d.replace(/ \(.*\)$/, "").replace(/ Instruments$/, "");
  function drawDecks() {
    const ds = ["bones", "organs", ...new Set(D.cards.map(c => c.d).filter(d => !T[d]))];
    put("cards", el("h1", {}, t("pick")), el("p", { cls: "muted" }, t("cintro")), el("div", { cls: "decks" }, ds.map(d => {
      const n = D.cards.filter(c => c.d === d && due(c)).length;
      return el("button", { type: "button", cls: "deck", on: () => openDeck(d) }, el("b", {}, deckName(d)), el("span", {}, n ? t("dueN", { n }) : "✓ " + t("none")));
    })));
  }
  function openDeck(d) {
    deck = d;
    const list = D.cards.filter(c => c.d === d && due(c)).sort((a, b) => (S.box[b.i] ? 1 : 0) - (S.box[a.i] ? 1 : 0)).slice(0, ROUND);
    round = { todo: list, total: list.length, first: 0, missed: {}, back: false }; drawCard(); scrollTo(0, 0);
  }
  function drawCard(focus) {
    const top = el("div", { cls: "acts", style: "margin:0 0 14px;align-items:center" }, btn("sets", () => { round = null; drawDecks(); }, "chip"), el("span", { cls: "muted" }, round.todo.length ? t("left", { n: round.todo.length }) : ""));
    if (!round.todo.length) {
      const more = D.cards.some(c => c.d === deck && due(c));
      return put("cards", top, el("h1", {}, t("rdone")), el("p", {}, round.total ? t("rtext", { a: round.first, b: round.total }) : ""), more ? null : el("p", { cls: "muted" }, t("alld")),
        el("div", { cls: "acts" }, more ? btn("more", () => openDeck(deck)) : btn("sets", () => { round = null; drawDecks(); })));
    }
    const c = round.todo[0], turn = () => { round.back = !round.back; drawCard(true); };
    let face;
    if (!round.back) face = el("button", { type: "button", cls: "card front", on: turn }, el("span", { cls: "big" }, c.t), c.h ? el("span", { cls: "sub" }, c.h) : null, el("span", { cls: "muted" }, t("flip")));
    else face = el("div", { cls: "card", tabIndex: -1 }, el("div", { cls: "big" }, c.t), c.h ? el("div", { cls: "sub" }, c.h) : null, el("dl", {}, c.b.map(f => [el("dt", {}, t(f[0])), el("dd", {}, S.lang && f[2] ? f[2] : f[1])])));
    put("cards", top, face, round.back ? el("div", { cls: "acts two" }, btn("again", () => answer(false), "btn line"), btn("know", () => answer(true))) : null);
    if (focus) face.focus({ preventScroll: true });
  }
  function answer(ok) {
    const c = round.todo.shift(), b = S.box[c.i] || [0, 0];
    if (ok) {
      const lvl = round.missed[c.i] ? 1 : Math.min(b[0] + 1, GAPS.length - 1);
      S.box[c.i] = [lvl, dayNo() + GAPS[lvl]]; if (!round.missed[c.i]) round.first++;
    } else { round.missed[c.i] = 1; S.box[c.i] = [0, dayNo()]; round.todo.splice(Math.min(3, round.todo.length), 0, c); }
    round.back = false; save(); drawCard(true); scrollTo(0, 0);
  }

  // ---- progress
  let armed = 0;
  function drawMe() {
    const nd = Object.keys(S.days).length, b = best(), k = known(), perfect = Object.values(S.days).some(s => s === PER_DAY);
    const list = [["🎯", ["First challenge", "पहला चैलेंज"], ["Finish one daily challenge", "एक दैनिक चैलेंज पूरा करें"], nd >= 1], ["💯", ["Perfect day", "पूरा सही"], ["Get 5 out of 5", "5 में से 5 लाएँ"], perfect],
      ["🔥", ["On fire", "लगातार"], ["3 days in a row", "लगातार 3 दिन"], b >= 3], ["⚡", ["Full week", "पूरा हफ़्ता"], ["7 days in a row", "लगातार 7 दिन"], b >= 7], ["🏆", ["Lab champion", "लैब चैंपियन"], ["30 days in a row", "लगातार 30 दिन"], b >= 30],
      ["🧠", ["Good memory", "अच्छी याददाश्त"], ["Know 50 cards", "50 कार्ड याद करें"], k >= 50], ["🎓", ["Card master", "कार्ड मास्टर"], ["Know 200 cards", "200 कार्ड याद करें"], k >= 200]];
    armed = 0;
    put("me", el("h1", {}, t("me")), week(), el("div", { cls: "nums" }, [[nd, "ndays"], [b, "nbest"], [k, "ncard"]].map(x => el("div", {}, el("b", {}, String(x[0])), t(x[1])))), el("h2", {}, t("badges")),
      el("ul", { cls: "badges" }, list.map(x => el("li", { cls: x[3] ? "got" : "" }, el("i", {}, x[0]), el("span", {}, el("b", {}, x[1][S.lang] + (x[3] ? " ✓" : "")), x[2][S.lang])))),
      el("p", { cls: "muted", style: "margin-top:20px" }, t("keep")), nd || Object.keys(S.box).length ? el("button", { type: "button", cls: "chip", on: e => { if (!armed) { armed = 1; e.target.textContent = t("sure"); return; } S = { lang: S.lang, days: {}, box: {}, run: null }; save(); drawMe(); } }, t("reset")) : null);
  }

  // ---- tabs and language
  const TABS = ["today", "cards", "me"];
  function tab(id, quiet) {
    if (!TABS.includes(id)) id = "today";
    TABS.forEach(x => { $(x).hidden = x !== id; $("t-" + x).setAttribute("aria-selected", x === id); $("t-" + x).tabIndex = x === id ? 0 : -1; });
    if (!quiet) history.replaceState(null, "", location.search + "#" + id);
    if (!D) return;
    if (id === "today") drawToday(); else if (id === "cards") round ? drawCard() : drawDecks(); else drawMe();
  }
  const now = () => TABS.find(x => !$(x).hidden) || "today";
  TABS.forEach((x, i) => { $("t-" + x).addEventListener("click", () => tab(x)); $("t-" + x).addEventListener("keydown", e => { const m = { ArrowRight: 1, ArrowLeft: 2 }[e.key]; if (m) { const y = TABS[(i + m) % 3]; tab(y); $("t-" + y).focus(); } }); });
  function labels() { document.documentElement.lang = S.lang ? "hi" : "en"; document.querySelectorAll("[data-t]").forEach(e => { e.textContent = t(e.dataset.t); }); $("lang").textContent = S.lang ? "English" : "हिंदी"; }
  $("lang").addEventListener("click", () => { S.lang = S.lang ? 0 : 1; save(); labels(); tab(now(), true); });
  addEventListener("hashchange", () => { tab(location.hash.slice(1), true); scrollTo(0, 0); });
  let seen = dayNo();   // the installed app may stay open past midnight
  document.addEventListener("visibilitychange", () => { if (!document.hidden && seen !== dayNo()) { seen = dayNo(); tab(now(), true); } });
  function load() {
    fetch("data.json").then(r => { if (!r.ok) throw 0; return r.json(); }).then(d => { D = d; tab(location.hash.slice(1) || "today", true); scrollTo(0, 0); })
      .catch(() => put("today", el("p", {}, t("fail")), el("div", { cls: "acts" }, btn("retry", load))));
  }
  if (new URLSearchParams(location.search).has("install") && !matchMedia("(display-mode: standalone)").matches) $("howinstall").hidden = false;
  history.scrollRestoration = "manual"; addEventListener("load", () => scrollTo(0, 0));   // #cards is a tab, not a place to jump to
  labels(); tab(location.hash.slice(1) || "today", true); load();
})();
