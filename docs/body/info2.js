// ORINNCO Body Lens: organs, brain, nerves, muscles and vessels.
// organ: pattern | Hindi | shape en | shape hi | place en | place hi | work en | work hi | tissue en | tissue hi | clinic en | clinic hi
export const ORGANS = String.raw`
^(left ventricle)|बायाँ वेंट्रिकल|Cone with the thickest wall of the heart|शंकु जैसा, दिल की सबसे मोटी दीवार|Lower left part of the heart, makes its tip|दिल का निचला बायाँ भाग, इसी से नोक बनती है|Pumps oxygen-rich blood into the aorta for the whole body|ऑक्सीजन वाला खून एओर्टा में, पूरे शरीर के लिए पंप करता है|Cardiac muscle|हृदय की मांसपेशी|A blocked coronary artery here causes a heart attack|यहाँ की कोरोनरी धमनी बंद होने से हार्ट अटैक होता है
^(right ventricle)|दायाँ वेंट्रिकल|Crescent shape with a thinner wall|अर्धचंद्र जैसा, पतली दीवार|Front of the heart|दिल का सामने का भाग|Pumps oxygen-poor blood to the lungs|कम ऑक्सीजन वाला खून फेफड़ों में भेजता है|Cardiac muscle|हृदय की मांसपेशी||
^(left atrium)|बायाँ एट्रियम|Thin-walled chamber|पतली दीवार वाला कक्ष|Back of the heart|दिल के पीछे|Receives oxygen-rich blood from the lungs|फेफड़ों से ऑक्सीजन वाला खून लेता है|Cardiac muscle|हृदय की मांसपेशी|Clots can form here in atrial fibrillation|एट्रियल फिब्रिलेशन में यहाँ थक्का बन सकता है
^(right atrium)|दायाँ एट्रियम|Thin-walled chamber; holds the natural pacemaker (SA node)|पतली दीवार वाला कक्ष; इसी में प्राकृतिक पेसमेकर (SA नोड) है|Right edge of the heart|दिल का दायाँ किनारा|Receives used blood from the body and starts each heartbeat|शरीर से लौटा खून लेता है और हर धड़कन शुरू करता है|Cardiac muscle|हृदय की मांसपेशी||
leaflet|दिल के वाल्व की पत्ती|Thin, tough flap|पतली, मज़बूत पत्ती|Between chambers, or at the start of a great artery|कक्षों के बीच या बड़ी धमनी की शुरुआत में|Lets blood go one way only. Closing makes the "lub-dub" sound|खून को एक ही दिशा में जाने देती है। बंद होने पर "लब-डब" आवाज़ आती है|Fibrous tissue covered by endothelium|रेशेदार ऊतक, ऊपर एंडोथीलियम|Leaking or narrow valves cause a murmur|वाल्व रिसने या सँकरा होने पर मर्मर सुनाई देता है
papillary muscle|पैपिलरी मांसपेशी|Finger-like muscle inside a ventricle|वेंट्रिकल के अंदर उंगली जैसी मांसपेशी|Joined to valve flaps by thin cords|पतली डोरियों से वाल्व की पत्तियों से जुड़ी|Stops the valve turning inside out|वाल्व को उलटने से रोकती है|Cardiac muscle|हृदय की मांसपेशी||
^heart|दिल (हृदय)|Hollow muscular cone, about the size of a fist in humans, with 4 chambers|खोखला मांसपेशी का शंकु, मनुष्य में मुट्ठी जितना, 4 कक्षों वाला|Middle of the chest, tip to the left|छाती के बीच, नोक बाईं ओर|Right side sends blood to the lungs, left side to the whole body|दायाँ भाग खून फेफड़ों में, बायाँ भाग पूरे शरीर में भेजता है|Cardiac muscle (myocardium) between endocardium and epicardium|हृदय की मांसपेशी (मायोकार्डियम), अंदर एंडोकार्डियम, बाहर एपिकार्डियम|Blocked coronary arteries cause a heart attack|कोरोनरी धमनी बंद होने से हार्ट अटैक होता है
(lobe of.*lung|^lung)|फेफड़ा|Soft, spongy, cone-shaped. Humans have 3 lobes on the right, 2 on the left|नरम, स्पंज जैसा, शंकु के आकार का। मनुष्य में दाएँ 3 और बाएँ 2 भाग (लोब)|Both sides of the chest, around the heart|छाती के दोनों ओर, दिल के आसपास|Takes oxygen into blood and removes carbon dioxide. Bird lungs stay stiff and air sacs push air through them|खून में ऑक्सीजन लेता और कार्बन डाइऑक्साइड निकालता है। पक्षी के फेफड़े सख्त रहते हैं, हवा की थैलियाँ हवा चलाती हैं|Alveoli lined by very thin cells (air capillaries in birds)|बहुत पतली कोशिकाओं वाले एल्वियोली (पक्षी में एयर कैपिलरी)|Pneumonia, asthma, tuberculosis|निमोनिया, अस्थमा, टीबी
^air sac|हवा की थैली|Thin, see-through bag|पतली, पारदर्शी थैली|Around the organs and into some bones|अंगों के आसपास और कुछ हड्डियों के अंदर|Works like a bellows, so fresh air flows one way through bird lungs|धौंकनी की तरह काम करती है, जिससे पक्षी के फेफड़ों में हवा एक ही दिशा में बहती है|Very thin epithelium with few blood vessels|बहुत पतली परत, कम रक्तवाहिनियाँ||
pleura|प्लूरा (फेफड़े की झिल्ली)|Two thin wet layers|दो पतली गीली परतें|Around each lung|हर फेफड़े के चारों ओर|Lets the lung slide without rubbing|फेफड़े को बिना रगड़ फिसलने देती है|Mesothelium|मीसोथीलियम|Fluid here is pleural effusion|यहाँ पानी भरना प्लूरल इफ्यूज़न है
^trachea|ट्रेकिया (साँस की नली)|Tube kept open by cartilage rings (C-shaped in mammals, full rings in birds)|कार्टिलेज की रिंगों से खुली नली (स्तनधारियों में C आकार, पक्षी में पूरी)|Front of the neck, in front of the food pipe|गर्दन के आगे, खाने की नली के सामने|Carries air to and from the lungs|फेफड़ों तक हवा ले जाती और लाती है|Ciliated cells and mucus trap dust|बारीक रोम और म्यूकस धूल पकड़ते हैं||
(bronchus|bronchi)|ब्रोंकस (साँस की शाखा)|Branching tube|शाखाओं में बँटी नली|Inside the lung|फेफड़े के अंदर|Takes air to one part of the lung|फेफड़े के एक भाग तक हवा पहुँचाती है|Cartilage, smooth muscle, ciliated lining|कार्टिलेज, चिकनी मांसपेशी, रोम वाली परत|Narrows in asthma|अस्थमा में सँकरी हो जाती है
(larynx|epiglottis)|स्वरयंत्र|Box of cartilages; the epiglottis is its leaf-shaped lid|कार्टिलेज का डिब्बा; एपिग्लॉटिस इसका पत्ती जैसा ढक्कन है|Top of the windpipe|साँस की नली के ऊपर|Makes voice and keeps food out of the airway|आवाज़ बनाता है और खाना साँस की नली में जाने से रोकता है|Cartilage with a mucous lining|कार्टिलेज, ऊपर म्यूकस परत||
^syrinx|सिरिंक्स (पक्षी का स्वरयंत्र)|Small chamber with thin vibrating walls|पतली कंपन करने वाली दीवारों का छोटा कक्ष|Where the windpipe splits, near the heart|जहाँ साँस की नली बँटती है, दिल के पास|Makes bird song|पक्षी की आवाज़ और गीत यहीं बनता है|Cartilage and thin membranes|कार्टिलेज और पतली झिल्ली||
(segment of liver|^liver)|लिवर (यकृत)|Largest gland, wedge-shaped, red-brown|सबसे बड़ी ग्रंथि, पच्चर जैसी, लाल-भूरी|Upper right belly under the diaphragm in humans|मनुष्य में पेट के ऊपर दाईं ओर, डायफ्राम के नीचे|Makes bile, stores sugar, cleans blood, makes blood proteins|पित्त बनाता है, शुगर जमा करता है, खून साफ करता है, खून के प्रोटीन बनाता है|Hepatocytes in six-sided lobules|छह कोनों वाले लोब्यूल में हेपेटोसाइट कोशिकाएँ|Hepatitis, fatty liver, cirrhosis|हेपेटाइटिस, फैटी लिवर, सिरोसिस
^gallbladder|पित्ताशय|Small pear-shaped bag|नाशपाती जैसी छोटी थैली|Under the liver|लिवर के नीचे|Stores bile and releases it after a fatty meal|पित्त जमा करता है और चिकनाई वाले खाने पर छोड़ता है|Columnar lining, smooth muscle|कॉलमनार परत, चिकनी मांसपेशी|Gallstones|पित्त की पथरी
(bile duct|pancreatic duct)|नली (पित्त/अग्न्याशय)|Thin tube|पतली नली|Opens into the duodenum|ड्यूओडेनम में खुलती है|Carries bile or digestive juice|पित्त या पाचक रस ले जाती है|Columnar epithelium|कॉलमनार एपिथीलियम|A stone here causes jaundice or pancreatitis|यहाँ पथरी से पीलिया या अग्न्याशय की सूजन
^crop|क्रॉप (दाने की थैली)|Soft, stretchable pouch|नरम, फैलने वाली थैली|Base of the neck|गर्दन के नीचे|Stores and softens food; pigeons also feed chicks from it|दाना जमा और नरम करती है; कबूतर इसी से बच्चों को खिलाता है|Stratified epithelium|कई परतों वाला एपिथीलियम||
^proventriculus|ग्रंथि वाला पेट|Spindle shape|तकली जैसा|Before the gizzard|गिज़ार्ड से पहले|Adds acid and enzymes to food|खाने में अम्ल और एंज़ाइम मिलाता है|Glandular mucosa|ग्रंथियों वाली परत||
^gizzard|गिज़ार्ड (पेषणी)|Thick, round and very muscular|मोटा, गोल और बहुत मांसल|After the glandular stomach|ग्रंथि वाले पेट के बाद|Grinds seeds with small stones, since birds have no teeth|छोटे कंकड़ों से दाना पीसता है, क्योंकि पक्षी के दाँत नहीं होते|Smooth muscle with a hard inner lining|चिकनी मांसपेशी, अंदर सख्त परत||
^cloaca|क्लोएका|Short chamber|छोटा कक्ष|End of the gut|आँत के अंत में|Common exit for stool, urine and eggs|मल, मूत्र और अंडे का एक ही रास्ता|Mucosa|म्यूकोसा||
^stomach|पेट (आमाशय)|J-shaped bag that stretches|J आकार की फैलने वाली थैली|Upper left belly in humans|मनुष्य में पेट के ऊपर बाईं ओर|Mixes food with acid and pepsin to start protein digestion|खाने में अम्ल और पेप्सिन मिलाकर प्रोटीन का पाचन शुरू करता है|Mucosa with gastric glands, 3 muscle layers|गैस्ट्रिक ग्रंथियाँ, मांसपेशी की 3 परतें|Ulcers, often from H. pylori|अल्सर, अक्सर H. pylori से
^duodenum|ड्यूओडेनम (छोटी आँत का पहला भाग)|C-shaped tube|C आकार की नली|Around the head of the pancreas|अग्न्याशय के सिर के चारों ओर|Mixes food with bile and pancreatic juice|खाने में पित्त और पाचक रस मिलाता है|Villi and Brunner glands|विलाई और ब्रूनर ग्रंथियाँ||
^(jejunum|ileum|intestine)|छोटी आँत|Long folded tube, about 6 m in an adult human|लंबी मुड़ी नली, वयस्क मनुष्य में लगभग 6 मीटर|Middle of the belly|पेट के बीच में|Digests food and absorbs nutrients|खाना पचाती और पोषक तत्व सोखती है|Villi and microvilli give a huge surface|विलाई और माइक्रोविलाई से बहुत बड़ी सतह||
(appendix|caecum)|अपेंडिक्स / सीकम|Blind pouch; the appendix is a worm-like tube|बंद थैली; अपेंडिक्स कीड़े जैसी नली|Start of the large intestine|बड़ी आँत की शुरुआत|Holds gut bacteria; the appendix has immune tissue. Very large in horses|आँत के बैक्टीरिया रखता है; अपेंडिक्स में रोग-रक्षा ऊतक। घोड़े में बहुत बड़ा|Mucosa with lymph tissue|म्यूकोसा, लिम्फ ऊतक के साथ|Appendicitis: pain moving to the lower right belly|अपेंडिसाइटिस: दर्द पेट के नीचे दाईं ओर जाता है
(colon|taenia)|बड़ी आँत (कोलन)|Wide tube with pouches|चौड़ी नली, थैलियों जैसी बनावट|Frames the small intestine|छोटी आँत के चारों ओर|Takes back water and forms stool|पानी वापस सोखती और मल बनाती है|Goblet cells, no villi|गॉब्लेट कोशिकाएँ, विलाई नहीं|Constipation, colitis, colon cancer|कब्ज़, कोलाइटिस, कोलन कैंसर
^rectum|मलाशय|Straight last part of the gut|आँत का सीधा आखिरी भाग|In front of the sacrum|सेक्रम के आगे|Stores stool before it leaves|मल को निकलने से पहले रोकता है|Columnar mucosa|कॉलमनार म्यूकोसा||
^pancreas|अग्न्याशय (पैंक्रियाज़)|Long, soft, lobed gland|लंबी, नरम, दानेदार ग्रंथि|Behind the stomach|पेट के पीछे|Makes digestive juice, and the hormones insulin and glucagon|पाचक रस, और इंसुलिन व ग्लूकागन हार्मोन बनाता है|Acini, and islets of Langerhans|एसिनाई और लैंगरहैंस के आइलेट|Too little insulin action causes diabetes|इंसुलिन का असर कम होने से डायबिटीज़ होती है
^oesophagus|खाने की नली|Muscular tube, about 25 cm in humans|मांसपेशी की नली, मनुष्य में लगभग 25 सेमी|Behind the windpipe|साँस की नली के पीछे|Squeezes food down to the stomach|खाने को दबाते हुए पेट तक ले जाती है|Stratified squamous epithelium|कई परतों वाला स्क्वैमस एपिथीलियम|Acid rising here gives heartburn|अम्ल ऊपर आने से सीने में जलन
(nasopharynx|oropharynx|laryngopharynx|nasal cavity)|ग्रसनी / नाक का रास्ता|Muscular passage lined by mucosa|म्यूकोसा वाली मांसपेशी की नली|Behind the nose, mouth and larynx|नाक, मुँह और स्वरयंत्र के पीछे|Path for air and food; the nose warms and filters air|हवा और खाने का रास्ता; नाक हवा गरम और साफ करती है|Respiratory or squamous epithelium|श्वसन या स्क्वैमस एपिथीलियम||
^tongue|जीभ|Muscular organ with tiny bumps (papillae)|छोटे दानों (पैपिला) वाला मांसल अंग|Floor of the mouth|मुँह के फर्श पर|Taste, moving food, speech|स्वाद, खाना घुमाना, बोलना|Skeletal muscle with taste buds|कंकाल मांसपेशी, स्वाद कलिकाएँ||
(palate|uvula)|तालू|Soft muscular flap|नरम मांसल परदा|Back of the mouth roof|मुँह की छत का पिछला भाग|Closes the nose while swallowing|निगलते समय नाक बंद करता है|Muscle and mucosa|मांसपेशी और म्यूकोसा||
(parotid|submandibular|sublingual)|लार ग्रंथि|Lobed gland with a duct|नली वाली दानेदार ग्रंथि|Around the jaw and under the tongue|जबड़े के पास और जीभ के नीचे|Makes saliva that wets food and starts starch digestion|लार बनाती है जो खाना गीला और स्टार्च पचाना शुरू करती है|Serous and mucous acini|सीरस और म्यूकस एसिनाई|Mumps swells the parotid|गलसुआ में पैरोटिड सूजती है
gingiva|मसूड़ा|Firm pink collar around teeth|दाँतों के चारों ओर सख्त गुलाबी परत|Covers the jaw edge|जबड़े के किनारे पर|Seals and protects tooth roots|दाँत की जड़ को ढकता और बचाता है|Stratified squamous epithelium|स्क्वैमस एपिथीलियम|Bleeds in gingivitis|सूजन में खून आता है
omentum|ओमेंटम (चर्बी की चादर)|Fatty apron|चर्बी की चादर|Hangs from the stomach over the intestines|पेट से लटककर आँतों को ढकती है|Stores fat and seals infected areas|चर्बी जमा करती और संक्रमण को घेरती है|Peritoneum with fat|चर्बी वाला पेरिटोनियम||
(mesocolon|meso-appendix)|आँत की झिल्ली|Double fold of thin membrane|पतली झिल्ली की दोहरी तह|Ties the gut to the back wall|आँत को पीछे की दीवार से बाँधती है|Carries vessels and nerves to the gut|आँत तक रक्तवाहिनी और नस ले जाती है|Peritoneum|पेरिटोनियम||
^kidney|गुर्दा (किडनी)|Bean-shaped in humans, about 11 cm; lobed in birds|मनुष्य में सेम के बीज जैसा, लगभग 11 सेमी; पक्षी में कई भागों वाला|Back wall of the belly, both sides of the spine|पेट की पिछली दीवार, रीढ़ के दोनों ओर|Filters blood, makes urine, balances water and salts, helps control blood pressure|खून छानकर पेशाब बनाता है, पानी-नमक का संतुलन और BP संभालता है|About 1 million nephrons in each human kidney|मनुष्य के हर गुर्दे में लगभग 10 लाख नेफ्रॉन|Stones, infection, kidney failure in uncontrolled diabetes|पथरी, संक्रमण, बिगड़ी डायबिटीज़ में किडनी फेल
^ureter|यूरेटर (मूत्रवाहिनी)|Thin muscular tube, 25 to 30 cm in humans|पतली मांसपेशी की नली, मनुष्य में 25 से 30 सेमी|From kidney to bladder|गुर्दे से मूत्राशय तक|Pushes urine down in waves|पेशाब को लहरों में नीचे धकेलती है|Transitional epithelium (urothelium)|ट्रांज़िशनल एपिथीलियम|A stone stuck here causes severe side pain|पथरी अटकने पर कमर के बगल में तेज़ दर्द
^urinary bladder|मूत्राशय|Balloon-like muscular bag|गुब्बारे जैसी मांसल थैली|Behind the pubis|प्यूबिस के पीछे|Stores urine, about 400 to 600 ml in an adult human|पेशाब जमा करता है, वयस्क में लगभग 400 से 600 मिली|Transitional epithelium, detrusor muscle|ट्रांज़िशनल एपिथीलियम, डिट्रसर मांसपेशी|Infection gives burning urination|संक्रमण में पेशाब में जलन
^urethra|मूत्रमार्ग|Tube|नली|From the bladder to outside|मूत्राशय से बाहर तक|Carries urine out|पेशाब बाहर ले जाता है|Transitional to squamous lining|ट्रांज़िशनल से स्क्वैमस परत||
^spleen|तिल्ली (प्लीहा)|Soft, purple, fist-sized in humans|नरम, बैंगनी, मनुष्य में मुट्ठी जितनी|Upper left belly under the ribs|पेट के ऊपर बाईं ओर, पसलियों के नीचे|Removes old red cells and fights germs in blood|पुरानी लाल कोशिकाएँ हटाती और खून के कीटाणुओं से लड़ती है|Red pulp and white pulp|रेड पल्प और व्हाइट पल्प|Enlarges in malaria; bleeds a lot if torn|मलेरिया में बढ़ती है; फटने पर बहुत खून बहता है
thymus|थाइमस|Two-lobed soft gland, large in children|दो भागों की नरम ग्रंथि, बच्चों में बड़ी|Behind the breastbone|छाती की हड्डी के पीछे|Trains T cells and makes thymosin|T कोशिकाओं को तैयार करती है, थाइमोसिन बनाती है|Cortex and medulla with Hassall corpuscles|कॉर्टेक्स और मेडुला, हैसल कॉर्पसल||
tonsil|टॉन्सिल|Almond-shaped|बादाम जैसा|Both sides of the throat|गले के दोनों ओर|Catches germs entering by mouth|मुँह से आने वाले कीटाणु पकड़ता है|Lymph follicles|लिम्फ फॉलिकल|Tonsillitis|टॉन्सिल की सूजन
nodes?$|लिम्फ नोड|Small bean-shaped lump|सेम जैसी छोटी गाँठ|In groups along lymph vessels|लिम्फ नलियों के साथ समूह में|Filters lymph and makes defence cells|लिम्फ छानता और रक्षा कोशिकाएँ बनाता है|Cortex with follicles, medulla|फॉलिकल वाला कॉर्टेक्स, मेडुला|Swells in infection or cancer nearby|पास के संक्रमण या कैंसर में सूजता है
^thyroid gland|थायरॉइड ग्रंथि|Butterfly shape|तितली के आकार की|Front of the neck below the Adam's apple|गले के आगे, उभार के नीचे|Makes T3 and T4 that set body speed (metabolism), and calcitonin|T3 और T4 हार्मोन से शरीर की चाल (मेटाबॉलिज़्म) तय करती है, और कैल्सिटोनिन|Follicles filled with colloid|कोलॉइड से भरे फॉलिकल|Low: tired, weight gain. High: fast heart, weight loss. Lack of iodine: goitre|कम: थकान, वज़न बढ़ना। ज़्यादा: तेज़ धड़कन, वज़न घटना। आयोडीन की कमी: घेंघा
parathyroid|पैराथायरॉइड|Rice-grain size, usually 4|चावल के दाने जितनी, आमतौर पर 4|Behind the thyroid|थायरॉइड के पीछे|Makes PTH that raises blood calcium|PTH हार्मोन से खून का कैल्शियम बढ़ाती है|Chief cells|चीफ कोशिकाएँ||
(suprarenal|adrenal)|एड्रिनल ग्रंथि|Cap on the kidney|गुर्दे पर टोपी जैसी|Top of each kidney|हर गुर्दे के ऊपर|Adrenaline for danger, cortisol for stress, aldosterone for salt|खतरे में एड्रिनलिन, तनाव में कॉर्टिसोल, नमक के लिए एल्डोस्टेरोन|Cortex in 3 zones, medulla|3 परतों वाला कॉर्टेक्स, मेडुला||
(hypophysis|pituitary)|पिट्यूटरी ग्रंथि|Pea-sized, two lobes|मटर जितनी, दो भाग|Under the brain in a bony saddle|दिमाग के नीचे हड्डी की काठी में|Master gland: GH, TSH, ACTH, FSH, LH, prolactin; the back lobe releases ADH and oxytocin|मुख्य ग्रंथि: GH, TSH, ACTH, FSH, LH, प्रोलैक्टिन; पिछला भाग ADH और ऑक्सीटोसिन छोड़ता है|Glandular front lobe, nerve-like back lobe|आगे ग्रंथि ऊतक, पीछे तंत्रिका ऊतक|A tumour can disturb vision and hormones|ट्यूमर से नज़र और हार्मोन बिगड़ सकते हैं
pineal|पीनियल ग्रंथि|Tiny pine-cone shape|छोटे चीड़ के फल जैसी|Deep in the brain|दिमाग के गहरे भाग में|Makes melatonin at night for sleep timing|रात में मेलाटोनिन बनाकर नींद का समय तय करती है|Pinealocytes|पीनियलोसाइट||
^prostate|प्रोस्टेट|Walnut-sized gland|अखरोट जितनी ग्रंथि|Below the bladder, around the urethra|मूत्राशय के नीचे, मूत्रमार्ग के चारों ओर|Adds fluid to semen|वीर्य में द्रव मिलाती है|Glands in muscle|मांसपेशी में ग्रंथियाँ|Grows with age and slows urine flow|उम्र के साथ बढ़कर पेशाब की धार कम करती है
^testis|वृषण (टेस्टिस)|Oval|अंडाकार|In the scrotum|अंडकोश में|Makes sperm and testosterone|शुक्राणु और टेस्टोस्टेरोन बनाता है|Seminiferous tubules and Leydig cells|सेमिनिफेरस ट्यूब और लेडिग कोशिकाएँ||
(epididymis|ductus|ejaculatory|seminal gland)|पुरुष प्रजनन नली|Coiled or straight duct|मुड़ी या सीधी नली|From the testis to the urethra|वृषण से मूत्रमार्ग तक|Stores and carries sperm, adds fluid|शुक्राणु जमा करता और ले जाता है, द्रव मिलाता है|Columnar epithelium with smooth muscle|कॉलमनार एपिथीलियम, चिकनी मांसपेशी||
penis|शिश्न का भाग|Column of spongy tissue|स्पंज जैसे ऊतक का स्तंभ|External genital organ|बाहरी जननांग|Passage of urine and semen|पेशाब और वीर्य का रास्ता|Erectile tissue|इरेक्टाइल ऊतक||
^cornea|कॉर्निया|Clear dome|पारदर्शी गुंबद|Front of the eye|आँख का सामने का भाग|Does most of the bending of light|रोशनी को सबसे ज़्यादा मोड़ता है|5 layers, no blood vessels|5 परतें, रक्तवाहिनी नहीं|Can be donated after death|मृत्यु के बाद दान हो सकता है
^iris|आइरिस|Coloured ring with a hole (pupil)|रंगीन रिंग, बीच में छेद (पुतली)|Behind the cornea|कॉर्निया के पीछे|Controls how much light enters|आँख में जाने वाली रोशनी नियंत्रित करती है|Smooth muscle and pigment|चिकनी मांसपेशी और रंग||
^lens|आँख का लेंस|Clear, curved on both sides|पारदर्शी, दोनों ओर उभरा|Behind the iris|आइरिस के पीछे|Focuses near and far things|पास और दूर की चीज़ें फोकस करता है|Lens fibres full of crystallin|क्रिस्टलिन प्रोटीन वाले रेशे|Clouding is cataract|धुंधला होना मोतियाबिंद है
^retina|रेटिना|Thin inner layer|अंदर की पतली परत|Back of the eye|आँख के पीछे|Rods and cones turn light into nerve signals|रॉड और कोन रोशनी को नस के संकेत में बदलते हैं|10 layers|10 परतें|Harmed by diabetes|डायबिटीज़ से खराब हो सकती है
(sclera|eyeball|vitreous|zonular)|आँख का भाग|Part of the round eyeball|आँख के गोले का भाग|In the eye socket|आँख के गड्ढे में|Keeps the shape of the eye and passes light|आँख का आकार रखता और रोशनी जाने देता है|Fibrous coat, clear gel or fluid|रेशेदार परत, साफ जेल या द्रव|High fluid pressure causes glaucoma|द्रव का दबाव बढ़ने से ग्लूकोमा
lacrimal|आँसू का तंत्र|Gland, sac and thin ducts|ग्रंथि, थैली और पतली नलियाँ|Around the eye|आँख के आसपास|Makes tears and drains them into the nose|आँसू बनाता और नाक में निकालता है|Serous gland|सीरस ग्रंथि||
(tarsus|trochlea|tendinous ring)|आँख का सहारा|Firm plate, ring or pulley|सख्त प्लेट, रिंग या पुली|Eyelid and eye socket|पलक और आँख का गड्ढा|Supports eyelids and eye muscles|पलक और आँख की मांसपेशियों को सहारा|Dense connective tissue|घना संयोजी ऊतक||
^cochlea|कॉक्लिया|Snail-like spiral, about two and a half turns (simple drawing)|घोंघे जैसी, लगभग ढाई घुमाव (सरल चित्र)|Inside the temporal bone|टेम्पोरल हड्डी के अंदर|Turns sound into nerve signals|आवाज़ को नस के संकेत में बदलती है|Organ of Corti with hair cells|हेयर कोशिकाओं वाला कॉर्टी अंग|Loud noise kills its hair cells|तेज़ शोर से हेयर कोशिकाएँ मरती हैं
semicircular|अर्धवृत्ताकार नलियाँ|Three loops at right angles (simple drawing)|एक-दूसरे से समकोण पर तीन घेरे (सरल चित्र)|Inner ear|अंदरूनी कान|Sense turning of the head for balance|संतुलन के लिए सिर का घूमना महसूस करती हैं|Hair cells in fluid|द्रव में हेयर कोशिकाएँ|Trouble here gives vertigo|खराबी से चक्कर आते हैं
^skin|त्वचा|Largest organ, about 1.5 to 2 square metres in an adult|सबसे बड़ा अंग, वयस्क में लगभग 1.5 से 2 वर्ग मीटर|Covers the whole body|पूरे शरीर को ढकती है|Barrier, touch, heat control, vitamin D|सुरक्षा, स्पर्श, तापमान नियंत्रण, विटामिन D|Epidermis, dermis, hypodermis|एपिडर्मिस, डर्मिस, हाइपोडर्मिस|Burns, infections|जलना, संक्रमण
external ear|बाहरी कान|Curved cartilage flap|मुड़ा कार्टिलेज|Side of the head|सिर के बगल में|Collects sound|आवाज़ इकट्ठा करता है|Elastic cartilage and skin|लचीला कार्टिलेज और त्वचा||
^aorta|एओर्टा (महाधमनी)|Largest artery, arched like a cane|सबसे बड़ी धमनी, छड़ी जैसी मुड़ी|From the heart along the spine|दिल से रीढ़ के साथ नीचे|Takes blood to the whole body|पूरे शरीर में खून पहुँचाती है|Thick elastic wall|मोटी लचीली दीवार||
vena cava|महाशिरा (वेना कावा)|Largest vein|सबसे बड़ी शिरा|Beside the spine to the right atrium|रीढ़ के पास से दाएँ एट्रियम तक|Brings used blood back to the heart|इस्तेमाल हुआ खून दिल में लौटाती है|Thin wall|पतली दीवार||
^diaphragm|डायफ्राम|Dome-shaped muscle sheet|गुंबद जैसी मांसपेशी की चादर|Between chest and belly|छाती और पेट के बीच|Main breathing muscle: goes down to draw air in|साँस की मुख्य मांसपेशी: नीचे जाकर हवा खींचती है|Skeletal muscle with a central tendon|कंकाल मांसपेशी, बीच में टेंडन|Its sudden jerk is a hiccup|इसका अचानक झटका हिचकी है
`;
// brain and nerves: pattern | Hindi | work en | work hi | clinic en | clinic hi
export const NERVES = String.raw`
precentral gyrus|प्रीसेंट्रल जायरस (मोटर क्षेत्र)|Sends orders to move the opposite side of the body|शरीर के दूसरी ओर को हिलने का आदेश देता है|A stroke here causes paralysis on the opposite side|यहाँ स्ट्रोक से दूसरी ओर लकवा
postcentral gyrus|पोस्टसेंट्रल जायरस (स्पर्श क्षेत्र)|Feels touch, pain and heat from the opposite side|दूसरी ओर का स्पर्श, दर्द और गर्मी महसूस करता है||
inferior frontal gyrus|इन्फीरियर फ्रंटल जायरस|Speech production (Broca area, usually left)|बोलना (ब्रोका क्षेत्र, आमतौर पर बायाँ)|Damage makes speech broken|चोट से बोलना टूटा-फूटा हो जाता है
(superior|middle) frontal gyrus|फ्रंटल जायरस|Planning, attention and self-control|योजना, ध्यान और आत्म-नियंत्रण||
superior temporal gyrus|सुपीरियर टेम्पोरल जायरस|Hearing and understanding speech|सुनना और बात समझना||
(temporal|fusiform) gyrus|टेम्पोरल जायरस|Recognising faces, objects and words|चेहरे, चीज़ें और शब्द पहचानना||
occipital lobe|ऑक्सिपिटल लोब|Sees: makes sense of signals from the eyes|देखना: आँखों के संकेत समझना|Damage can cause blindness even with healthy eyes|चोट से आँख ठीक होने पर भी अंधापन
(parietal lob|supramarginal|angular gyrus)|पैराइटल भाग|Space sense, reading and numbers|जगह का अंदाज़ा, पढ़ना और गिनती||
(hippocampus|parahippocampal)|हिप्पोकैम्पस|Makes new memories|नई यादें बनाता है|Damaged early in Alzheimer disease|अल्ज़ाइमर में जल्दी खराब होता है
amygdala|एमिग्डाला|Fear and strong emotions|डर और तेज़ भावनाएँ||
hypothalamus|हाइपोथैलेमस|Controls hunger, thirst, heat, and the pituitary gland|भूख, प्यास, तापमान और पिट्यूटरी ग्रंथि को नियंत्रित करता है||
^thalamus|थैलेमस|Relay station for almost all senses|लगभग सभी इंद्रियों का रिले स्टेशन||
(caudate|putamen|globus)|बेसल गैंग्लिया|Smooths movement|हलचल को सहज बनाता है|Disturbed in Parkinson disease|पार्किंसन में गड़बड़
cerebellum|सेरिबेलम (छोटा दिमाग)|Balance and accurate movement|संतुलन और सटीक हलचल|Alcohol affects it, so people stagger|शराब का असर इसी पर होता है, इसलिए लड़खड़ाते हैं
medulla|मेडुला|Controls breathing and heartbeat|साँस और धड़कन नियंत्रित करता है|Severe injury is quickly fatal|गंभीर चोट जानलेवा होती है
(brainstem)|ब्रेनस्टेम|Breathing, heartbeat, sleep and all brain-body wiring|साँस, धड़कन, नींद और दिमाग-शरीर के सारे तार||
^pons|पॉन्स|Links brain parts; helps breathing, face and eye movement|दिमाग के भाग जोड़ता है; साँस, चेहरा और आँख की हलचल||
midbrain|मिडब्रेन|Eye movement and reflexes to light and sound|आँख की हलचल, रोशनी और आवाज़ पर प्रतिक्रिया||
superior colliculus|सुपीरियर कोलिकुलस|Turns eyes towards something seen|दिखी चीज़ की ओर आँख घुमाता है||
inferior colliculus|इन्फीरियर कोलिकुलस|Hearing relay|सुनने का रिले||
corpus callosum|कॉर्पस कैलोसम|Bridge between left and right brain|बाएँ और दाएँ दिमाग का पुल||
(fornix|commissure|capsule|white matter|stria)|सफेद तार (व्हाइट मैटर)|Fast wires joining brain areas|दिमाग के भागों को जोड़ने वाले तेज़ तार||
cingulate|सिंगुलेट|Emotion and pain attention|भावना और दर्द पर ध्यान||
insula|इन्सुला|Taste and feeling inside the body|स्वाद और शरीर के अंदर का एहसास||
olfactory|सूँघने की नस / भाग|Smell|सूँघना|Loss of smell is anosmia|सूँघना बंद होना एनोस्मिया है
(optic|lateral geniculate)|देखने की नस / भाग|Carries sight from eye to brain|आँख से दिमाग तक दृश्य ले जाती है||
medial geniculate|मीडियल जेनिकुलेट|Hearing relay|सुनने का रिले||
(tentorium|dura)|दिमाग की झिल्ली|Tough sheet that supports the brain|दिमाग को सहारा देने वाली मज़बूत झिल्ली||
^(brain|frontal lobe|sensorimotor)|दिमाग (मस्तिष्क)|Thinking, senses, memory and movement control|सोच, इंद्रियाँ, याददाश्त और हलचल का नियंत्रण||
spinal cord|स्पाइनल कॉर्ड (मेरुरज्जु)|Main cable between brain and body; also makes quick reflexes|दिमाग और शरीर के बीच मुख्य तार; तुरंत रिफ्लेक्स भी करता है|Injury can cause paralysis below that level|चोट से उसके नीचे का शरीर लकवाग्रस्त हो सकता है
cauda equina|कॉडा इक्विना|Bundle of nerve roots for legs, bladder and bowel|पैर, मूत्राशय और मलाशय की नसों की जड़ों का गुच्छा|Sudden pressure here is an emergency|यहाँ अचानक दबाव आपात स्थिति है
oculomotor|ऑक्युलोमोटर नस (III)|Moves the eye, lifts the eyelid, narrows the pupil|आँख हिलाती, पलक उठाती, पुतली छोटी करती है||
(trochlear|abducens)|आँख हिलाने वाली नस|Moves the eye|आँख हिलाती है|Damage gives double vision|चोट से दो-दो दिखता है
(trigeminal|ophthalmic nerve|maxillary nerve|mandibular nerve|mental nerve|alveolar nerve|lingual nerve|buccal nerve)|ट्राइजेमिनल नस (V) का भाग|Feeling of the face and teeth; chewing|चेहरे और दाँत का एहसास; चबाना|Dentists numb its branches|दाँत के डॉक्टर इसी की शाखा सुन्न करते हैं
(facial nerve|chorda)|फेशियल नस (VII)|Face expressions, taste, tears and saliva|चेहरे के भाव, स्वाद, आँसू और लार|Bell palsy: one side of the face droops|बेल्स पाल्सी: चेहरे का एक भाग लटकता है
(vestibul|cochlear)|कान की नस (VIII)|Hearing and balance|सुनना और संतुलन||
glossopharyngeal|ग्लोसोफैरिंजियल नस (IX)|Throat feeling, taste at the back of the tongue|गले का एहसास, जीभ के पीछे का स्वाद||
vagus|वेगस नस (X)|Slows the heart, runs digestion, moves the voice box|धड़कन धीमी करती, पाचन चलाती, स्वरयंत्र हिलाती है|Overreaction causes fainting|ज़्यादा प्रतिक्रिया से बेहोशी
accessory nerve|एक्सेसरी नस (XI)|Turns the head and lifts the shoulders|सिर घुमाती और कंधे उठाती है||
hypoglossal|हाइपोग्लोसल नस (XII)|Moves the tongue|जीभ हिलाती है||
sciatic|साइटिक नस|Thickest nerve; back of thigh, whole leg and foot|सबसे मोटी नस; जांघ का पिछला भाग, पूरा पैर|Pressure causes sciatica|दबने से साइटिका
tibial nerve|टिबियल नस|Calf and sole muscles and feeling|पिंडली और तलवे की मांसपेशी व एहसास||
fibular nerve|फिबुलर नस|Lifts the foot; feeling on its top|पंजा ऊपर उठाती है; ऊपर का एहसास|Injury near the knee causes foot drop|घुटने के पास चोट से पंजा लटकता है
^femoral nerve|फीमोरल नस|Straightens the knee; front of thigh feeling|घुटना सीधा करती है; जांघ के आगे का एहसास||
obturator|ऑब्ट्यूरेटर नस|Pulls the thighs together|जांघों को पास लाती है||
median nerve|मीडियन नस|Thumb and finger grip; feeling of thumb to half ring finger|अंगूठे-उंगली की पकड़; अंगूठे से आधी अनामिका तक एहसास|Pressed at the wrist in carpal tunnel syndrome|कलाई पर दबने से कार्पल टनल सिंड्रोम
ulnar nerve|अल्नर नस|Fine hand movements; little finger feeling|हाथ की बारीक हलचल; छोटी उंगली का एहसास|Damage gives a claw hand|चोट से पंजे जैसा हाथ
(radial nerve|interosseous nerve of forearm)|रेडियल नस|Straightens elbow, wrist and fingers|कोहनी, कलाई और उंगलियाँ सीधी करती है|Injury causes wrist drop|चोट से कलाई लटकती है
musculocutaneous|मस्कुलोक्यूटेनियस नस|Bends the elbow|कोहनी मोड़ती है||
axillary nerve|एक्सिलरी नस|Lifts the arm (deltoid)|बाजू उठाती है (डेल्टॉइड)||
brachial plexus|ब्रेकियल प्लेक्सस|Nerve network that makes all arm nerves|नसों का जाल, जिससे हाथ की सारी नसें बनती हैं||
long thoracic|लॉन्ग थोरेसिक नस|Holds the shoulder blade to the chest|कंधे की हड्डी को छाती से लगाए रखती है||
intercostal nerve|इंटरकोस्टल नस|Breathing muscles between ribs; chest skin|पसलियों के बीच की साँस की मांसपेशी; छाती की त्वचा|Shingles rash follows it|हर्पीज़ ज़ोस्टर के दाने इसी के साथ निकलते हैं
pudendal|प्यूडेंडल नस|Control of urine and stool outlets|पेशाब और मल रोकने का नियंत्रण||
sympath|सिंपैथेटिक तंत्र|"Fight or flight": fast heart, wide pupils, slow digestion|"लड़ो या भागो": तेज़ धड़कन, बड़ी पुतली, धीमा पाचन||
(ganglion|ganglia)|गैंग्लियन|Cluster of nerve cell bodies|नस की कोशिकाओं का समूह||
cutaneous|त्वचा की नस|Carries feeling from skin|त्वचा का एहसास ले जाती है||
`;
// muscles: pattern | group | actions | nerve.  group and actions are codes, see WORDS
export const MUSCLES = String.raw`
gluteus maximus|hip|ext hip,lat hip|Inferior gluteal
gluteus (medius|minimus)|hip|abd hip|Superior gluteal
tensor fasciae|hip|abd hip,flex hip|Superior gluteal
(piriformis|gemellus|obturator internus|quadratus femoris)|hip|lat hip|Sacral plexus
obturator externus|hip|lat hip|Obturator
(iliacus|psoas)|hip|flex hip|Femoral and L1-L3
rectus femoris|thigh|ext knee,flex hip|Femoral
vastus|thigh|ext knee|Femoral
sartorius|thigh|flex hip,flex knee|Femoral
(adductor (brevis|longus|magnus|minimus)|pectineus)|thigh|add hip|Obturator
gracilis|thigh|add hip,flex knee|Obturator
(biceps femoris|semimembranosus|semitendinosus)|thigh|flex knee,ext hip|Sciatic
gastrocnemius|leg|plan ankle,flex knee|Tibial
(soleus|plantaris|calcaneal tendon)|leg|plan ankle|Tibial
popliteus|leg|flex knee|Tibial
tibialis anterior|leg|dors ankle,inv foot|Deep fibular
tibialis posterior|leg|plan ankle,inv foot|Tibial
fibularis tertius|leg|dors ankle,eve foot|Deep fibular
fibularis|leg|plan ankle,eve foot|Superficial fibular
extensor (digitorum longus|hallucis longus)|leg|ext toes,dors ankle|Deep fibular
flexor (digitorum longus|hallucis longus)|leg|flex toes,plan ankle|Tibial
(extensor (digitorum|hallucis) brevis)|foot|ext toes|Deep fibular
(foot|hallucis|quadratus plantae|plantar interossei|flexor digitorum brevis)|foot|sup arch,flex toes|Medial or lateral plantar
deltoid|shoulder|abd shoulder|Axillary
supraspinatus|shoulder|abd shoulder|Suprascapular
infraspinatus|shoulder|lat shoulder|Suprascapular
teres minor|shoulder|lat shoulder|Axillary
(teres major|subscapularis)|shoulder|med shoulder,add shoulder|Subscapular
biceps brachii|arm|flex elbow,supi forearm|Musculocutaneous
^brachialis|arm|flex elbow|Musculocutaneous
coracobrachialis|arm|flex shoulder|Musculocutaneous
(triceps|anconeus)|arm|ext elbow|Radial
brachioradialis|forearm|flex elbow|Radial
pronator|forearm|pro forearm|Median
supinator|forearm|supi forearm|Radial
flexor carpi radialis|forearm|flex wrist|Median
palmaris|forearm|flex wrist|Median
flexor carpi ulnaris|forearm|flex wrist|Ulnar
extensor carpi|forearm|ext wrist|Radial
flexor digitorum superficialis|forearm|flex fingers|Median
flexor digitorum profundus|forearm|flex fingers|Median and ulnar
(extensor digitorum|extensor indicis|extensor digiti)|forearm|ext fingers|Radial
flexor pollicis longus|forearm|flex thumb|Median
(abductor pollicis longus|extensor pollicis)|forearm|ext thumb|Radial
(adductor pollicis)|hand|add thumb|Ulnar
pollicis|hand|opp thumb|Median
(of hand|palmar interossei)|hand|fine fingers|Ulnar and median
pectoralis major|chest|add shoulder,med shoulder|Medial and lateral pectoral
pectoralis minor|chest|dep scapula|Medial pectoral
serratus anterior|chest|fwd scapula|Long thoracic
subclavius|chest|dep clavicle|Nerve to subclavius
(external intercostal)|chest|insp ribs|Intercostal
(intercostal|transversus thoracis)|chest|exp ribs|Intercostal
levatores|back|insp ribs|Spinal nerves
serratus posterior inferior|back|exp ribs|Intercostal
serratus posterior|back|insp ribs|Intercostal
diaphragm|chest|insp chest|Phrenic (C3-C5)
trapezius|back|raise scapula,back scapula|Accessory (XI)
latissimus|back|ext shoulder,add shoulder|Thoracodorsal
levator scapulae|back|raise scapula|Dorsal scapular
rhomboid|back|back scapula|Dorsal scapular
(iliocostalis|longissimus|spinalis|semispinalis|multifidus|rotatores|interspinales|intertransversarii|splenius)|back|ext spine|Spinal nerves
quadratus lumborum|back|side spine|T12-L4
rectus abdominis|belly|flex spine|Lower intercostal
(abdominal oblique)|belly|turn spine,press belly|Lower intercostal
(transversus abdominis|pyramidalis)|belly|press belly|Lower intercostal
sternocleidomastoid|neck|turn head,flex neck|Accessory (XI)
scalenus|neck|side neck,insp ribs|Cervical nerves
(longus c|rectus anterior|rectus lateralis)|neck|flex neck|Cervical nerves
(capitis)|neck|ext head|Suboccipital
platysma|neck|pull neckskin|Facial (VII)
(hyoid|digastric)|neck|swal hyoid|Cranial nerves and ansa cervicalis
(masseter|temporalis|medial pterygoid)|jaw|close jaw|Mandibular (V3)
lateral pterygoid|jaw|open jaw|Mandibular (V3)
(glossus)|tongue|move tongue|Hypoglossal (XII)
(pharyn|palat)|throat|swal throat|Vagus (X)
(aryten|cricothyroid|thyro-)|larynx|voice cords|Vagus (X)
levator palpebrae|eye|open eyelid|Oculomotor (III)
orbicularis oculi|face|close eyelid|Facial (VII)
orbicularis oris|face|close lips|Facial (VII)
lateral rectus|eye|move eye|Abducens (VI)
superior oblique|eye|move eye|Trochlear (IV)
(inferior oblique|(superior|inferior|medial) rectus)|eye|move eye|Oculomotor (III)
(coccygeus|pubo|sphincter|levator ani)|pelvis|hold pelvis|Pudendal and sacral
(frontalis|occipitalis|parietalis|bucinator|corrugator|depressor|levator|mentalis|nasalis|procerus|risorius|zygomaticus)|face|face face|Facial (VII)
(muscle)|flight|ext wing|Local nerve
`;
export const WORDS = {
  act: {ext: ['Straightens', 'सीधा करती है'], flex: ['Bends', 'मोड़ती है'], abd: ['Moves away from the body:', 'शरीर से दूर ले जाती है'], add: ['Pulls towards the body:', 'शरीर की ओर लाती है'], lat: ['Turns outward:', 'बाहर घुमाती है'], med: ['Turns inward:', 'अंदर घुमाती है'], plan: ['Points the foot down at the', 'पंजा नीचे करती है'], dors: ['Lifts the foot up at the', 'पंजा ऊपर उठाती है'], inv: ['Turns the sole inward:', 'तलवा अंदर मोड़ती है'], eve: ['Turns the sole outward:', 'तलवा बाहर मोड़ती है'], sup: ['Supports the', 'सहारा देती है'], supi: ['Turns the palm up:', 'हथेली ऊपर घुमाती है'], pro: ['Turns the palm down:', 'हथेली नीचे घुमाती है'], opp: ['Brings across the palm:', 'हथेली के आर-पार लाती है'], fine: ['Gives fine control of the', 'बारीक नियंत्रण देती है'], dep: ['Pulls down the', 'नीचे खींचती है'], fwd: ['Pulls forward the', 'आगे खींचती है'], back: ['Pulls back the', 'पीछे खींचती है'], raise: ['Raises the', 'ऊपर उठाती है'], insp: ['Helps breathing in, lifts the', 'साँस अंदर लेने में मदद करती है'], exp: ['Helps breathing out, lowers the', 'साँस छोड़ने में मदद करती है'], side: ['Bends sideways the', 'बगल में झुकाती है'], turn: ['Turns the', 'घुमाती है'], press: ['Tightens and protects the', 'कसती और बचाती है'], swal: ['Helps swallowing, moves the', 'निगलने में मदद करती है'], close: ['Closes the', 'बंद करती है'], open: ['Opens the', 'खोलती है'], move: ['Moves the', 'हिलाती है'], voice: ['Makes voice by moving the vocal', 'आवाज़ बनाने के लिए हिलाती है'], hold: ['Holds up the organs of the', 'सहारा देती है'], pull: ['Tightens the', 'कसती है'], face: ['Makes expressions of the', 'भाव बनाती है']},
  part: {hip: 'कूल्हा', knee: 'घुटना', ankle: 'टखना', foot: 'पंजा', toes: 'पैर की उंगलियाँ', arch: 'पैर का आर्च', shoulder: 'कंधा', elbow: 'कोहनी', forearm: 'बाजू का अगला भाग', wrist: 'कलाई', fingers: 'उंगलियाँ', thumb: 'अंगूठा', scapula: 'कंधे की हड्डी', clavicle: 'हँसली', ribs: 'पसलियाँ', chest: 'छाती', spine: 'रीढ़', belly: 'पेट', head: 'सिर', neck: 'गर्दन', neckskin: 'गर्दन की त्वचा', hyoid: 'हायॉइड', jaw: 'जबड़ा', tongue: 'जीभ', throat: 'गला', cords: 'वोकल कॉर्ड', eyelid: 'पलक', lips: 'होंठ', eye: 'आँख', pelvis: 'पेल्विस', face: 'चेहरा', wing: 'पंख'},
  partEn: {scapula: 'shoulder blade', clavicle: 'collar bone', neckskin: 'skin of the neck', hyoid: 'hyoid bone', arch: 'arch of the foot'},
  group: {hip: ['hip', 'कूल्हा'], thigh: ['thigh', 'जांघ'], leg: ['lower leg', 'पिंडली'], foot: ['foot', 'पंजा'], shoulder: ['shoulder', 'कंधा'], arm: ['upper arm', 'बाजू'], forearm: ['forearm', 'बाजू का अगला भाग'], hand: ['hand', 'हाथ'], chest: ['chest', 'छाती'], back: ['back', 'पीठ'], belly: ['belly', 'पेट'], neck: ['neck', 'गर्दन'], jaw: ['jaw', 'जबड़ा'], tongue: ['tongue', 'जीभ'], throat: ['throat', 'गला'], larynx: ['voice box', 'स्वरयंत्र'], eye: ['eye', 'आँख'], face: ['face', 'चेहरा'], pelvis: ['pelvic floor', 'पेल्विक फ्लोर'], flight: ['body', 'शरीर']},
};
// vessels: pattern | area en | area hi
export const VESSELS = String.raw`
(coronary|circumflex artery of heart|interventricular|cardiac vein|coronary sinus|vein of left ventricle)|heart muscle itself|दिल की अपनी मांसपेशी
(lung|pulmonary|bifurcation|lingular)|lungs|फेफड़े
(superficial temporal|^occipital (artery|vein)|deep temporal)|face, mouth and scalp|चेहरा, मुँह और सिर की त्वचा
(cerebr|cerebell|callos|pericallosal|temporal branch|striate|gyrus|frontobasal|prefrontal|parietal|occipital|sulcus|communicating|basilar|frontal branch|sagittal|cavernous|petrosal|straight sinus|transverse sinus|sigmoid sinus|occipital sinus)|brain|दिमाग
(carotid|jugular)|head, brain and neck|सिर, दिमाग और गर्दन
(ophthal|ciliary|retinal|lacrimal|orbital|trochlear)|eye|आँख
(facial|labial|maxill|alveol|nasal|palat|temporal|mental|angular|buccal|mening|mandib|auricular|pharyng|lingual|ethmoid)|face, mouth and scalp|चेहरा, मुँह और सिर की त्वचा
(thyr)|thyroid gland and neck|थायरॉइड और गर्दन
(vertebral|spinal)|spinal cord and back of the brain|स्पाइनल कॉर्ड और दिमाग का पिछला भाग
(subclav|axill|brachi|humer|scapul|collateral|dors.*hand|palmar|radial|ulnar|interosseous|cephalic|basilic|cubital|antebrachial|carpal|metacarp|thoraco)|shoulder, arm and hand|कंधा, बाजू और हाथ
(gastr|splen|hepat|portal|coeliac|pancrea|duoden)|stomach, liver, spleen and pancreas|पेट, लिवर, तिल्ली और अग्न्याशय
(colic|sigmoid|mesenter|ileo|ileal|append|marginal|anorect)|intestines|आँतें
(renal|suprarenal)|kidneys and adrenal glands|गुर्दे और एड्रिनल ग्रंथि
(testic|puden|penis)|genital organs|जननांग
(femoral|poplit|tibial|fibular|genicul|plantar|pedis|saphen|tarsal|foot|arcuate|calcan|patell|perforating)|thigh, leg and foot|जांघ, पैर और पंजा
(iliac|glute|obtur|sacral|iliolumbar|vesical)|pelvis and hips|पेल्विस और कूल्हे
(intercost|thorac|phren|azyg|epigast|lumbar|subcostal|musculo)|chest and belly wall|छाती और पेट की दीवार
(aort|vena cava|brachiocephalic)|whole body|पूरा शरीर
`;
