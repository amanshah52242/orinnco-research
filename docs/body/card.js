// ORINNCO Body Lens: turns a part name into its information card (English or Hindi).
import {BONES, JOINTS} from './info1.js';
import {ORGANS, NERVES, MUSCLES, VESSELS, WORDS} from './info2.js';
const split = l => { let d = 0; const o = ['']; for (const c of l) { if (o.length === 1) { if (c === '(') d++; if (c === ')') d--; } if (c === '|' && !d) o.push(''); else o[o.length - 1] += c; } return o; };
const table = s => s.trim().split('\n').map(l => { const c = split(l); return [new RegExp(c[0], 'i'), c]; });
const T = {BONES: table(BONES), JOINTS: table(JOINTS), ORGANS: table(ORGANS), NERVES: table(NERVES), MUSCLES: table(MUSCLES), VESSELS: table(VESSELS)};
const find = (t, n) => { const r = T[t].find(x => x[0].test(n)); return r && r[1]; };
export const L = { // section names
  place: ['📍 Anatomy (where it is)', '📍 एनाटॉमी (कहाँ है)'], shape: ['🔷 Morphology (shape and size)', '🔷 मॉर्फोलॉजी (आकार और नाप)'], work: ['⚙️ Physiology (what it does)', '⚙️ फिज़ियोलॉजी (क्या काम)'],
  tissue: ['🔬 Histology (tissue)', '🔬 हिस्टोलॉजी (ऊतक)'], clinic: ['🩺 Clinical', '🩺 क्लिनिकल'], nerve: ['⚡ Nerve supply', '⚡ नस'],
};
const HB = {long: ['Long bone. Hard compact bone outside, spongy bone at the ends, marrow in the middle.', 'लंबी हड्डी। बाहर सख्त कॉम्पैक्ट हड्डी, सिरों पर स्पंजी हड्डी, बीच में मैरो।'],
  short: ['Short bone. Mostly spongy bone inside a thin hard shell.', 'छोटी हड्डी। पतली सख्त परत के अंदर ज़्यादातर स्पंजी हड्डी।'], flat: ['Flat bone. Two hard plates with spongy bone and red marrow between them.', 'चपटी हड्डी। दो सख्त प्लेटों के बीच स्पंजी हड्डी और लाल मैरो।'],
  irregular: ['Irregular bone. Spongy bone covered by a thin layer of compact bone.', 'अनियमित हड्डी। स्पंजी हड्डी पर कॉम्पैक्ट हड्डी की पतली परत।'], sesamoid: ['Sesamoid bone. Forms inside a tendon.', 'सेसमॉइड हड्डी। टेंडन के अंदर बनती है।'],
  cartilage: ['Cartilage: chondrocytes in a firm gel, with no blood vessels, so it heals slowly.', 'कार्टिलेज: सख्त जेल में कॉन्ड्रोसाइट, रक्तवाहिनी नहीं, इसलिए धीरे भरता है।'], tooth: ['Enamel (hardest body tissue), dentine, pulp with nerve and blood, and cementum on the root.', 'इनेमल (शरीर का सबसे सख्त ऊतक), डेंटिन, नस और खून वाला पल्प, और जड़ पर सीमेंटम।'],
  space: ['Lined by ciliated respiratory mucosa.', 'रोम वाली श्वसन म्यूकोसा की परत।'], beak: ['Bone covered by keratin, which keeps growing.', 'हड्डी पर केराटिन की परत, जो बढ़ती रहती है।']};
const G = { // general text when a part has no line of its own: name hi, shape, work, tissue, clinic
  lig: ['लिगामेंट (हड्डियों का बंधन)', 'Strong, flat or cord-like band', 'मज़बूत, चपटी या डोरी जैसी पट्टी', 'Ties bone to bone and stops the joint moving too far', 'हड्डी को हड्डी से बाँधता है और जोड़ को ज़्यादा हिलने से रोकता है', 'Dense collagen fibres in parallel rows', 'कतार में सघन कोलेजन रेशे', 'Overstretching is a sprain', 'ज़्यादा खिंचने पर मोच'],
  fascia: ['फेशिया (मांसपेशी की झिल्ली)', 'Thin tough sheet', 'पतली मज़बूत चादर', 'Wraps muscles, keeps them in place and passes force', 'मांसपेशियों को लपेटती, जगह पर रखती और बल पहुँचाती है', 'Dense connective tissue', 'सघन संयोजी ऊतक', 'High pressure inside a closed fascia space is an emergency (compartment syndrome)', 'बंद फेशिया में दबाव बढ़ना आपात स्थिति है (कम्पार्टमेंट सिंड्रोम)'],
  band: ['रेटिनाकुलम / एपोन्यूरोसिस (मज़बूत पट्टी)', 'Flat strong band', 'चपटी मज़बूत पट्टी', 'Holds tendons in place or joins muscle to bone', 'टेंडन को जगह पर रखती है या मांसपेशी को हड्डी से जोड़ती है', 'Dense collagen', 'सघन कोलेजन', '', ''],
  nerve: ['नस (तंत्रिका)', 'White cord that divides into finer branches', 'सफेद डोरी, जो बारीक शाखाओं में बँटती है', 'Carries messages between the brain or spinal cord and this area', 'दिमाग या स्पाइनल कॉर्ड और इस भाग के बीच संदेश ले जाती है', 'Axons with myelin, bundled in three sheaths', 'माइलिन वाले एक्सॉन, तीन परतों में बँधे', 'Damage causes numbness, tingling or weakness', 'चोट से सुन्नपन, झनझनाहट या कमज़ोरी'],
  brain: ['दिमाग का भाग', 'Part of the brain', 'दिमाग का एक भाग', 'Works with neighbouring areas of the brain', 'दिमाग के पास के भागों के साथ मिलकर काम करता है', 'Neurons and glial cells', 'न्यूरॉन और ग्लियल कोशिकाएँ', '', ''],
  organ: ['अंग का भाग', 'Part of an organ', 'अंग का एक भाग', 'Works as part of its organ', 'अपने अंग के साथ मिलकर काम करता है', '', '', '', ''],
};
export function hindiName(pack, n) { return card('human', pack, n, '', '', null, 1).hi; }
export function card(sp, pack, n, side, mat, size, l) {
  const o = {en: (side ? (side === 'l' ? 'Left ' : 'Right ') : '') + (side ? n[0].toLowerCase() + n.slice(1) : n), hi: '', rows: []}, add = (k, en, hi) => { const t = l ? hi : en; if (t) o.rows.push([L[k][l], t]); };
  const dim = size ? size.slice().sort((a, b) => b - a) : null, f = m => m >= .01 ? (m * 100).toFixed(m >= .1 ? 0 : 1) : null;
  const dimT = dim ? (f(dim[0]) ? [` In this model: about ${f(dim[0])} cm long, ${f(dim[1]) || '<1'} cm wide.`, ` इस मॉडल में: लगभग ${f(dim[0])} सेमी लंबा, ${f(dim[1]) || '1 से कम'} सेमी चौड़ा।`] : [` In this model: about ${(dim[0] * 1000).toFixed(0)} mm.`, ` इस मॉडल में: लगभग ${(dim[0] * 1000).toFixed(0)} मिमी।`]) : ['', ''];
  const shape = (en, hi) => add('shape', en + '.' + dimT[0], hi + '।' + dimT[1]);
  const gen = (g, place) => { const x = G[g]; o.hi = o.hi || x[0]; if (place) add('place', ...place); shape(x[1], x[2]); add('work', x[3], x[4]); add('tissue', x[5], x[6]); add('clinic', x[7], x[8]); };
  if (pack === 'bones') {
    const b = find('BONES', n); if (!b) { gen('organ'); return o; }
    o.hi = b[1]; add('place', 'Joins with: ' + b[7], 'इनसे जुड़ी: ' + b[8]); shape(b[3], b[4]); add('work', b[5], b[6] + '।'); add('tissue', ...HB[b[2]]); add('clinic', b[9], b[10]); return o;
  }
  if (pack === 'joints') {
    const b = find('JOINTS', n); if (!b) { gen('lig'); return o; }
    o.hi = b[1]; shape(/disc|pulposus/i.test(n) ? 'Round flat pad' : 'Soft tissue of a joint', /disc|pulposus/i.test(n) ? 'गोल चपटी गद्दी' : 'जोड़ का नरम ऊतक'); add('work', b[2], b[3]);
    add('tissue', /disc|menisc|symph|labrum/i.test(n) ? 'Fibrocartilage' : /bursa|sheath/i.test(n) ? 'Thin synovial membrane that makes slippery fluid' : /fat/i.test(n) ? 'Fat tissue' : 'Dense collagen tissue', /disc|menisc|symph|labrum/i.test(n) ? 'फाइब्रोकार्टिलेज' : /bursa|sheath/i.test(n) ? 'पतली साइनोवियल झिल्ली, जो चिकना द्रव बनाती है' : /fat/i.test(n) ? 'चर्बी का ऊतक' : 'सघन कोलेजन ऊतक'); add('clinic', b[4], b[5]); return o;
  }
  if (pack === 'fascia') { gen('fascia'); return o; }
  if (pack === 'arteries' || pack === 'veins' || pack === 'heart' && /arter|vein|sinus/i.test(n)) {
    const v = find('VESSELS', n), a = v ? [v[1], v[2]] : ['nearby tissues', 'आसपास के ऊतक'], art = pack === 'arteries' || /arter/i.test(n), pul = art ? mat === 'vein' : mat === 'art';
    o.hi = art ? 'धमनी' : 'शिरा'; add('place', `Area: ${a[0]}`, `क्षेत्र: ${a[1]}`); shape(art ? 'Round tube with a thick, springy wall' : 'Tube with a thin, soft wall', art ? 'मोटी, लचीली दीवार वाली गोल नली' : 'पतली, नरम दीवार वाली नली');
    if (/portal/i.test(n)) add('work', 'Takes food-rich blood from the gut to the liver first, before it reaches the heart', 'आँतों से पोषक तत्व वाला खून पहले लिवर में ले जाती है, फिर वह दिल तक जाता है');
    else if (pul) add('work', art ? 'Special artery: carries oxygen-poor blood from the heart to the lungs' : 'Special vein: brings oxygen-rich blood from the lungs to the heart', art ? 'खास धमनी: कम ऑक्सीजन वाला खून दिल से फेफड़ों में ले जाती है' : 'खास शिरा: ऑक्सीजन वाला खून फेफड़ों से दिल में लाती है');
    else add('work', art ? `Carries oxygen-rich blood from the heart to: ${a[0]}` : `Brings used blood back towards the heart from: ${a[0]}`, art ? `ऑक्सीजन वाला खून दिल से यहाँ पहुँचाती है: ${a[1]}` : `इस्तेमाल हुआ खून यहाँ से दिल की ओर लौटाती है: ${a[1]}`);
    add('tissue', art ? 'Three layers: intima, thick muscular media, adventitia' : 'Three thin layers; limb veins have valves that stop backflow', art ? 'तीन परतें: इंटिमा, मोटी मांसल मीडिया, एडवेंटिशिया' : 'तीन पतली परतें; हाथ-पैर की शिराओं में वाल्व खून को उल्टा जाने से रोकते हैं');
    add('clinic', art ? 'Fat deposits can narrow arteries (atherosclerosis)' : 'Weak valves cause varicose veins; clots cause thrombosis', art ? 'चर्बी जमने से धमनी सँकरी होती है (एथेरोस्क्लेरोसिस)' : 'कमज़ोर वाल्व से वेरिकोज़ वेन; थक्के से थ्रोम्बोसिस'); return o;
  }
  if (pack === 'muscles') {
    const m = find('MUSCLES', n), b = !/diaphragm/i.test(n) || !find('ORGANS', n) ? null : find('ORGANS', n); if (b) return organ(b);
    if (!m || /retinac|aponeur|ligament|linea|tract|arch/i.test(n)) { gen('band'); return o; }
    const g = WORDS.group[m[1]]; o.hi = g[1] + ' की मांसपेशी'; add('place', `Muscle of the ${g[0]}`, `${g[1]} की मांसपेशी`); shape('Red fleshy belly with pale tendons at the ends', 'लाल मांसल भाग, सिरों पर हल्के रंग के टेंडन');
    const act = m[2].split(',').map(x => x.split(' ')); add('work', act.map(([a, p]) => `${WORDS.act[a][0]} ${WORDS.partEn[p] || p}`).join('. '), act.map(([a, p]) => `${WORDS.part[p]}: ${WORDS.act[a][1]}`).join('। '));
    add('nerve', m[3], m[3]); add('tissue', 'Skeletal muscle: long striped fibres with many nuclei, under our control', 'कंकाल मांसपेशी: धारीदार लंबे रेशे, कई केंद्रक, हमारी इच्छा से चलती है'); add('clinic', 'Overstretching or tearing is a muscle strain', 'ज़्यादा खिंचने या फटने को स्ट्रेन कहते हैं'); return o;
  }
  function organ(b) { o.hi = b[1]; add('place', b[4], b[5]); shape(b[2], b[3]); add('work', b[6], b[7]); add('tissue', b[8], b[9]); add('clinic', b[10], b[11]); return o; }
  const nv = find('NERVES', n), org = find('ORGANS', n);
  if (pack === 'brain' || pack === 'nerves' && mat === 'nerve' || nv && !(org && /organs|lymph|repro|skin/.test(pack) && !/lobe of brain|cortex|gyrus|bulb|white matter|cerebell|brainstem|spinal|^brain/i.test(n))) {
    if (org && /cochlea|semicirc|pineal|hypophysis/i.test(n)) return organ(org);
    const k = pack === 'brain' || /brain|cortex|gyrus|cerebell/i.test(n) ? 'brain' : 'nerve';
    if (!nv) { if (org && pack !== 'brain' && mat !== 'nerve') return organ(org); gen(k); return o; }
    o.hi = nv[1]; shape(G[k][1], G[k][2]); add('work', nv[2], nv[3]); add('tissue', G[k][5], G[k][6]); add('clinic', nv[4] || G[k][7], nv[5] || G[k][8]); return o;
  }
  if (org) return organ(org);
  gen('organ'); return o;
}
