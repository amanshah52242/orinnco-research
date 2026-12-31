// ORINNCO daily challenge and flashcards. Runs on the student's phone; progress is saved only in this browser.
(function () {
  "use strict";
  const VER = (document.currentScript.src.match(/\?v=\w+/) || [""])[0];   // page, code and questions always belong together
  const KEY = "orinnco-practice", PER_DAY = 5, GAPS = [0, 1, 3, 7, 16, 35], ROUND = 15;
  const EPOCH = Date.UTC(2027, 0, 1) / 864e5;
  const $ = id => document.getElementById(id);
  const T = {
    install: ["Install app", "ऐप इंस्टॉल करें"], iostip: ['On iPhone or iPad: press Share, then "Add to Home Screen".', 'iPhone या iPad पर: Share दबाएँ, फिर "Add to Home Screen" चुनें।'],
    how: ['To install: press Install app above. If you do not see it, open the browser menu (⋮) and choose "Install app" or "Add to Home screen". On iPhone, use Share in Safari.', 'इंस्टॉल के लिए ऊपर "ऐप इंस्टॉल करें" दबाएँ। न दिखे तो ब्राउज़र का मेनू (⋮) खोलकर "Install app" या "Add to Home screen" चुनें। iPhone पर Safari में Share दबाएँ।'],
    lockT: ["The ORINNCO app is for premium members", "ORINNCO ऐप प्रीमियम सदस्यों के लिए है"], lockX: ["It comes with every paid plan and with college plans.", "यह हर पेड प्लान और कॉलेज प्लान के साथ मिलता है।"],
    codeL: ["Your app code", "आपका ऐप कोड"], codeB: ["Open the app", "ऐप खोलें"], getT: ["Where is my code?", "मेरा कोड कहाँ है?"], getX: ['Sign in to ORINNCO, open the ☰ menu and press "ORINNCO phone app". Your code is there.', 'ORINNCO में साइन इन करें, ☰ मेनू खोलें और "ORINNCO phone app" दबाएँ। कोड वहीं है।'],
    getB: ["Sign in and get my code", "साइन इन करके कोड लें"], buyB: ["See the plans", "प्लान देखें"], wait: ["Checking your code…", "कोड जाँच रहे हैं…"],
    no_code: ["This code is not right. Check it in ORINNCO and try again.", "यह कोड सही नहीं है। ORINNCO में देखकर फिर लिखें।"], no_plan: ["Your premium plan has ended. Renew it to open the app again.", "आपका प्रीमियम प्लान खत्म हो गया है। ऐप खोलने के लिए रिन्यू करें।"],
    no_devices: ['This code is already used on 3 devices. In ORINNCO, press "New code" to start again.', 'यह कोड 3 डिवाइस पर चल रहा है। ORINNCO में "New code" दबाएँ।'], no_net: ["Could not check your plan. Turn on the internet and try again.", "प्लान की जाँच नहीं हो पाई। इंटरनेट चालू करके फिर कोशिश करें।"],
    home: ["Home", "होम"], today: ["Challenge", "चैलेंज"], cards: ["Cards", "कार्ड"], tools: ["Tools", "टूल"], me: ["Me", "मैं"], mine: ["My progress", "मेरी प्रगति"], backb: ["Back", "वापस"],
    off: ['No internet. Everything under "Works on this phone" still opens.', 'इंटरनेट नहीं है। "इसी फ़ोन पर चलता है" वाली चीज़ें फिर भी खुलेंगी।'],
    hPhone: ["Works on this phone", "इसी फ़ोन पर चलता है"], hAcc: ["With your ORINNCO account", "आपके ORINNCO अकाउंट के साथ"], hAccT: ["These need internet. Sign in once and they open directly.", "इनके लिए इंटरनेट चाहिए। एक बार साइन इन करें।"],
    hMore: ["More", "और"], play: ["5 new questions are waiting", "5 नए सवाल तैयार हैं"], played: ["Done today: {s}/5", "आज पूरा: {s}/5"],
    calc: ["Calculators", "कैलकुलेटर"], guide: ["Machine guide", "मशीन गाइड"], gloss: ["Glossary", "शब्दावली"], find: ["Search", "खोजें"], count: ["{n} found", "{n} मिले"],
    full: ["Read the full guide", "पूरी गाइड पढ़ें"], do3d: ["Do the 3D practical (account)", "3D प्रैक्टिकल करें (अकाउंट)"], eg: ["Example: ", "उदाहरण: "], bad: ["Fill in every box with a number above 0.", "हर खाने में 0 से बड़ी संख्या भरें।"],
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
    put("me", el("h1", {}, t("mine")), week(), el("div", { cls: "nums" }, [[nd, "ndays"], [b, "nbest"], [k, "ncard"]].map(x => el("div", {}, el("b", {}, String(x[0])), t(x[1])))), el("h2", {}, t("badges")),
      el("ul", { cls: "badges" }, list.map(x => el("li", { cls: x[3] ? "got" : "" }, el("i", {}, x[0]), el("span", {}, el("b", {}, x[1][S.lang] + (x[3] ? " ✓" : "")), x[2][S.lang])))),
      el("p", { cls: "muted", style: "margin-top:20px" }, t("keep")), nd || Object.keys(S.box).length ? el("button", { type: "button", cls: "chip", on: e => { if (!armed) { armed = 1; e.target.textContent = t("sure"); return; } S = { lang: S.lang, days: {}, box: {}, run: null }; save(); drawMe(); } }, t("reset")) : null);
  }

  // ---- home: everything ORINNCO has. The first group runs on the phone, the second opens the app server.
  // Same servers as /go.js, best first; the last one is used without a check.
  const APPS = ["https://app.orinnco.com", "https://orinnco-research.streamlit.app"];
  let server = APPS[APPS.length - 1];
  function pickServer() {
    const c = new AbortController(), w = setTimeout(() => c.abort(), 2500);
    fetch(APPS[0] + "/orinnco-health", { cache: "no-store", signal: c.signal }).then(r => r.ok ? r.text() : "").then(x => { if (x.trim() === "ok") { server = APPS[0]; if (now() === "home") drawHome(); } }).catch(() => {}).finally(() => clearTimeout(w));
  }
  const tile = (icon, name, text, how, cls = "") => typeof how === "function"
    ? el("button", { type: "button", cls: "tile " + cls, on: how }, el("i", {}, icon), el("b", {}, name[S.lang]), el("span", {}, text[S.lang]))
    : el("a", { cls: "tile " + cls, href: how, ...(how.startsWith("https:") ? { target: "_blank", rel: "noopener" } : {}) }, el("i", {}, icon), el("b", {}, name[S.lang]), el("span", {}, text[S.lang]));
  function drawHome() {
    const s = S.days[dayNo()], acc = (i, n, x, path) => tile(i, n, x, server + path, "online");
    put("home", el("div", { cls: "tiles" }, tile("🔥", ["Daily challenge", "आज का चैलेंज"], [0, 1].map(i => (s === undefined ? T.play[i] : T.played[i].replace("{s}", s)) + (streak() ? " · 🔥 " + streak() : "")), () => tab("today"), "hot")),
      el("h2", {}, t("hPhone")), el("div", { cls: "tiles" },
        tile("🔬", ["3D microscope", "3D माइक्रोस्कोप"], ["Practical with a tutor", "ट्यूटर के साथ प्रैक्टिकल"], () => view("microscope")),
        tile("🧬", ["3D PCR", "3D PCR"], ["Practical with a tutor", "ट्यूटर के साथ प्रैक्टिकल"], () => view("pcr")),
        tile("🦴", ["Body Lens", "बॉडी लेंस"], ["Bones and organs in 3D", "3D में हड्डियाँ और अंग"], "/body/?m=bones"),
        tile("📷", ["Body camera", "बॉडी कैमरा"], ["See a skeleton on a person or animal", "इंसान या जानवर पर कंकाल देखें"], "/body/?m=cam"),
        tile("❤️", ["Live heart", "धड़कता दिल"], ["Watch the blood move", "खून का बहाव देखें"], "/body/?m=live&k=heart"),
        tile("🧪", ["Hormones", "हार्मोन"], ["From gland to target", "ग्रंथि से मंज़िल तक"], "/body/?m=live&k=hormone"),
        tile("🧠", ["Flashcards", "फ्लैशकार्ड"], ["Machines, bones, organs", "मशीनें, हड्डियाँ, अंग"], () => tab("cards")),
        tile("📖", ["Machine guide", "मशीन गाइड"], ["182 machines, with search", "182 मशीनें, खोज के साथ"], () => tool("guide")),
        tile("🧮", ["Calculators", "कैलकुलेटर"], ["Dilution, molarity, Tm, RCF", "डाइल्यूशन, मोलैरिटी, Tm, RCF"], () => tool("calc")),
        tile("🔤", ["Glossary", "शब्दावली"], ["Words with examples", "उदाहरण के साथ शब्द"], () => tool("gloss"))),
      el("h2", {}, t("hAcc")), el("p", { cls: "muted" }, t("hAccT")), el("div", { cls: "tiles" },
        acc("🧰", ["Dashboard", "डैशबोर्ड"], ["All tools, search and AI", "सभी टूल, खोज और AI"], "/"),
        acc("🧫", ["Virtual lab", "वर्चुअल लैब"], ["182 machines with tests", "टेस्ट के साथ 182 मशीनें"], "/lab-tools"),
        acc("📚", ["Education Hub", "एजुकेशन हब"], ["Your course, year by year", "आपका कोर्स, साल दर साल"], "/education_hub"),
        acc("🎓", ["Certificates", "सर्टिफिकेट"], ["Download and share", "डाउनलोड और शेयर"], "/pricing?tab=mine"),
        acc("🔎", ["Research tools", "रिसर्च टूल"], ["DNA, RNA and proteins", "DNA, RNA और प्रोटीन"], "/DNA_RNA_Analyzer"),
        acc("🏫", ["College", "कॉलेज"], ["Dashboard or apply", "डैशबोर्ड या आवेदन"], "/institutional"),
        acc("⭐", ["Plans", "प्लान"], ["Prices and upgrade", "कीमत और अपग्रेड"], "/pricing"),
        acc("🛟", ["Support", "सहायता"], ["Ask for help", "मदद माँगें"], "/Support_Center")),
      el("h2", {}, t("hMore")), el("div", { cls: "tiles" },
        tile("📜", ["Certificate courses", "सर्टिफिकेट कोर्स"], ["See the full list", "पूरी सूची देखें"], "/courses/", "online"),
        tile("📘", ["Brochure", "ब्रोशर"], ["Every feature and price", "सभी फीचर और कीमत"], "/brochure/", "online"),
        tile("🌐", ["About ORINNCO", "ORINNCO के बारे में"], ["Contact and policies", "संपर्क और नीतियाँ"], "/about/", "online")));
  }

  // ---- 3D practicals open over the app, so Back always returns here
  const SIMS = { microscope: ["3D microscope", "3D माइक्रोस्कोप"], pcr: ["3D PCR", "3D PCR"] };
  function view(id) { history.pushState({ in: 1 }, "", "#view-" + id); showView(id); }
  function showView(id) {
    const v = $("viewer"), old = v.querySelector("iframe"), on = !!SIMS[id];
    if (old) old.remove();
    v.hidden = !on; document.body.style.overflow = on ? "hidden" : "";
    if (!on) return;
    $("vname").textContent = SIMS[id][S.lang]; v.append(el("iframe", { src: "/lab/sim/" + id + ".html?app=1", title: SIMS[id][0], allow: "autoplay; fullscreen; camera" })); $("vback").focus();
  }
  $("vback").addEventListener("click", () => { if (history.state && history.state.in) history.back(); else tab("home"); });

  // ---- tools
  let part = "calc", query = { guide: "", gloss: "" };
  function tool(p) { part = p; tab("tools"); }
  const num = (label, value) => { const i = el("input", { type: "number", inputMode: "decimal", step: "any", min: "0", value: String(value) }); return [i, el("label", {}, label[S.lang] || label[0], i)]; };
  function calc(name, fields, work, extra) {
    const out = el("p", { cls: "res", role: "status" }), run = () => { const v = fields.map(f => f[0].tagName === "INPUT" && f[0].type === "number" ? (f[0].value === "" ? NaN : +f[0].value) : f[0].value); const r = v.some(x => typeof x === "number" && !(x > 0)) ? null : work(...v); out.textContent = r || t("bad"); out.style.color = r ? "" : "var(--gold)"; };
    fields.forEach(f => f[0].addEventListener("input", run)); run();
    return el("div", { cls: "box" }, el("h2", {}, name[S.lang]), fields.map(f => f[1]), out, extra);
  }
  const f = (x, d = 3) => (x !== 0 && (Math.abs(x) < 0.001 || Math.abs(x) >= 1e7)) ? x.toExponential(2) : x.toLocaleString("en-IN", { maximumFractionDigits: d });
  function drawCalc() {
    const kind = el("select", {}, [["50", "dsDNA (50)"], ["33", "ssDNA (33)"], ["40", "RNA (40)"]].map(o => el("option", { value: o[0] }, o[1])));
    const prim = el("input", { type: "text", value: "AGAGTTTGATCCTGGCTCAG", autocapitalize: "characters", spellcheck: "false", autocomplete: "off" }), hi = S.lang;
    return [
      calc(["Dilution (C1V1 = C2V2)", "डाइल्यूशन (C1V1 = C2V2)"], [num(["Stock concentration (C1)", "स्टॉक की सांद्रता (C1)"], 10), num(["Final concentration (C2), same unit", "अंतिम सांद्रता (C2), वही इकाई"], 1), num(["Final volume (V2, mL)", "अंतिम आयतन (V2, mL)"], 100)],
        (a, b, v) => b > a ? (hi ? "अंतिम सांद्रता स्टॉक से ज़्यादा नहीं हो सकती।" : "The final concentration cannot be higher than the stock.") : hi ? `${f(b * v / a)} mL स्टॉक में ${f(v - b * v / a)} mL डाइल्यूएंट मिलाएँ` : `Take ${f(b * v / a)} mL of stock and add ${f(v - b * v / a)} mL of diluent`),
      calc(["Molarity: mass needed", "मोलैरिटी: कितना तौलें"], [num(["Molecular weight (g/mol)", "आणविक भार (g/mol)"], 58.44), num(["Molarity you need (M)", "चाहिए मोलैरिटी (M)"], 0.5), num(["Volume (L)", "आयतन (L)"], 1)],
        (w, m, v) => hi ? `${f(w * m * v)} g तौलें और ${f(v)} L तक बनाएँ` : `Weigh ${f(w * m * v)} g and make up to ${f(v)} L`),
      calc(["Centrifuge: rpm to RCF (g)", "सेंट्रीफ्यूज: rpm से RCF (g)"], [num(["Speed (rpm)", "गति (rpm)"], 3000), num(["Rotor radius (cm)", "रोटर की त्रिज्या (cm)"], 10)], (n, r) => `RCF = ${f(1.118e-5 * r * n * n, 0)} × g`),
      calc(["DNA or RNA from A260", "A260 से DNA या RNA"], [num(["A260 reading", "A260 रीडिंग"], 0.5), num(["Dilution factor", "डाइल्यूशन फैक्टर"], 1), [kind, el("label", {}, hi ? "सैंपल" : "Sample", kind)]], (a, d, k) => `≈ ${f(a * d * k, 1)} ng/µL`),
      calc(["Primer melting temperature (Tm)", "प्राइमर का Tm"], [[prim, el("label", {}, hi ? "प्राइमर (A, T, G, C)" : "Primer sequence (A, T, G, C)", prim)]], p => {
        p = p.toUpperCase().replace(/\s/g, ""); if (!/^[ATGC]+$/.test(p)) return hi ? "सिर्फ़ A, T, G और C लिखें।" : "Use only the letters A, T, G and C.";
        const g = (p.match(/[GC]/g) || []).length, n = p.length; return `${n} nt · GC ${f(100 * g / n, 1)}% · Tm ≈ ${f(n < 14 ? 2 * (n - g) + 4 * g : 64.9 + 41 * (g - 16.4) / n, 1)} °C`; }),
      calc(["Cell count (haemocytometer)", "सेल गिनती (हीमोसाइटोमीटर)"], [num(["Average cells in one large square", "एक बड़े खाने में औसत सेल"], 45), num(["Dilution factor", "डाइल्यूशन फैक्टर"], 2)], (c, d) => `${f(c * d * 1e4, 0)} cells/mL`)];
  }
  function drawList(which) {
    const box = el("div"), n = el("p", { cls: "muted", role: "status" }), q = el("input", { type: "search", placeholder: t("find"), "aria-label": t("find"), value: query[which] });
    const fill = () => {
      query[which] = q.value; const w = q.value.trim().toLowerCase();
      if (which === "gloss") {
        const g = D.glossary.filter(x => !w || (x[0] + " " + x[1]).toLowerCase().includes(w)); n.textContent = t("count", { n: g.length });
        box.replaceChildren(...g.map(x => el("details", {}, el("summary", {}, x[0]), el("p", {}, x[1]), x[2] ? el("p", { cls: "muted" }, t("eg") + x[2]) : null)));
      } else {
        const m = D.cards.filter(c => c.i.startsWith("m-") && (!w || (c.t + " " + c.d + " " + c.b[1][1]).toLowerCase().includes(w))); n.textContent = t("count", { n: m.length });
        box.replaceChildren(...m.map(c => { const id = c.i.slice(2), d = el("details", {}, el("summary", {}, c.t));
          d.addEventListener("toggle", () => { if (d.open && d.children.length < 2) d.append(...c.b.map(b => el("p", {}, el("span", { cls: "muted" }, t(b[0]) + ": "), b[1])), el("p", { cls: "online" }, el("a", { href: "/machines/" + id + "/" , style: "color:var(--blue)" }, t("full"))), el("p", { cls: "online" }, el("a", { href: server + "/machine?machine=" + encodeURIComponent(id), target: "_blank", rel: "noopener", style: "color:var(--blue)" }, t("do3d")))); }); return d; }));
      }
    };
    q.addEventListener("input", fill); fill(); return [q, el("div", { style: "height:10px" }), n, box];
  }
  function drawTools() {
    put("tools", el("h1", {}, t(part)), el("div", { cls: "seg" }, ["calc", "guide", "gloss"].map(p => el("button", { type: "button", cls: "chip", "aria-pressed": String(p === part), on: () => { part = p; drawTools(); } }, t(p)))), part === "calc" ? drawCalc() : drawList(part));
  }

  // ---- tabs and language
  const TABS = ["home", "today", "cards", "tools", "me"], DRAW = { home: drawHome, today: drawToday, cards: () => round ? drawCard() : drawDecks(), tools: drawTools, me: drawMe };
  function tab(id, quiet) {
    if (!TABS.includes(id)) id = "home";
    TABS.forEach(x => { $(x).hidden = x !== id; $("t-" + x).setAttribute("aria-selected", x === id); $("t-" + x).tabIndex = x === id ? 0 : -1; });
    if (!quiet && location.hash !== "#" + id) { history.pushState({ in: 1 }, "", location.pathname + location.search + "#" + id); }   // the phone's Back button returns to the last screen
    if (!quiet) scrollTo(0, 0);
    if (D) DRAW[id]();
  }
  function follow() { const h = location.hash.slice(1); if (h.startsWith("view-") && SIMS[h.slice(5)]) { showView(h.slice(5)); return; } showView(); if (!TABS.includes(h) || $(h).hidden) tab(h || "home", true); }
  const now = () => TABS.find(x => !$(x).hidden) || "home";
  TABS.forEach((x, i) => { $("t-" + x).addEventListener("click", () => tab(x)); $("t-" + x).addEventListener("keydown", e => { const m = { ArrowRight: 1, ArrowLeft: TABS.length - 1 }[e.key]; if (m) { const y = TABS[(i + m) % TABS.length]; tab(y); $("t-" + y).focus(); } }); });
  function labels() { document.documentElement.lang = S.lang ? "hi" : "en"; document.querySelectorAll("[data-t]").forEach(e => { e.textContent = t(e.dataset.t); }); $("lang").textContent = S.lang ? "English" : "हिंदी"; }
  $("lang").addEventListener("click", () => { S.lang = S.lang ? 0 : 1; save(); labels(); if (opened) tab(now(), true); else if ($("lockwhy").dataset.why) $("lockwhy").textContent = t("no_" + $("lockwhy").dataset.why); });
  let seen = dayNo();   // the installed app may stay open past midnight
  document.addEventListener("visibilitychange", () => { if (!document.hidden && seen !== dayNo()) { seen = dayNo(); if (opened) tab(now(), true); } });
  const net = () => { $("offline").hidden = navigator.onLine !== false; document.body.classList.toggle("nonet", navigator.onLine === false); };
  addEventListener("online", net); addEventListener("offline", net); net();
  function load() {
    fetch("data.json" + VER).then(r => { if (!r.ok) throw 0; return r.json(); }).then(d => { D = d; tab(now(), true); follow(); scrollTo(0, 0); })
      .catch(() => put(now(), el("p", {}, t("fail")), el("div", { cls: "acts" }, btn("retry", load))));
  }
  const params = new URLSearchParams(location.search);
  if (params.has("from")) try { sessionStorage.setItem("orn-app-mode", "1"); } catch (e) {}

  // ---- premium members only. The phone asks the database at most once a day; without internet it may wait a week.
  const ASK = "https://mhwfwbvxkydnxeipzvpb.supabase.co/rest/v1/rpc/orinnco_app_open", PUBLIC_KEY = "sb_publishable_UEQbOVaoUZTXWG9RGzc-hw_Th1pHPWz";
  const PASS = "orinnco-pass", DAY = 864e5;
  let pass = null, opened = false;
  try { pass = JSON.parse(localStorage.getItem(PASS)); } catch (e) {}
  const keep = p => { pass = p; try { p ? localStorage.setItem(PASS, JSON.stringify(p)) : localStorage.removeItem(PASS); } catch (e) {} };
  const good = (p, days) => !!p && Date.now() - p.seen < days * DAY && Date.now() > p.seen - DAY && (!p.until || Date.parse(p.until) > Date.now());
  const device = () => { let d = ""; try { d = localStorage.getItem("orinnco-device") || ""; } catch (e) {} if (!d) { d = Array.from(crypto.getRandomValues(new Uint8Array(16)), b => b.toString(16).padStart(2, "0")).join(""); try { localStorage.setItem("orinnco-device", d); } catch (e) {} } return d; };
  async function ask(code) {
    const r = await fetch(ASK, { method: "POST", headers: { apikey: PUBLIC_KEY, "Content-Type": "application/json" }, body: JSON.stringify({ p_code: code, p_device: device() }) });
    if (!r.ok) throw 0;
    return r.json();
  }
  function lock(why) {
    opened = false; showView(); $("lock").hidden = false; document.querySelector("nav").hidden = true; $("howinstall").hidden = true; TABS.forEach(x => { $(x).hidden = true; });
    $("lockwhy").hidden = !why; $("lockwhy").textContent = why ? t("no_" + why) : ""; $("lockwhy").dataset.why = why || "";
  }
  function open() {
    if (opened) return; opened = true;
    $("lock").hidden = true; document.querySelector("nav").hidden = false;
    if (!document.querySelector("link[rel=manifest]")) document.head.append(el("link", { rel: "manifest", href: "/manifest.webmanifest" }));   // only a member can install it
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
    if (params.has("install") && !matchMedia("(display-mode: standalone)").matches) $("howinstall").hidden = false;
    tab(location.hash.slice(1), true); load(); pickServer();
  }
  async function enter(code) {
    code = code.toUpperCase().replace(/[^A-Z0-9]/g, "");
    if (code.length !== 12) return lock("code");
    $("lockwhy").hidden = false; $("lockwhy").textContent = t("wait");
    try { const a = await ask(code); if (!a.ok) { keep(null); return lock(a.why); } keep({ code, seen: Date.now(), until: a.until }); open(); }
    catch (e) { lock("net"); }
  }
  async function recheck() {   // while the app is open: close it when the plan has ended, stay open when there is no internet
    try { const a = await ask(pass.code); if (a.ok) keep({ code: pass.code, seen: Date.now(), until: a.until }); else { keep(null); lock(a.why); } } catch (e) {}
  }
  $("codeform").addEventListener("submit", e => { e.preventDefault(); enter($("code").value); });
  addEventListener("popstate", () => { if (opened) follow(); });
  document.addEventListener("visibilitychange", () => { if (document.hidden || !opened || good(pass, 1)) return; if (good(pass, 7)) recheck(); else { lock(); enter(pass.code); } });
  history.scrollRestoration = "manual"; addEventListener("load", () => scrollTo(0, 0));   // #cards is a tab, not a place to jump to
  labels();
  const given = (location.hash.match(/^#code=([\w-]+)/) || [])[1];
  if (given) { history.replaceState(null, "", location.pathname + location.search); lock(); enter(given); }
  else if (good(pass, 1)) open();
  else if (good(pass, 7)) { open(); recheck(); }
  else if (pass) { lock(); enter(pass.code); }
  else lock();
})();
