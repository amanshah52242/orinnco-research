// ORINNCO Body Lens: the moving body. Each process has steps: [English, Hindi, part to light up].
export const RATE = {human: [72, 15, 1], dog: [90, 20, .45], cat: [150, 25, .22], horse: [36, 12, 1.15], bird: [220, 28, .13]}; // beats, breaths a minute at rest (typical), size
export const PROC = {
  heart: {icon: '❤️', name: ['Heart pumping', 'दिल की धड़कन'], packs: ['heart', 'bones'], flows: ['art', 'vein', 'pa', 'pv'], steps: [
    ['1. The two atria squeeze and push blood down into the ventricles.', '1. दोनों एट्रियम सिकुड़कर खून नीचे वेंट्रिकल में भेजते हैं।', 'atrium'],
    ['2. The ventricles squeeze. The right one sends blood to the lungs, the left one to the whole body. Valves shut: "lub".', '2. वेंट्रिकल सिकुड़ते हैं। दायाँ खून फेफड़ों में, बायाँ पूरे शरीर में भेजता है। वाल्व बंद: "लब"।', 'ventricle|^heart'],
    ['3. The heart relaxes and fills again. The exit valves shut: "dub".', '3. दिल ढीला होकर फिर भरता है। बाहर के वाल्व बंद: "डब"।', '']]},
  blood: {icon: '🩸', name: ['Blood circulation', 'खून का चक्कर'], packs: ['heart', 'organs'], flows: ['art', 'vein', 'pa', 'pv'], steps: [
    ['The left ventricle pushes oxygen-rich (red) blood into the aorta and arteries.', 'बायाँ वेंट्रिकल ऑक्सीजन वाला (लाल) खून एओर्टा और धमनियों में भेजता है।', 'left ventricle|^heart', 'art'],
    ['In tiny capillaries, blood gives oxygen and food to cells and picks up carbon dioxide.', 'बारीक कैपिलरी में खून कोशिकाओं को ऑक्सीजन और पोषण देता है और कार्बन डाइऑक्साइड लेता है।', '', 'art'],
    ['Veins bring this used blood (drawn blue here; really dark red) back to the right atrium.', 'शिराएँ यह इस्तेमाल हुआ खून (यहाँ नीला दिखाया है, असल में गहरा लाल) दाएँ एट्रियम में लाती हैं।', 'right atrium|^heart', 'vein'],
    ['The right ventricle sends it to the lungs.', 'दायाँ वेंट्रिकल इसे फेफड़ों में भेजता है।', 'right ventricle|^heart', 'pa'],
    ['In the lungs it takes fresh oxygen and returns to the left atrium. One full round takes about one minute in a resting person.', 'फेफड़ों में ताज़ी ऑक्सीजन लेकर बाएँ एट्रियम में लौटता है। आराम में मनुष्य में एक पूरा चक्कर लगभग एक मिनट का है।', 'left atrium|lung', 'pv']]},
  breath: {icon: '🫁', name: ['Breathing', 'साँस'], packs: ['organs', 'bones', 'muscles'], only: {muscles: 'diaphragm|intercostal'}, flows: ['air'], steps: [
    ['Breathing in: the diaphragm goes down, the ribs rise, the lungs fill and oxygen (light blue) comes in.', 'साँस अंदर: डायफ्राम नीचे, पसलियाँ ऊपर, फेफड़े भरते हैं और ऑक्सीजन (हल्की नीली) अंदर आती है।', 'lung|diaphragm'],
    ['Breathing out: the diaphragm relaxes upward and carbon dioxide (grey) goes out.', 'साँस बाहर: डायफ्राम ढीला होकर ऊपर जाता है और कार्बन डाइऑक्साइड (स्लेटी) बाहर जाती है।', 'trachea']],
    bird: [['Birds have no diaphragm. The breastbone moves and the air sacs fill like bellows.', 'पक्षी में डायफ्राम नहीं होता। छाती की हड्डी हिलती है और हवा की थैलियाँ धौंकनी जैसी भरती हैं।', 'air sac'], ['Air sacs push fresh air one way through the stiff lungs, even while breathing out.', 'हवा की थैलियाँ साँस छोड़ते समय भी ताज़ी हवा फेफड़ों से एक ही दिशा में भेजती हैं।', 'lung']]},
  hormone: {icon: '🧪', name: ['Hormones', 'हार्मोन'], packs: ['organs', 'heart', 'brain', 'bones'], flows: [], steps: []},
  digest: {icon: '🍎', name: ['Digestion', 'पाचन'], packs: ['organs'], flows: ['gut'], steps: [
    ['Mouth: teeth break the food and saliva starts digesting starch.', 'मुँह: दाँत खाना तोड़ते हैं और लार स्टार्च पचाना शुरू करती है।', 'tongue|parotid|crop'],
    ['Food pipe: muscle waves push food down in a few seconds.', 'खाने की नली: मांसपेशी की लहरें कुछ सेकंड में खाना नीचे ले जाती हैं।', 'oesophagus'],
    ['Stomach: acid and pepsin turn food into a thick soup in about 2 to 5 hours (human).', 'पेट: अम्ल और पेप्सिन लगभग 2 से 5 घंटे में खाने को गाढ़ा घोल बनाते हैं (मनुष्य)।', 'stomach'],
    ['Duodenum: bile from the liver and juice from the pancreas join in.', 'ड्यूओडेनम: लिवर का पित्त और अग्न्याशय का रस मिलता है।', 'duodenum|liver|pancreas|gallbladder'],
    ['Small intestine: food molecules pass into the blood. Most absorption happens here.', 'छोटी आँत: पोषक तत्व खून में जाते हैं। सबसे ज़्यादा अवशोषण यहीं होता है।', 'jejunum|ileum|intestine'],
    ['Large intestine: water is taken back and stool forms. This can take a day or more.', 'बड़ी आँत: पानी वापस सोखा जाता है और मल बनता है। इसमें एक दिन या ज़्यादा लग सकता है।', 'colon|caecum|rectum|cloaca']]},
  urine: {icon: '💧', name: ['Making urine', 'पेशाब बनना'], packs: ['organs', 'heart'], flows: ['urine', 'art', 'vein'], steps: [
    ['Kidneys filter about 180 litres of fluid from blood in a day (adult human).', 'गुर्दे दिन में खून से लगभग 180 लीटर द्रव छानते हैं (वयस्क मनुष्य)।', 'kidney'],
    ['About 99% of the water goes back to the blood. Wastes such as urea stay behind.', 'लगभग 99% पानी खून में लौट जाता है। यूरिया जैसा कचरा रह जाता है।', 'kidney'],
    ['The ureters squeeze urine down to the bladder in small waves.', 'यूरेटर छोटी लहरों में पेशाब मूत्राशय तक ले जाते हैं।', 'ureter'],
    ['The bladder stretches as it fills. Its nerves tell the brain when it is time to go.', 'मूत्राशय भरने पर फैलता है। इसकी नसें दिमाग को बताती हैं कि अब जाना है।', 'bladder']],
    bird: [['Bird kidneys turn waste into white uric acid paste to save water.', 'पक्षी के गुर्दे पानी बचाने के लिए कचरे को सफेद यूरिक अम्ल का पेस्ट बनाते हैं।', 'kidney'], ['There is no bladder. The paste leaves with stool through the cloaca.', 'मूत्राशय नहीं होता। पेस्ट मल के साथ क्लोएका से निकलता है।', 'cloaca']]},
  nerve: {icon: '⚡', name: ['Nerve signals', 'नस के संकेत'], packs: ['brain', 'nerves', 'organs', 'bones'], flows: ['nerve'], steps: [
    ['The brain decides to move. An electric signal starts in its motor area.', 'दिमाग हिलने का फैसला करता है। मोटर क्षेत्र से बिजली का संकेत शुरू होता है।', 'precentral|^brain|sensorimotor'],
    ['The signal runs down the spinal cord and out through a nerve, at up to about 120 metres a second.', 'संकेत स्पाइनल कॉर्ड से नीचे और नस से बाहर जाता है, लगभग 120 मीटर प्रति सेकंड तक।', 'spinal cord|sciatic|median nerve'],
    ['The nerve ending releases acetylcholine and the muscle pulls the bone.', 'नस का सिरा एसिटाइलकोलीन छोड़ता है और मांसपेशी हड्डी को खींचती है।', ''],
    ['Touch and pain signals (green) travel the other way, back to the brain.', 'स्पर्श और दर्द के संकेत (हरे) उल्टी दिशा में दिमाग तक जाते हैं।', 'postcentral|^brain']]},
  lymph: {icon: '🛡️', name: ['Immunity and lymph', 'रोग से रक्षा और लिम्फ'], packs: ['lymph', 'organs', 'bones'], flows: ['lymph'], steps: [
    ['Extra fluid between cells enters lymph vessels.', 'कोशिकाओं के बीच का अतिरिक्त द्रव लिम्फ नलियों में जाता है।', ''],
    ['Lymph nodes check it. White cells here catch germs, so nodes swell in infection.', 'लिम्फ नोड इसे जाँचते हैं। यहाँ सफेद कोशिकाएँ कीटाणु पकड़ती हैं, इसलिए संक्रमण में नोड सूजते हैं।', 'nodes'],
    ['The spleen cleans blood, and the thymus trains T cells.', 'तिल्ली खून साफ करती है और थाइमस T कोशिकाओं को तैयार करता है।', 'spleen|thymus'],
    ['Clean lymph joins the blood near the collar bones.', 'साफ लिम्फ हँसली के पास खून में मिल जाता है।', '']]},
};
// hormone: short name, gland, targets, colour, [gland en, hi], [when released en, hi], [effect en, hi]
export const HORMONES = [
  ['Adrenaline', 'suprarenal|adrenal', ['ventricle|^heart', 'lung'], '#ff7043', ['Adrenal gland (medulla)', 'एड्रिनल ग्रंथि (मेडुला)'], ['Fear, danger or exercise', 'डर, खतरा या व्यायाम'], ['Heart beats faster, airways open, sugar goes up', 'दिल तेज़, साँस की नली खुली, शुगर बढ़ती है']],
  ['Insulin', '^pancreas', ['liver', 'jejunum|kidney'], '#42a5f5', ['Pancreas (beta cells)', 'अग्न्याशय (बीटा कोशिकाएँ)'], ['Sugar rises after food', 'खाने के बाद शुगर बढ़ना'], ['Liver, muscle and fat take in sugar, so blood sugar falls', 'लिवर, मांसपेशी और चर्बी शुगर लेते हैं, खून की शुगर घटती है']],
  ['Glucagon', '^pancreas', ['liver'], '#ab47bc', ['Pancreas (alpha cells)', 'अग्न्याशय (अल्फा कोशिकाएँ)'], ['Long gap without food', 'देर तक खाना न खाना'], ['Liver releases stored sugar', 'लिवर जमा शुगर छोड़ता है']],
  ['TSH', 'adenohypo|brainstem', ['thyroid gland'], '#ffd54f', ['Front pituitary, under the brain', 'आगे की पिट्यूटरी, दिमाग के नीचे'], ['Thyroid hormone is low', 'थायरॉइड हार्मोन कम होना'], ['Tells the thyroid to make T3 and T4', 'थायरॉइड को T3 और T4 बनाने को कहता है']],
  ['T3 / T4', '^thyroid gland', ['ventricle|^heart', 'liver', 'bladder'], '#ffb300', ['Thyroid gland', 'थायरॉइड ग्रंथि'], ['TSH from the pituitary', 'पिट्यूटरी का TSH'], ['Raises body heat, heart rate and energy use in almost all cells', 'लगभग सभी कोशिकाओं में गर्मी, धड़कन और ऊर्जा की खपत बढ़ाता है']],
  ['Growth hormone', 'adenohypo|brainstem', ['^femur|^humerus', 'liver'], '#66bb6a', ['Front pituitary', 'आगे की पिट्यूटरी'], ['Deep sleep, exercise, fasting', 'गहरी नींद, व्यायाम, उपवास'], ['Bones and muscles grow, partly through IGF-1 from the liver', 'हड्डी और मांसपेशी बढ़ती है, कुछ हद तक लिवर के IGF-1 से']],
  ['ACTH', 'adenohypo|brainstem', ['suprarenal|adrenal'], '#26c6da', ['Front pituitary', 'आगे की पिट्यूटरी'], ['Stress, and early morning', 'तनाव, और सुबह-सुबह'], ['Tells the adrenal gland to make cortisol', 'एड्रिनल को कॉर्टिसोल बनाने को कहता है']],
  ['Cortisol', 'suprarenal|adrenal', ['liver', 'spleen'], '#8d6e63', ['Adrenal gland (cortex)', 'एड्रिनल ग्रंथि (कॉर्टेक्स)'], ['ACTH, in stress', 'ACTH, तनाव में'], ['Raises sugar and calms inflammation', 'शुगर बढ़ाता है और सूजन घटाता है']],
  ['Aldosterone', 'suprarenal|adrenal', ['kidney'], '#ec407a', ['Adrenal gland (cortex)', 'एड्रिनल ग्रंथि (कॉर्टेक्स)'], ['Low blood pressure or salt', 'BP या नमक कम होना'], ['Kidneys keep salt and water, pressure rises', 'गुर्दे नमक और पानी रोकते हैं, BP बढ़ता है']],
  ['ADH (vasopressin)', 'neurohypo|brainstem', ['kidney'], '#29b6f6', ['Back pituitary (made in the hypothalamus)', 'पीछे की पिट्यूटरी (हाइपोथैलेमस में बनता है)'], ['Too little water in the body', 'शरीर में पानी की कमी'], ['Kidneys save water, urine gets darker', 'गुर्दे पानी बचाते हैं, पेशाब गाढ़ा होता है']],
  ['Melatonin', 'pineal', ['hypothal|occipital lobe|^brain', '^thyroid gland'], '#7e57c2', ['Pineal gland', 'पीनियल ग्रंथि'], ['Darkness', 'अंधेरा'], ['Tells the brain and body that it is night, helps sleep', 'दिमाग और शरीर को रात का संकेत देता है, नींद में मदद']],
  ['PTH', 'parathyroid', ['^femur', 'kidney'], '#d4e157', ['Parathyroid glands', 'पैराथायरॉइड ग्रंथियाँ'], ['Low calcium in blood', 'खून में कैल्शियम कम होना'], ['Takes calcium from bone, kidneys save calcium and switch on vitamin D', 'हड्डी से कैल्शियम लेता है, गुर्दे कैल्शियम बचाते और विटामिन D चालू करते हैं']],
  ['EPO', '^kidney', ['^hip bone|^sternum|^femur'], '#ef5350', ['Kidneys', 'गुर्दे'], ['Low oxygen, such as at high altitude', 'ऑक्सीजन कम होना, जैसे पहाड़ पर'], ['Bone marrow makes more red blood cells', 'बोन मैरो ज़्यादा लाल रक्त कोशिकाएँ बनाता है']],
];
