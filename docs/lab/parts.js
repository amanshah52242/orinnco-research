// ORINNCO 3D lab: what is inside each machine, common faults and daily care. Loaded by extra.js in the student's
// browser; the app server never reads it. Layouts are arranged for teaching and are not to scale.
// part: id|name|Hindi name|what it does|the same in Hindi|shape (b box, c cylinder, h lying cylinder, s sphere, t ring, d disc)|colour
const LIB = `
motor|Motor|मोटर|Turns the moving part of the machine|मशीन के घूमने वाले हिस्से को चलाती है|c|475569
shaft|Drive shaft|ड्राइव शाफ्ट|Carries the turning force from the motor|मोटर की घूमने की ताकत आगे पहुँचाती है|c|cbd5e1
rotor|Rotor|रोटर|Holds the tubes and spins them at high speed|ट्यूबों को पकड़कर तेज़ घुमाता है|d|f59e0b
guard|Safety chamber|सुरक्षा चैंबर|Thick wall that stops broken pieces if a rotor or tube fails|रोटर या ट्यूब टूटे तो टुकड़ों को बाहर आने से रोकता है|t|94a3b8
lidlock|Lid lock|ढक्कन का लॉक|Keeps the lid shut until the movement stops|घूमना बंद होने तक ढक्कन बंद रखता है|b|ef4444
imbal|Imbalance sensor|असंतुलन सेंसर|Feels shaking and stops the run|कंपन पहचानकर मशीन रोकता है|b|22c55e
board|Control board|कंट्रोल बोर्ड|The small computer that follows your settings|आपकी सेटिंग के अनुसार मशीन चलाने वाला छोटा कंप्यूटर|b|16a34a
display|Display|डिस्प्ले|Shows the settings and the result|सेटिंग और परिणाम दिखाता है|b|38bdf8
lamp|Lamp|लैंप|Gives the light used for the measurement|माप के लिए रोशनी देता है|s|fde047
slit|Slit|स्लिट|Narrow opening that gives a thin beam of light|पतली खुली जगह जो रोशनी की पतली किरण बनाती है|b|334155
grating|Monochromator (grating)|मोनोक्रोमेटर (ग्रेटिंग)|Splits light and picks one wavelength|रोशनी को बाँटकर एक तरंगदैर्ध्य चुनता है|b|a78bfa
cuv|Sample cell|सैंपल सेल|Holds the sample in the light path|सैंपल को रोशनी के रास्ते में रखता है|b|93c5fd
detector|Detector|डिटेक्टर|Turns light into an electric signal|रोशनी को बिजली के सिग्नल में बदलता है|b|ef4444
exfil|Excitation filter|एक्साइटेशन फ़िल्टर|Lets only the exciting colour reach the sample|केवल उत्तेजित करने वाला रंग सैंपल तक जाने देता है|d|3b82f6
emfil|Emission filter|एमिशन फ़िल्टर|Blocks lamp light and passes only the glow of the sample|लैंप की रोशनी रोककर केवल सैंपल की चमक जाने देता है|d|22c55e
nebul|Nebulizer|नेब्युलाइज़र|Turns the liquid sample into a fine mist|तरल सैंपल को महीन फुहार बनाता है|c|e2e8f0
spray|Spray chamber|स्प्रे चैंबर|Removes big drops so only fine mist goes on|बड़ी बूँदें हटाकर केवल महीन फुहार आगे भेजता है|c|bae6fd
flame|Flame or plasma|फ्लेम या प्लाज़्मा|Very hot zone that breaks the sample into atoms|बहुत गरम हिस्सा जो सैंपल को परमाणुओं में तोड़ता है|s|f97316
gasctl|Gas control|गैस कंट्रोल|Sets a safe, steady gas flow|गैस का सुरक्षित और स्थिर बहाव रखता है|c|166534
conden|Condenser|कंडेंसर लेंस|Focuses light on the specimen|रोशनी को नमूने पर केंद्रित करता है|d|bae6fd
stage|Stage with slide|स्टेज और स्लाइड|Holds and moves the slide|स्लाइड को पकड़ता और खिसकाता है|b|1f2937
objective|Objective lens|ऑब्जेक्टिव लेंस|Makes the first enlarged image|पहली बड़ी छवि बनाता है|c|cbd5e1
prism|Prism in the head|हेड का प्रिज़्म|Bends the light towards your eyes|रोशनी को आँखों की ओर मोड़ता है|b|e0f2fe
eyepiece|Eyepiece|आईपीस|Enlarges the image again for the eye|छवि को आँख के लिए और बड़ा करता है|c|111827
egun|Electron gun|इलेक्ट्रॉन गन|Produces the beam of electrons|इलेक्ट्रॉन की किरण बनाती है|c|f97316
emlens|Magnetic lens|चुंबकीय लेंस|A coil that focuses electrons|कुंडली जो इलेक्ट्रॉनों को केंद्रित करती है|t|d97706
echamber|Specimen chamber|नमूना चैंबर|Holds the specimen in vacuum|नमूने को निर्वात में रखता है|b|94a3b8
edet|Electron detector|इलेक्ट्रॉन डिटेक्टर|Collects electrons to make the picture|इलेक्ट्रॉन पकड़कर तस्वीर बनाता है|b|22c55e
vac|Vacuum pump|वैक्यूम पंप|Removes air|हवा बाहर निकालता है|c|64748b
laser|Laser|लेज़र|Gives a strong beam of one colour|एक रंग की तेज़ किरण देता है|h|dc2626
cantil|Cantilever and tip|कैंटिलीवर और नोक|A tiny sharp tip that feels the surface|बहुत बारीक नोक जो सतह को छूकर महसूस करती है|b|cbd5e1
piezo|Piezo scanner|पीज़ो स्कैनर|Moves by nanometres when voltage changes|वोल्टेज बदलने पर नैनोमीटर में हिलता है|c|a78bfa
photod|Photodiode|फोटोडायोड|Sees where the laser spot moves|लेज़र का बिंदु कहाँ हिला, यह देखता है|b|ef4444
hotlid|Heated lid|गरम ढक्कन|Stops liquid from condensing on the tube caps|ट्यूब के ढक्कन पर भाप जमने से रोकता है|b|f87171
block|Metal sample block|धातु का सैंपल ब्लॉक|Passes heat evenly to every tube|हर ट्यूब को बराबर गर्मी देता है|b|94a3b8
peltier|Peltier element|पेल्टियर एलिमेंट|Heats or cools when the current is reversed|करंट की दिशा बदलने पर गरम या ठंडा करता है|b|38bdf8
sink|Heat sink|हीट सिंक|Takes extra heat away|फालतू गर्मी बाहर ले जाता है|b|64748b
fan|Fan|पंखा|Keeps air moving for even temperature or cooling|हवा घुमाकर तापमान बराबर या ठंडा रखता है|d|0ea5e9
tsensor|Temperature sensor|तापमान सेंसर|Tells the controller the real temperature|कंट्रोलर को असली तापमान बताता है|c|22c55e
psu|Power supply|पावर सप्लाई|Gives a steady, correct voltage|सही और स्थिर वोल्टेज देती है|b|334155
cathode|Cathode (black, minus)|कैथोड (काला, ऋण)|Negative electrode; DNA starts near it|ऋण इलेक्ट्रोड; डीएनए इसके पास से चलना शुरू करता है|c|0f172a
anode|Anode (red, plus)|एनोड (लाल, धन)|Positive electrode that pulls DNA|धन इलेक्ट्रोड जो डीएनए को खींचता है|c|dc2626
buffer|Running buffer|रनिंग बफ़र|Carries the current and keeps the pH steady|करंट ले जाता है और पीएच स्थिर रखता है|b|7dd3fc
gel|Gel|जेल|A net that lets small molecules move faster|जाली जिसमें छोटे अणु तेज़ चलते हैं|b|e0f2fe
wells|Wells|वेल|Small pockets where samples are loaded|छोटे गड्ढे जिनमें सैंपल डालते हैं|b|7c3aed
sponge|Sponge and filter paper|स्पंज और फ़िल्टर पेपर|Press the layers together and hold buffer|परतों को दबाकर रखते हैं और बफ़र पकड़ते हैं|b|fde68a
membr|Membrane|मेम्ब्रेन|Catches the molecules leaving the gel|जेल से निकले अणुओं को पकड़ता है|b|f8fafc
heater|Heating element|हीटिंग एलिमेंट|Makes heat from electricity|बिजली से गर्मी बनाता है|t|f97316
water|Water|पानी|Carries heat or makes steam|गर्मी पहुँचाता है या भाप बनाता है|b|38bdf8
gauge|Pressure gauge|प्रेशर गेज|Shows the pressure inside|अंदर का दबाव दिखाता है|d|f8fafc
svalve|Safety valve|सेफ़्टी वाल्व|Opens by itself if the pressure is too high|दबाव ज़्यादा होने पर अपने आप खुलता है|c|dc2626
gasket|Door or lid gasket|दरवाज़े की रबर सील|Rubber seal that stops leaks|रबर की सील जो रिसाव रोकती है|t|111827
thermo|Thermostat|थर्मोस्टेट|Switches heating or cooling on and off|हीटिंग या कूलिंग चालू-बंद करता है|b|fbbf24
insul|Insulation|इंसुलेशन|Keeps the heat or cold inside|गर्मी या ठंड अंदर रोकता है|b|fef3c7
shelf|Shelf|शेल्फ|Holds samples and lets air pass|सैंपल रखता है और हवा गुज़रने देता है|b|cbd5e1
compr|Compressor|कंप्रेसर|Squeezes the cooling gas and moves it around|ठंडा करने वाली गैस को दबाकर घुमाता है|c|1f2937
ccoil|Condenser coil|कंडेंसर कॉइल|Gives heat out to the room|गर्मी कमरे में छोड़ता है|t|d97706
capil|Capillary tube|कैपिलरी ट्यूब|Lets the liquid expand so it becomes very cold|तरल को फैलने देता है, जिससे वह बहुत ठंडा होता है|h|f59e0b
evap|Evaporator coil|इवैपोरेटर कॉइल|Absorbs heat from inside|अंदर की गर्मी सोखता है|t|38bdf8
prefil|Pre-filter|प्री-फ़िल्टर|Catches big dust first|पहले मोटी धूल रोकता है|b|cbd5e1
hepa|HEPA filter|हेपा फ़िल्टर|Removes at least 99.97% of 0.3 µm particles|0.3 µm के कम से कम 99.97% कण रोकता है|b|f8fafc
uv|UV lamp|यूवी लैंप|Gives ultraviolet light|पराबैंगनी रोशनी देता है|h|7c3aed
sash|Sash|काँच का सैश|Glass front that protects your face|सामने का काँच जो चेहरे को बचाता है|b|bfdbfe
baffle|Baffles|बैफ़ल|Panels that spread the air pull evenly|हवा का खिंचाव बराबर बाँटने वाली प्लेटें|b|64748b
duct|Exhaust duct|एग्ज़ॉस्ट डक्ट|Carries fumes out of the building|धुएँ को इमारत से बाहर ले जाता है|c|94a3b8
bottle|Solvent bottles|सॉल्वेंट की बोतलें|Hold the mobile phase|मोबाइल फ़ेज़ रखती हैं|c|93c5fd
pump|Pump|पंप|Pushes liquid at a steady flow|तरल को एक जैसी रफ़्तार से आगे भेजता है|c|2563eb
inject|Injector|इंजेक्टर|Puts a small exact amount of sample into the flow|सैंपल की सही छोटी मात्रा बहाव में डालता है|b|f59e0b
column|Column|कॉलम|Separates the mixture because parts stick differently|मिश्रण को अलग करता है, क्योंकि हर भाग अलग तरह चिपकता है|h|e2e8f0
waste|Waste container|वेस्ट कंटेनर|Collects used liquid|इस्तेमाल हुआ तरल जमा करता है|c|78716c
pc|Computer|कंप्यूटर|Draws and saves the data|डेटा दिखाता और सेव करता है|b|38bdf8
cgas|Carrier gas supply|कैरियर गैस|Moves the sample vapour through the column|सैंपल की भाप को कॉलम से ले जाती है|c|166534
oven|Column oven|कॉलम ओवन|Raises the temperature in a set program|तय प्रोग्राम से तापमान बढ़ाता है|b|7c2d12
ionsrc|Ion source|आयन सोर्स|Gives the molecules an electric charge|अणुओं को विद्युत आवेश देता है|s|a855f7
analyser|Mass analyser|मास एनालाइज़र|Sorts ions by mass to charge ratio (m/z)|आयनों को m/z के अनुसार अलग करता है|h|64748b
iondet|Ion detector|आयन डिटेक्टर|Counts the ions that arrive|पहुँचे हुए आयनों को गिनता है|b|ef4444
pan|Weighing pan|तौलने की प्लेट|Holds the item to be weighed|तौली जाने वाली चीज़ रखती है|d|cbd5e1
coil|Electromagnet coil|इलेक्ट्रोमैग्नेट कॉइल|Pushes back to balance the weight|वज़न को बराबर करने के लिए उल्टा बल लगाती है|t|d97706
possens|Position sensor|पोज़िशन सेंसर|Sees tiny movements of the pan|प्लेट की बहुत छोटी हलचल देखता है|b|22c55e
feet|Levelling feet|लेवल करने वाले पैर|Make the machine perfectly level|मशीन को बिल्कुल सीधा रखते हैं|c|1f2937
shield|Draught shield|हवा रोकने का शीशा|Stops air currents from disturbing the reading|हवा के झोंके से माप को बचाता है|b|bfdbfe
bulb|Glass bulb|काँच का बल्ब|Thin glass that responds to hydrogen ions|पतला काँच जो हाइड्रोजन आयन पर असर दिखाता है|s|93c5fd
refel|Reference electrode|रेफ़रेंस इलेक्ट्रोड|Gives a constant voltage for comparison|तुलना के लिए स्थिर वोल्टेज देता है|c|a3a3a3
kcl|Filling solution|भरने वाला घोल|Salt solution (KCl) that completes the circuit|नमक का घोल (KCl) जो सर्किट पूरा करता है|c|fde68a
amp|Amplifier|एम्प्लीफ़ायर|Makes a very small signal bigger|बहुत छोटे सिग्नल को बड़ा करता है|b|16a34a
plates2|Two electrodes|दो इलेक्ट्रोड|Pass a small current through the liquid|तरल में हल्का करंट भेजते हैं|b|a3a3a3
scatdet|Scatter detector|स्कैटर डिटेक्टर|Measures light scattered sideways by particles|कणों से बिखरी रोशनी मापता है|b|ef4444
aperture|Counting aperture|गिनने का छेद|Tiny hole that cells pass one by one|बहुत छोटा छेद जिससे कोशिकाएँ एक-एक कर निकलती हैं|d|f59e0b
rprism|Measuring prism|मापने वाला प्रिज़्म|Bends light by an amount that depends on the sample|सैंपल के अनुसार रोशनी मोड़ता है|b|bae6fd
mirror|Chilled mirror|ठंडा दर्पण|Cooled until dew forms, which shows water activity|ओस जमने तक ठंडा होता है, जिससे वॉटर एक्टिविटी पता चलती है|d|e2e8f0
magnet|Magnet|चुंबक|Pulls or turns magnetic things|चुंबकीय चीज़ों को खींचता या घुमाता है|b|dc2626
stirbar|Stir bar|स्टिर बार|Small coated magnet that mixes the liquid|छोटा चुंबक जो तरल को मिलाता है|h|f8fafc
topplate|Top plate|ऊपर की प्लेट|Holds the vessel and passes heat|बर्तन रखती है और गर्मी पहुँचाती है|b|9ca3af
speed|Speed control|स्पीड कंट्रोल|Sets how fast it moves|चलने की रफ़्तार तय करता है|c|fbbf24
eccen|Eccentric cam|एक्सेंट्रिक कैम|Turns rotation into a shaking circle|घूमने को हिलाने वाली गति में बदलता है|d|f59e0b
platf|Platform|प्लेटफ़ॉर्म|Holds the vessels while moving|हिलते समय बर्तनों को पकड़ता है|b|cbd5e1
cutoff|Low-water cut-off|कम पानी पर बंद करने वाला स्विच|Stops heating if the water is too low|पानी कम होने पर हीटर बंद करता है|b|dc2626
plate96|96-well plate|96-वेल प्लेट|Holds many small samples|कई छोटे सैंपल रखती है|b|f8fafc
carrier|Plate carrier|प्लेट कैरियर|Moves the plate so each well is read|प्लेट खिसकाकर हर वेल को पढ़वाता है|b|475569
needles|Manifold needles|मैनिफ़ोल्ड की सुइयाँ|Add and remove wash buffer in each well|हर वेल में वॉश बफ़र डालती और निकालती हैं|c|cbd5e1
sprobe|Sample probe|सैंपल प्रोब|Needle that takes an exact amount of sample|सुई जो सैंपल की सही मात्रा लेती है|c|cbd5e1
reagent|Reagent tray|रीएजेंट ट्रे|Keeps test chemicals cool and ready|जाँच के रसायन ठंडे और तैयार रखती है|d|a78bfa
incub|Incubation area|इनक्यूबेशन हिस्सा|Keeps the reaction at the right temperature|अभिक्रिया को सही तापमान पर रखता है|b|f87171
washst|Wash station|वॉश स्टेशन|Cleans the probe between samples|दो सैंपल के बीच प्रोब साफ़ करता है|c|7dd3fc
ise|Ion-selective electrodes|आयन-सेलेक्टिव इलेक्ट्रोड|Each one responds to one ion or gas|हर एक केवल एक आयन या गैस पहचानता है|c|22c55e
calpack|Calibrator pack|कैलिब्रेटर पैक|Known solutions used to check the electrodes|इलेक्ट्रोड जाँचने के ज्ञात घोल|b|fbbf24
strip|Test strip|टेस्ट स्ट्रिप|Dry chemicals react with the sample|सूखे रसायन सैंपल से अभिक्रिया करते हैं|b|fde68a
beads|Magnetic beads|मैग्नेटिक बीड्स|Tiny beads that hold the target molecule|छोटे दाने जो चाहा हुआ अणु पकड़ते हैं|s|92400e
pmt|Photomultiplier tube|फोटोमल्टीप्लायर ट्यूब|Detects very weak light|बहुत कमज़ोर रोशनी पकड़ता है|c|ef4444
holder|Tube holder|ट्यूब होल्डर|Keeps the tube straight and in place|ट्यूब को सीधा और जगह पर रखता है|b|cbd5e1
irsens|Infrared sensor|इन्फ्रारेड सेंसर|Follows the falling line of red cells|नीचे जाती लाल कोशिकाओं की रेखा देखता है|b|dc2626
capac|Capacitor|कैपेसिटर|Stores charge and releases it in a pulse|चार्ज जमा करके एक झटके में छोड़ता है|c|2563eb
robot|Moving arm|चलने वाली भुजा|Moves samples or tips from place to place|सैंपल या टिप को एक जगह से दूसरी जगह ले जाती है|h|cbd5e1
flowcell|Flow cell|फ्लो सेल|Glass surface where DNA is read|काँच की सतह जहाँ डीएनए पढ़ा जाता है|b|bae6fd
camera|Camera|कैमरा|Takes the picture|तस्वीर लेता है|b|111827
upped|Upper pedestal|ऊपरी पेडेस्टल|Pulls the drop into a thin column|बूँद को पतले स्तंभ में खींचता है|c|cbd5e1
loped|Lower pedestal|निचला पेडेस्टल|Holds a drop of 1 to 2 µL|1 से 2 µL की बूँद रखता है|c|94a3b8
fibre|Optical fibre|ऑप्टिकल फ़ाइबर|Carries light to the detector|रोशनी को डिटेक्टर तक ले जाता है|h|fde047
smag|Superconducting magnet|सुपरकंडक्टिंग मैग्नेट|Makes a very strong steady field|बहुत तेज़ और स्थिर चुंबकीय क्षेत्र बनाता है|t|d97706
helium|Liquid helium|तरल हीलियम|Keeps the magnet at about 4 K|मैग्नेट को लगभग 4 K पर रखता है|t|38bdf8
nitro|Liquid nitrogen|तरल नाइट्रोजन|Outer cold layer that saves helium|बाहरी ठंडी परत जो हीलियम बचाती है|t|93c5fd
rfprobe|RF probe|आरएफ़ प्रोब|Sends radio pulses and hears the nuclei answer|रेडियो पल्स भेजता है और नाभिक का जवाब सुनता है|c|22c55e
irsrc|Infrared source|इन्फ्रारेड स्रोत|A hot body that gives infrared light|गरम वस्तु जो इन्फ्रारेड रोशनी देती है|s|f97316
splitter|Beam splitter|बीम स्प्लिटर|Divides the beam into two paths|किरण को दो रास्तों में बाँटता है|b|bae6fd
movmir|Moving mirror|चलता दर्पण|Changes the path length to make an interferogram|रास्ते की लंबाई बदलकर इंटरफेरोग्राम बनाता है|b|e2e8f0
atr|ATR crystal|एटीआर क्रिस्टल|The sample is pressed on it to absorb infrared|सैंपल इस पर दबाते हैं जो इन्फ्रारेड सोखता है|b|67e8f9
notch|Laser-blocking filter|लेज़र रोकने वाला फ़िल्टर|Removes laser light and keeps the weak Raman light|लेज़र हटाकर कमज़ोर रमन रोशनी रखता है|d|22c55e
pem|Photoelastic modulator|फोटोइलास्टिक मॉड्यूलेटर|Switches light between left and right circular|रोशनी को बाएँ और दाएँ गोलाकार में बदलता है|b|a78bfa
impel|Impeller|इम्पेलर|Mixes and breaks bubbles into small ones|मिलाता है और बुलबुलों को छोटा करता है|d|cbd5e1
sparger|Sparger|स्पार्जर|Pipe with holes that gives air bubbles|छेद वाला पाइप जो हवा के बुलबुले देता है|t|38bdf8
phprobe|pH probe|पीएच प्रोब|Measures the pH of the broth|ब्रॉथ का पीएच मापता है|c|fbbf24
doprobe|Dissolved oxygen probe|घुली ऑक्सीजन प्रोब|Measures oxygen in the broth|ब्रॉथ में ऑक्सीजन मापता है|c|22c55e
jacket|Water jacket|वॉटर जैकेट|Water around the vessel keeps the temperature|बर्तन के चारों ओर पानी तापमान बनाए रखता है|t|0ea5e9
draft|Draft tube|ड्राफ्ट ट्यूब|Broth rises inside and falls outside it|ब्रॉथ इसके अंदर ऊपर और बाहर नीचे जाता है|c|bfdbfe
airfil|Sterile air filter|स्टेराइल एयर फ़िल्टर|Keeps microbes out of the gas line|गैस लाइन में रोगाणु नहीं आने देता|c|f8fafc
bed|Bed of beads|दानों की परत|Beads that hold the cells or enzyme|दाने जो कोशिका या एंज़ाइम को पकड़ते हैं|c|d97706
memmod|Membrane module|मेम्ब्रेन मॉड्यूल|Keeps cells or big molecules back, lets water pass|कोशिका या बड़े अणु रोकता है, पानी जाने देता है|c|f8fafc
trap|Cold trap|कोल्ड ट्रैप|Very cold surface where vapour turns to ice|बहुत ठंडी सतह जहाँ भाप बर्फ़ बनती है|t|38bdf8
atom|Atomiser nozzle|एटमाइज़र नोज़ल|Sprays the liquid as tiny drops|तरल को छोटी बूँदों में छिड़कता है|c|f59e0b
dchamb|Drying chamber|ड्राइंग चैंबर|Hot air dries the drops into powder|गरम हवा बूँदों को पाउडर बनाती है|c|bfdbfe
cyclone|Cyclone|साइक्लोन|Spins the air so powder falls down|हवा को घुमाकर पाउडर नीचे गिराता है|c|94a3b8
stator|Stator|स्टेटर|Fixed outer sleeve that tears the tissue with the rotor|बाहरी स्थिर भाग जो रोटर के साथ ऊतक को काटता है|t|cbd5e1
blade|Rotor blade|रोटर ब्लेड|Turns fast and pulls the sample in|तेज़ घूमकर सैंपल को अंदर खींचता है|b|94a3b8
gap|Narrow valve gap|पतला वाल्व गैप|Cells burst when forced through it|यहाँ से ज़ोर से निकलने पर कोशिकाएँ फटती हैं|d|ef4444
cooler|Cooler|कूलर|Takes away heat made during the run|चलते समय बनी गर्मी हटाता है|t|38bdf8
horn|Horn and tip|हॉर्न और टिप|Passes strong vibrations into the liquid|तेज़ कंपन तरल में पहुँचाता है|c|cbd5e1
ice|Ice bath|बर्फ़ का बर्तन|Keeps the sample cold|सैंपल को ठंडा रखता है|b|bae6fd
filmem|0.22 µm membrane|0.22 µm मेम्ब्रेन|Stops bacteria but lets liquid pass|बैक्टीरिया रोकता है, तरल जाने देता है|d|f8fafc
flask|Receiving flask|रिसीविंग फ्लास्क|Collects the liquid that passed|छना हुआ तरल जमा करता है|s|93c5fd
feed|Feed tank|फ़ीड टैंक|Holds the liquid to be filtered|छानने वाला तरल रखता है|c|fde68a
bag|Dialysis bag|डायलिसिस बैग|Small molecules leave, proteins stay|छोटे अणु बाहर जाते हैं, प्रोटीन अंदर रहता है|c|fde68a
spring|Torque spring|टॉर्क स्प्रिंग|Twists more in a thicker liquid|गाढ़े तरल में ज़्यादा मुड़ता है|t|22c55e
spindle|Spindle|स्पिंडल|Turns in the liquid and feels its drag|तरल में घूमकर उसका खिंचाव महसूस करता है|d|cbd5e1
cup|Sample cup|सैंपल कप|Holds the sample|सैंपल रखता है|c|d97706
loadcell|Load cell|लोड सेल|Turns force into an electric signal|बल को बिजली के सिग्नल में बदलता है|b|22c55e
tprobe|Test probe|टेस्ट प्रोब|Presses or cuts the food|खाने को दबाता या काटता है|c|cbd5e1
screw|Drive screw|ड्राइव स्क्रू|Moves the arm at a fixed speed|भुजा को तय रफ़्तार से चलाता है|c|94a3b8
digest|Digestion block|डाइजेशन ब्लॉक|Hot block where acid breaks down protein|गरम ब्लॉक जहाँ एसिड प्रोटीन को तोड़ता है|b|7c2d12
scrub|Fume scrubber|फ्यूम स्क्रबर|Catches acid fumes|एसिड का धुआँ पकड़ता है|c|0ea5e9
distil|Distillation unit|डिस्टिलेशन यूनिट|Steam carries ammonia out|भाप अमोनिया को बाहर ले जाती है|c|bae6fd
boric|Boric acid receiver|बोरिक एसिड फ्लास्क|Traps the ammonia for titration|टाइट्रेशन के लिए अमोनिया पकड़ता है|s|22c55e
thimble|Thimble chamber|थिंबल चैंबर|Holds the dry sample in a paper cup|काग़ज़ के कप में सूखा सैंपल रखता है|c|fef3c7
siphon|Siphon tube|साइफ़न ट्यूब|Empties the chamber when it is full|भरने पर चैंबर को खाली कर देता है|c|60a5fa
coldfin|Water condenser|वॉटर कंडेंसर|Cools vapour back to liquid|भाप को ठंडा करके तरल बनाता है|c|38bdf8
brick|Refractory bricks|फायर ब्रिक्स|Bricks that keep very high heat inside|ईंटें जो बहुत तेज़ गर्मी अंदर रखती हैं|b|fcd34d
tcouple|Thermocouple|थर्मोकपल|Two metals joined to measure high temperature|दो धातुओं का जोड़ जो ऊँचा तापमान मापता है|c|22c55e
halogen|Halogen heater|हैलोजन हीटर|Dries the sample quickly with infrared heat|इन्फ्रारेड गर्मी से सैंपल जल्दी सुखाता है|t|f97316
bomb|Steel bomb|स्टील बम|Strong vessel where food burns in oxygen|मज़बूत बर्तन जिसमें खाना ऑक्सीजन में जलता है|c|94a3b8
fuse|Ignition wire|इग्निशन वायर|Starts the burning with a spark of current|करंट से जलना शुरू करता है|b|f97316
crucible|Filter crucible|फ़िल्टर क्रूसिबल|Keeps the fibre and lets liquid pass|फ़ाइबर रोकता है, तरल जाने देता है|c|f8fafc
uvfil|UV filter|यूवी फ़िल्टर|Blocks visible light from the lamp|लैंप की दिखने वाली रोशनी रोकता है|b|4c1d95
uvshield|UV safety shield|यूवी सुरक्षा शील्ड|Protects eyes and skin|आँख और त्वचा को बचाती है|b|f97316
magnif|Magnifier|मैग्निफ़ायर|Makes small colonies easy to see|छोटी कॉलोनी को बड़ा दिखाता है|d|bae6fd
gridp|Counting grid|गिनने की ग्रिड|Lines that help you count without missing|रेखाएँ जिनसे गिनती में गलती नहीं होती|b|f8fafc
press|Touch counter|टच काउंटर|Adds one each time you press|हर दबाव पर एक गिनती बढ़ाता है|b|22c55e
head|Perforated head|छेद वाला हेड|Many small holes direct air to the plate|कई छोटे छेद हवा को प्लेट पर भेजते हैं|d|cbd5e1
agarp|Agar plate|अगर प्लेट|Microbes stick here and later grow|रोगाणु यहाँ चिपकते हैं और बाद में बढ़ते हैं|d|fde68a
boiler|Boiler|बॉयलर|Turns water into steam|पानी को भाप बनाता है|s|f87171
catres|Cation resin|कैटायन रेज़िन|Swaps metal ions for H⁺|धातु आयन को H⁺ से बदलता है|c|fde68a
anires|Anion resin|एनायन रेज़िन|Swaps negative ions for OH⁻|ऋण आयन को OH⁻ से बदलता है|c|c4b5fd
condsens|Conductivity sensor|कंडक्टिविटी सेंसर|Shows if the water is pure|बताता है कि पानी शुद्ध है या नहीं|b|22c55e
silica|Silica gel|सिलिका जेल|Absorbs moisture; blue means dry, pink means wet|नमी सोखता है; नीला यानी सूखा, गुलाबी यानी गीला|d|3b82f6
porc|Perforated plate|छेद वाली प्लेट|Holds the crucible above the drying agent|क्रूसिबल को सिलिका के ऊपर रखती है|d|f8fafc
rim|Greased rim|ग्रीस वाली किनारी|Makes an airtight seal|हवा बंद सील बनाती है|t|fef3c7
gaspack|Gas pack|गैस पैक|Uses up the oxygen in the jar|जार की ऑक्सीजन ख़त्म करता है|b|dc2626
indic|Oxygen indicator|ऑक्सीजन इंडिकेटर|Turns colourless when oxygen is gone|ऑक्सीजन ख़त्म होने पर रंगहीन होता है|b|3b82f6
clamp|Clamp|क्लैंप|Holds the lid or tube tight|ढक्कन या ट्यूब को कसकर पकड़ता है|b|94a3b8
gloves|Glove ports|दस्ताने के पोर्ट|Let you work inside without letting air in|हवा अंदर आए बिना काम करने देते हैं|t|111827
airlock|Airlock|एयरलॉक|Small room to pass things in and out|चीज़ें अंदर-बाहर करने का छोटा कक्ष|b|cbd5e1
catal|Catalyst|कैटेलिस्ट|Joins leftover oxygen with hydrogen to make water|बची ऑक्सीजन को हाइड्रोजन से मिलाकर पानी बनाता है|b|78716c
gasin|Gas inlet|गैस इनलेट|Brings in the fuel gas|ईंधन गैस अंदर लाता है|h|dc2626
jet|Gas jet|गैस जेट|Small hole that makes a fast gas stream|छोटा छेद जो गैस की तेज़ धार बनाता है|c|cbd5e1
airhole|Air hole collar|हवा का छेद|Open for a blue flame, closed for yellow|खुला हो तो नीली, बंद हो तो पीली लौ|t|d97706
cone|Inner blue cone|अंदर का नीला शंकु|Its tip is the hottest point|इसकी नोक सबसे गरम जगह है|c|1d4ed8
looph|Loop or needle|लूप या नीडल|Wire that picks up microbes|तार जो रोगाणु उठाता है|t|94a3b8
solvent|Solvent|सॉल्वेंट|Climbs the plate and carries the spots|प्लेट पर चढ़कर धब्बों को ले जाता है|b|93c5fd
statph|Stationary phase|स्थिर फ़ेज़|Coating or paper that holds spots back|परत या काग़ज़ जो धब्बों को रोकता है|b|f8fafc
origin|Pencil start line|पेंसिल की शुरुआती रेखा|Where the samples are spotted|जहाँ सैंपल के बिंदु लगाते हैं|b|475569
vanes|Sliding vanes|वेन|Sweep air from the inlet to the outlet|हवा को इनलेट से आउटलेट तक धकेलते हैं|b|cbd5e1
oil|Pump oil|पंप का तेल|Seals, cools and lubricates|सील करता, ठंडा और चिकना रखता है|b|d97706
exfilt|Exhaust filter|एग्ज़ॉस्ट फ़िल्टर|Catches oil mist|तेल की फुहार पकड़ता है|c|f8fafc
elect|Chest and limb electrodes|छाती और हाथ-पैर के इलेक्ट्रोड|Pick up tiny heart signals from the skin|त्वचा से दिल के छोटे सिग्नल पकड़ते हैं|d|22c55e
leads|Lead wires|लीड तार|Carry the signal to the machine|सिग्नल को मशीन तक ले जाते हैं|h|dc2626
nfilter|Noise filter|नॉइज़ फ़िल्टर|Removes mains hum and muscle noise|बिजली और मांसपेशी का शोर हटाता है|b|a78bfa
printer|Printer|प्रिंटर|Prints the result on paper|परिणाम काग़ज़ पर छापता है|b|f8fafc
filam|Cathode filament|कैथोड फिलामेंट|Hot wire that releases electrons|गरम तार जो इलेक्ट्रॉन छोड़ता है|b|f97316
target|Tungsten anode|टंगस्टन एनोड|X-rays form when electrons hit it|इलेक्ट्रॉन टकराने पर यहाँ एक्स-रे बनते हैं|d|94a3b8
lead|Lead housing|सीसे का खोल|Stops X-rays leaking to other sides|एक्स-रे को दूसरी ओर जाने से रोकता है|t|475569
collim|Collimator|कॉलिमेटर|Limits the beam to the needed area|किरण को ज़रूरी जगह तक सीमित करता है|b|fde047
xdet|Image detector|इमेज डिटेक्टर|Turns X-rays into a picture|एक्स-रे को तस्वीर में बदलता है|b|22c55e
gwall|Borosilicate wall|बोरोसिलिकेट काँच|Glass that resists heat and chemicals|गर्मी और रसायन सहने वाला काँच|t|bae6fd
marks|Graduation marks|निशान (ग्रेजुएशन)|Lines used to read the volume|मात्रा पढ़ने की रेखाएँ|t|fbbf24
spout|Rim or spout|किनारा या चोंच|Lets you pour without dripping|बिना टपकाए उड़ेलने देता है|t|e2e8f0
menis|Meniscus|मेनिस्कस|Curved liquid surface; read its lowest point|तरल की मुड़ी सतह; सबसे नीचे का बिंदु पढ़ें|d|60a5fa
base|Base|आधार|Keeps it steady on the bench|मेज़ पर स्थिर रखता है|d|94a3b8
cap|Cap or stopper|ढक्कन|Stops spills and contamination|गिरने और संदूषण से बचाता है|c|2563eb
conic|Conical bottom|नुकीला तला|Collects the pellet in one place|पेलेट को एक जगह जमा करता है|c|fca5a5
label|Writing area|लिखने की जगह|Label the sample here before use|इस्तेमाल से पहले यहाँ नाम लिखें|b|f8fafc
agar|Agar medium|अगर मीडियम|Food on which microbes grow|भोजन जिस पर रोगाणु बढ़ते हैं|d|fde68a
smear|Specimen area|नमूने की जगह|The thin specimen goes here|पतला नमूना यहाँ रखते हैं|b|a78bfa
clear|Clear faces|साफ़ सतह|Light passes here, so never touch them|रोशनी यहाँ से जाती है, इन्हें न छुएँ|b|bae6fd
frost|Frosted faces|धुँधली सतह|Hold the cuvette only by these|क्यूवेट को केवल यहाँ से पकड़ें|b|cbd5e1
stopc|Stopcock|स्टॉपकॉक|Tap that controls the flow|बहाव को नियंत्रित करने वाली टोंटी|h|1d4ed8
tipj|Tip|नोक|Narrow end where liquid leaves|पतला सिरा जहाँ से तरल निकलता है|c|60a5fa
toplay|Upper layer|ऊपरी परत|The less dense liquid floats here|कम घनत्व वाला तरल यहाँ तैरता है|c|f9a8d4
botlay|Lower layer|निचली परत|The denser liquid; drained first|ज़्यादा घनत्व वाला तरल; पहले निकालते हैं|c|93c5fd
stem|Stem|डंडी (स्टेम)|Guides the liquid down|तरल को नीचे ले जाती है|c|e0f2fe
fpaper|Filter paper|फ़िल्टर पेपर|Keeps the solid, lets liquid pass|ठोस रोकता है, तरल जाने देता है|c|f8fafc
rubber|Rubber bulb|रबर बल्ब|Squeeze and release to draw liquid|दबाकर छोड़ने से तरल ऊपर आता है|s|dc2626
plunger|Plunger button|प्लंजर बटन|First stop takes the volume, second blows out|पहला स्टॉप मात्रा लेता है, दूसरा बाहर निकालता है|c|2563eb
dial|Volume dial|वॉल्यूम डायल|Sets the amount in microlitres|माइक्रोलीटर में मात्रा तय करता है|t|fbbf24
piston|Piston and seal|पिस्टन और सील|Moves air to pull the liquid|हवा खिसकाकर तरल खींचता है|c|94a3b8
eject|Tip ejector|टिप इजेक्टर|Pushes the used tip off|इस्तेमाल हुई टिप को गिराता है|b|f8fafc
worke|Working end|काम करने वाला सिरा|This end touches the sample, keep it clean|यह सिरा सैंपल को छूता है, इसे साफ़ रखें|b|cbd5e1
grip|Handle|पकड़ने की जगह|Hold it here|यहाँ से पकड़ें|b|475569
holes|Tube holes|ट्यूब के छेद|Keep each tube upright|हर ट्यूब को सीधा रखते हैं|d|1e3a8a
`;
// layout (p = signal path left to right, v = stacked bottom to top, r = ring) : parts in order
const TPL = {
  spin: 'v:motor shaft rotor guard imbal lidlock board', spectro: 'p:lamp slit grating cuv detector amp display', fluor: 'p:lamp exfil cuv emfil pmt board',
  flameatom: 'p:gasctl nebul spray flame grating detector board', scope: 'v:lamp conden stage objective prism eyepiece', em: 'v:vac edet echamber emlens egun',
  afm: 'p:laser cantil piezo photod board', cycler: 'v:fan sink peltier tsensor block hotlid', gel: 'p:psu cathode wells gel buffer anode',
  blot: 'v:cathode sponge gel membr anode psu', autoclave: 'v:heater water thermo gauge svalve gasket', heatcab: 'v:heater fan insul shelf tsensor thermo gasket',
  fridge: 'r:compr ccoil capil evap thermo gasket', hood: 'v:prefil fan sash uv hepa', fume: 'v:sash baffle gauge fan duct', lc: 'p:bottle pump inject column detector pc waste',
  gc: 'p:cgas inject oven column detector pc', ms: 'p:inject ionsrc analyser iondet vac pc', balance: 'v:feet coil possens pan shield display', ph: 'v:bulb kcl refel tsensor amp display',
  cond: 'v:plates2 tsensor amp display', scatter: 'p:lamp cuv scatdet amp display', count: 'p:pump aperture plates2 amp board waste', refract: 'v:lamp rprism tsensor detector display',
  aw: 'v:peltier cup mirror photod display', stir: 'v:motor magnet topplate stirbar speed', hot: 'v:heater topplate tsensor thermo', mantle: 'v:insul heater tsensor thermo',
  shake: 'v:motor eccen platf clamp speed', shakeheat: 'v:motor eccen platf heater fan tsensor', bath: 'v:heater water tsensor thermo cutoff', reader: 'p:lamp grating plate96 carrier detector board',
  washer: 'p:bottle pump needles plate96 vac waste', chem: 'p:sprobe reagent incub lamp cuv detector washst', isean: 'p:sprobe pump ise refel calpack waste', coag: 'p:reagent incub cuv lamp detector board',
  stripr: 'p:strip lamp photod motor printer', gluco: 'p:strip plates2 amp board display', esr: 'v:holder irsens motor tsensor board', osmo: 'v:peltier cup tsensor motor board',
  immuno: 'p:sprobe beads incub magnet pmt waste', epor: 'p:psu capac cuv plates2 board', growth: 'v:incub lamp photod holder board', ident: 'p:plate96 incub lamp detector pc',
  extract: 'v:block plate96 beads magnet robot uv', seq: 'p:pump flowcell laser camera peltier pc', nano: 'v:lamp fibre loped upped detector board', nmr: 'v:rfprobe smag helium nitro board',
  ftir: 'p:irsrc splitter movmir atr detector pc', raman: 'p:laser cup notch grating detector pc', cd: 'p:lamp grating pem cuv detector nitro', bio: 'v:sparger impel phprobe doprobe jacket motor airfil',
  airlift: 'v:sparger draft phprobe doprobe jacket airfil', packed: 'v:pump bed tsensor jacket doprobe', mbr: 'v:sparger memmod pump gauge doprobe', freeze: 'v:vac compr trap shelf gauge',
  spray: 'v:heater atom dchamb cyclone cup fan', homog: 'v:cup blade stator shaft motor speed', hph: 'p:feed pump gap gauge cooler', sonic: 'p:psu piezo horn cup ice',
  vfilter: 'v:vac flask filmem feed', tff: 'p:feed pump gauge memmod waste', dial: 'v:motor magnet stirbar bag buffer', visc: 'v:cup spindle spring motor tsensor display',
  texture: 'v:platf cup tprobe loadcell screw motor', moist: 'v:loadcell pan halogen tsensor display', furnace: 'v:brick heater tcouple thermo gasket', kjel: 'p:digest scrub distil coldfin boric',
  soxhlet: 'v:heater flask siphon thimble coldfin', calor: 'v:motor bomb fuse water tsensor', fibre: 'p:reagent heater crucible pump coldfin', illum: 'v:psu uv uvfil uvshield', geldoc: 'v:uv uvfil gel emfil camera pc',
  colony: 'v:lamp gridp press magnif display', airs: 'v:motor fan agarp head board', still: 'v:heater boiler cutoff coldfin flask', deion: 'p:prefil catres anires condsens flask', desic: 'v:silica porc rim cap',
  anjar: 'v:gaspack agarp indic clamp gasket', glovebox: 'r:gloves airlock catal incub indic gasctl', burner: 'v:base gasin jet airhole stem cone', loop: 'v:airhole cone looph grip', tlc: 'v:solvent origin statph spout cap',
  pump: 'p:motor vanes oil exfilt gauge', ecg: 'p:elect leads amp nfilter board printer', xray: 'v:filam target lead collim xdet', vessel: 'v:base gwall marks menis spout',
  burette: 'v:tipj stopc marks menis clamp', pipet: 'v:tipj marks menis rubber', mpip: 'v:tipj eject piston dial plunger', dropper: 'v:tipj stem rubber', tube: 'v:conic gwall marks label cap', ttube: 'v:base gwall menis spout',
  sep: 'v:stem stopc botlay toplay cap', funnel: 'v:stem fpaper spout', petri: 'v:base label agar cap', slide: 'v:base smear label', cover: 'v:base smear worke', cuvet: 'v:base clear frost menis', bottle: 'v:base gwall label cap',
  rack: 'v:base holes grip', tool: 'p:worke stem grip', cartridge: 'p:pump inject column detector waste',
};
// machine id, or kind:mode, or kind -> template
const MAP = {
  centrifuge: 'spin', 'spectrum': 'spectro', 'spectrum:nano': 'nano', color: 'spectro', fluor: 'fluor', 'fluor:qubit': 'fluor', atomic: 'flameatom', 'icp-ms': 'ms', microscope: 'scope',
  'electron-microscope': 'em', 'scanning-electron-microscope-sem': 'em', 'transmission-electron-microscope-tem': 'em', 'atomic-force-microscope-afm': 'afm', pcr: 'cycler', qpcr: 'cycler', dpcr: 'cycler',
  gel: 'gel', blot: 'blot', 'sterilize:steam': 'autoclave', 'sterilize:dry': 'heatcab', incubate: 'heatcab', 'orbital-shaker-incubator': 'shakeheat', 'anaerobic-jar': 'anjar', 'anaerobic-chamber': 'glovebox',
  cold: 'fridge', airflow: 'hood', 'airflow:fume': 'fume', chrom: 'lc', 'chrom:gc': 'gc', 'chrom:gcms': 'gc', mass: 'ms', weigh: 'balance', meter: 'ph', 'conductivity-meter': 'cond', 'salt-analyzer': 'cond',
  turbidimeter: 'scatter', nephelometer: 'scatter', refractometer: 'refract', 'brix-meter': 'refract', 'water-activity-meter': 'aw', cellcount: 'count', 'magnetic-stirrer': 'stir', 'vortex-mixer': 'shake',
  'laboratory-shaker': 'shake', 'water-bath': 'bath', 'hot-plate': 'hot', 'heating-mantle': 'mantle', reader: 'reader', washer: 'washer', clinical: 'chem', 'hematology-analyzer': 'count', 'blood-cell-counter': 'count',
  'electrolyte-analyzer': 'isean', 'blood-gas-analyzer': 'isean', 'coagulation-analyzer': 'coag', 'hba1c-analyzer': 'cartridge', 'urine-analyzer': 'stripr', 'esr-analyzer': 'esr', 'immunoassay-analyzer': 'immuno',
  'clia-analyzer': 'immuno', glucometer: 'gluco', osmometer: 'osmo', electroporate: 'epor', growth: 'growth', microid: 'ident', extract: 'extract', seq: 'seq', nmr: 'nmr', irspec: 'ftir', 'raman-spectrometer': 'raman', cd: 'cd',
  bioreactor: 'bio', 'bioreactor:airlift': 'airlift', 'bioreactor:packed': 'packed', 'bioreactor:membrane': 'mbr', 'bioreactor:flask': 'shake', 'dryer:freeze': 'freeze', 'dryer:spray': 'spray', lyse: 'homog', sonicator: 'sonic',
  'high-pressure-homogenizer': 'hph', 'cell-disruptor': 'hph', filter: 'vfilter', 'filter:tff': 'tff', 'filter:mf': 'tff', 'filter:uf': 'tff', 'filter:dialysis': 'dial', rheo: 'visc', texture: 'texture', 'moisture-analyzer': 'moist',
  'soxhlet-extraction-apparatus': 'soxhlet', 'food-fat-analyzer': 'soxhlet', 'kjeldahl-apparatus': 'kjel', 'protein-analyzer': 'kjel', 'muffle-furnace': 'furnace', 'bomb-calorimeter': 'calor', 'fiber-analyzer': 'fibre',
  transilluminator: 'illum', 'gel-documentation-system': 'geldoc', colony: 'colony', airsample: 'airs', 'purify:distil': 'still', 'purify:deionise': 'deion', desiccate: 'desic', flame: 'burner', streak: 'loop', 'inoculation-needle': 'loop',
  tlc: 'tlc', vacuum: 'pump', ecg: 'ecg', xray: 'xray', glass: 'vessel', burette: 'burette', pipette: 'pipet', micropipette: 'mpip', dropper: 'dropper', 'centrifuge-tube': 'tube', 'microcentrifuge-tube': 'tube', cryovial: 'tube',
  'test-tube': 'ttube', 'separating-funnel': 'sep', funnel: 'funnel', 'petri-dish': 'petri', 'glass-slide': 'slide', coverslip: 'cover', cuvette: 'cuvet', 'reagent-bottle': 'bottle', 'test-tube-rack': 'rack',
  spatula: 'tool', 'glass-rod': 'tool', 'watch-glass': 'ttube',
  // the nine fully custom machines (core/lab3d.py)
  'sim:microscope': 'scope', 'sim:centrifuge': 'spin', 'sim:spectrophotometer': 'spectro', 'sim:micropipette': 'mpip', 'sim:autoclave': 'autoclave', 'sim:gel': 'gel', 'sim:pcr': 'cycler', 'sim:ecg': 'ecg', 'sim:xray': 'xray',
};
// part|what you notice|the same in Hindi|the right repair|the same in Hindi|effect (shake, smoke, leak, dark, alarm)
const FAULTS = `
rotor|It shakes strongly and stops: IMBALANCE|मशीन बहुत हिलती है और रुक जाती है: IMBALANCE|Stop, wait, and place tubes of equal mass opposite each other|रोकें, इंतज़ार करें और बराबर वज़न की ट्यूब आमने-सामने रखें|shake
lidlock|The run does not start and the screen says LID|मशीन शुरू नहीं होती, स्क्रीन पर LID लिखा है|Close the lid until it clicks and clean the latch|ढक्कन क्लिक होने तक बंद करें और लैच साफ़ करें|alarm
motor|There is a burning smell and nothing turns|जलने की गंध है और कुछ घूम नहीं रहा|Switch off, unplug and call the service engineer|बंद करें, प्लग निकालें और इंजीनियर को बुलाएँ|smoke
lamp|The light is weak and readings jump up and down|रोशनी कमज़ोर है और रीडिंग ऊपर-नीचे होती है|Let it warm up; if it is still weak, replace the lamp|गरम होने दें; फिर भी कमज़ोर हो तो लैंप बदलें|dark
cuv|Absorbance is too high even with the blank|ब्लैंक में भी एब्जॉर्बेंस बहुत ज़्यादा है|Wipe the clear faces, remove bubbles and blank again|साफ़ सतह पोंछें, बुलबुले हटाएँ और फिर ब्लैंक करें|alarm
detector|The signal is a flat line for every sample|हर सैंपल में सिग्नल सीधी रेखा है|Check the detector settings and cable, then call service|डिटेक्टर की सेटिंग और केबल जाँचें, फिर सर्विस बुलाएँ|dark
nebul|The signal drops slowly during the run|चलते समय सिग्नल धीरे-धीरे गिरता है|Clean the blocked nebulizer and filter the samples|बंद नेब्युलाइज़र साफ़ करें और सैंपल छानें|alarm
objective|The image is hazy at every focus|हर फ़ोकस पर छवि धुँधली है|Clean old oil off the lens with lens paper|लेंस पेपर से पुराना तेल साफ़ करें|dark
hotlid|Little liquid is left and drops are on the caps|तरल कम बचा है और ढक्कन पर बूँदें हैं|Repair or switch on the heated lid and close it tightly|गरम ढक्कन चालू या ठीक करें और कसकर बंद करें|leak
peltier|The block does not reach the set temperature|ब्लॉक तय तापमान तक नहीं पहुँचता|Clean the vents and have the Peltier element checked|हवा के छेद साफ़ करें और पेल्टियर की जाँच कराएँ|alarm
fan|It overheats and shows a temperature alarm|मशीन ज़्यादा गरम होती है और अलार्म आता है|Switch off, clean the dust and check the fan|बंद करें, धूल साफ़ करें और पंखा जाँचें|alarm
anode|Bands run backwards out of the wells|बैंड उल्टी दिशा में चलते हैं|Connect red to plus at the far end and black near the wells|लाल को दूर वाले सिरे पर और काले को वेल के पास जोड़ें|alarm
buffer|Current is almost zero and bands do not move|करंट लगभग शून्य है और बैंड नहीं चलते|Add running buffer until the gel is covered|जेल डूबने तक रनिंग बफ़र डालें|leak
gel|Bands look melted and smiling|बैंड पिघले और मुड़े हुए दिखते हैं|Use a lower voltage or cold buffer|वोल्टेज घटाएँ या ठंडा बफ़र लें|smoke
gasket|Steam, cold or heat escapes at the door|दरवाज़े से भाप, ठंड या गर्मी निकलती है|Clean the seal; replace it if it is cracked|सील साफ़ करें; फटी हो तो बदलें|leak
svalve|Pressure goes above the limit|दबाव सीमा से ऊपर जा रहा है|Switch off, let it cool and have the valve tested|बंद करें, ठंडा होने दें और वाल्व की जाँच कराएँ|smoke
heater|It stays cold although it is switched on|चालू होने पर भी मशीन ठंडी रहती है|Switch off and have the heating element replaced|बंद करें और हीटिंग एलिमेंट बदलवाएँ|dark
tsensor|The display and a real thermometer do not agree|डिस्प्ले और असली थर्मामीटर अलग बताते हैं|Calibrate or replace the temperature sensor|तापमान सेंसर को कैलिब्रेट करें या बदलें|alarm
compr|It is getting warm inside and there is no hum|अंदर गर्म हो रहा है और कोई आवाज़ नहीं है|Move the samples to another freezer and call service|सैंपल दूसरे फ्रीज़र में रखें और सर्विस बुलाएँ|alarm
hepa|Airflow is low and plates get contaminated|हवा कम है और प्लेट में संदूषण आता है|Stop work and have the HEPA filter tested and changed|काम रोकें और हेपा फ़िल्टर की जाँच कराकर बदलें|alarm
duct|You can smell chemicals outside the hood|हुड के बाहर रसायन की गंध आती है|Stop, close the sash and report the exhaust fault|रुकें, सैश बंद करें और एग्ज़ॉस्ट की शिकायत करें|smoke
pump|Pressure goes up and down and the flow is uneven|दबाव घटता-बढ़ता है और बहाव बराबर नहीं है|Remove air bubbles (purge) and check for leaks|हवा के बुलबुले निकालें (पर्ज) और रिसाव जाँचें|leak
column|Pressure is very high and peaks are broad|दबाव बहुत ज़्यादा है और पीक चौड़े हैं|Filter the samples and wash or change the column|सैंपल छानें और कॉलम धोएँ या बदलें|alarm
cgas|Peaks come late and the baseline moves|पीक देर से आते हैं और बेसलाइन हिलती है|Find the gas leak and restore the flow|गैस का रिसाव ढूँढें और बहाव ठीक करें|leak
vac|The vacuum is poor and the run will not start|वैक्यूम कम है और मशीन शुरू नहीं होती|Check seals and pump oil, then pump down again|सील और पंप का तेल जाँचें, फिर दोबारा वैक्यूम बनाएँ|alarm
ionsrc|The signal is weak for all masses|हर मास पर सिग्नल कमज़ोर है|Clean the ion source|आयन सोर्स साफ़ करें|dark
feet|The bubble is off centre and the mass drifts|बबल बीच में नहीं है और वज़न बदलता रहता है|Level the balance, then calibrate it|तराज़ू को लेवल करें, फिर कैलिब्रेट करें|shake
shield|The last digits never become steady|आख़िरी अंक स्थिर नहीं होते|Close the doors and keep away from fans|दरवाज़े बंद करें और पंखे से दूर रखें|shake
bulb|pH changes very slowly in every buffer|हर बफ़र में पीएच बहुत धीरे बदलता है|Clean and soak the electrode, then calibrate|इलेक्ट्रोड साफ़ करके भिगोएँ, फिर कैलिब्रेट करें|alarm
plates2|Results are wrong even in a known standard|ज्ञात स्टैंडर्ड में भी परिणाम गलत है|Clean the electrodes and calibrate again|इलेक्ट्रोड साफ़ करें और फिर कैलिब्रेट करें|alarm
aperture|The count is very low and the screen says CLOG|गिनती बहुत कम है और स्क्रीन पर CLOG है|Run the cleaning cycle and remove clots|क्लीनिंग साइकल चलाएँ और थक्के हटाएँ|alarm
rprism|Pure water does not read zero|शुद्ध पानी में रीडिंग शून्य नहीं है|Clean the prism and set zero with distilled water|प्रिज़्म साफ़ करें और डिस्टिल्ड वॉटर से शून्य करें|alarm
stirbar|The bar jumps and rattles instead of turning|बार घूमने के बजाय उछलता और खड़खड़ाता है|Lower the speed, centre it, then increase slowly|रफ़्तार घटाएँ, बीच में रखें, फिर धीरे बढ़ाएँ|shake
clamp|A flask or lid is loose and moves|फ्लास्क या ढक्कन ढीला है और हिलता है|Stop and tighten the clamp|रोकें और क्लैंप कसें|shake
cutoff|Heating stops and the low-water light is on|हीटिंग बंद है और कम पानी की बत्ती जली है|Let it cool and fill with distilled water|ठंडा होने दें और डिस्टिल्ड वॉटर भरें|alarm
needles|Some wells stay full after washing|धोने के बाद कुछ वेल भरे रहते हैं|Unblock the needles and rinse with water|सुइयों की रुकावट हटाएँ और पानी से धोएँ|leak
plate96|One row gives strange values|एक पंक्ति में अजीब मान आते हैं|Remove bubbles, wipe the plate and read again|बुलबुले हटाएँ, प्लेट पोंछें और फिर पढ़ें|alarm
sprobe|Short sample alarm although the tube is full|ट्यूब भरी है फिर भी सैंपल कम का अलार्म है|Remove the clot and clean the probe|थक्का हटाएँ और प्रोब साफ़ करें|alarm
reagent|Control results are out of range today|आज कंट्रोल के परिणाम सीमा से बाहर हैं|Check the expiry date, load fresh reagent, repeat QC|तारीख़ जाँचें, नया रीएजेंट लगाएँ, QC दोहराएँ|alarm
ise|Sodium drifts in every sample|हर सैंपल में सोडियम बदलता रहता है|Clean and condition the electrode, then calibrate|इलेक्ट्रोड साफ़ और कंडीशन करें, फिर कैलिब्रेट करें|alarm
strip|An error appears as soon as the strip is used|स्ट्रिप लगाते ही एरर आता है|Use a new strip that is dry and in date|सूखी और सही तारीख़ वाली नई स्ट्रिप लें|alarm
cantil|The image is blurred and shows double shapes|छवि धुँधली है और दोहरी आकृतियाँ दिखती हैं|Fit a new sharp tip and align the laser again|नई तेज़ नोक लगाएँ और लेज़र फिर से सेट करें|alarm
capac|There is a loud pop and the display says ARC|तेज़ आवाज़ आती है और स्क्रीन पर ARC है|Remove salt and bubbles from the sample, use a new cuvette|सैंपल से नमक और बुलबुले हटाएँ, नया क्यूवेट लें|smoke
loped|The spectrum has a strange shape|स्पेक्ट्रम का आकार अजीब है|Clean both pedestals and blank again|दोनों पेडेस्टल साफ़ करें और फिर ब्लैंक करें|alarm
helium|The helium level alarm is on|हीलियम स्तर का अलार्म बज रहा है|Leave the room if gas escapes and call the engineer|गैस निकले तो कमरा छोड़ें और इंजीनियर को बुलाएँ|smoke
atr|Peaks appear although no sample is there|सैंपल न होने पर भी पीक दिखते हैं|Clean the crystal and take a new background|क्रिस्टल साफ़ करें और नया बैकग्राउंड लें|alarm
doprobe|Oxygen reads zero although air is flowing|हवा चल रही है फिर भी ऑक्सीजन शून्य है|Change the probe membrane and calibrate 0 and 100%|प्रोब की मेम्ब्रेन बदलें और 0 तथा 100% पर कैलिब्रेट करें|alarm
airfil|The culture smells odd: contamination|कल्चर से अजीब गंध: संदूषण|Stop the batch, sterilise and fit a new air filter|बैच रोकें, स्टेराइल करें और नया एयर फ़िल्टर लगाएँ|alarm
trap|Vapour reaches the pump|भाप पंप तक पहुँच रही है|Defrost the trap and cool it before starting|ट्रैप की बर्फ़ पिघलाएँ और शुरू से पहले ठंडा करें|leak
atom|Wet drops stick to the wall|गीली बूँदें दीवार पर चिपकती हैं|Clean the nozzle and lower the feed rate|नोज़ल साफ़ करें और फ़ीड कम करें|leak
memmod|Flow through the membrane is very slow|मेम्ब्रेन से बहाव बहुत धीमा है|Clean the fouled membrane|जमी हुई मेम्ब्रेन साफ़ करें|alarm
horn|There is foam and the sample is hot|झाग है और सैंपल गरम है|Use short pulses on ice and keep the tip below the surface|बर्फ़ पर छोटे पल्स दें और टिप सतह के नीचे रखें|smoke
filmem|Bacteria grow in the filtered liquid|छने हुए तरल में बैक्टीरिया बढ़ते हैं|Use a new intact membrane and do a leak test|नई सही मेम्ब्रेन लगाएँ और लीक टेस्ट करें|leak
bag|The bag is swollen and leaks|बैग फूला है और रिस रहा है|Leave space in the bag and close the clips well|बैग में जगह छोड़ें और क्लिप ठीक से बंद करें|leak
spindle|The reading says OFF SCALE|रीडिंग OFF SCALE है|Choose a smaller spindle or a lower speed|छोटा स्पिंडल या कम रफ़्तार चुनें|alarm
loadcell|The force is not zero with nothing on it|कुछ न होने पर भी बल शून्य नहीं है|Set zero and calibrate with a known weight|शून्य करें और ज्ञात वज़न से कैलिब्रेट करें|alarm
coldfin|Solvent smell; vapour is escaping|सॉल्वेंट की गंध; भाप बाहर जा रही है|Switch off the heat and restore the cooling water|हीट बंद करें और ठंडा पानी चालू करें|smoke
tcouple|The temperature shows an open circuit error|तापमान में open circuit एरर है|Switch off, let it cool and replace the thermocouple|बंद करें, ठंडा करें और थर्मोकपल बदलें|alarm
fuse|You press fire and nothing burns|फ़ायर दबाने पर कुछ नहीं जलता|Release the gas safely and fit a new wire|गैस सुरक्षित निकालें और नया तार लगाएँ|dark
uv|No bands can be seen|कोई बैंड नहीं दिखता|Check the lamp with the shield closed and replace it|शील्ड बंद रखकर लैंप जाँचें और बदलें|dark
catres|Conductivity of the pure water rises|शुद्ध पानी की कंडक्टिविटी बढ़ती है|Regenerate or replace the resin|रेज़िन को रीजनरेट करें या बदलें|alarm
silica|The crystals are pink and samples get damp|दाने गुलाबी हैं और सैंपल नम हो रहे हैं|Dry the silica gel in an oven until it is blue|सिलिका जेल को ओवन में नीला होने तक सुखाएँ|alarm
indic|The indicator stays blue|इंडिकेटर नीला ही रहता है|Air is leaking: use a new gas pack and close tightly|हवा आ रही है: नया गैस पैक लगाएँ और कसकर बंद करें|alarm
airhole|The flame is yellow and makes soot|लौ पीली है और कालिख बनाती है|Open the air hole slowly|हवा का छेद धीरे-धीरे खोलें|smoke
solvent|The spots washed into the solvent|धब्बे सॉल्वेंट में घुल गए|Use less solvent, keep it below the start line|सॉल्वेंट कम लें, शुरुआती रेखा से नीचे रखें|leak
oil|The pump is noisy and the oil is milky|पंप शोर करता है और तेल दूधिया है|Change the pump oil|पंप का तेल बदलें|smoke
elect|The ECG line is wavy and noisy|ईसीजी की रेखा हिलती और शोर वाली है|Clean the skin and fix the loose electrode|त्वचा साफ़ करें और ढीला इलेक्ट्रोड लगाएँ|shake
target|The tube is overheated and exposure is blocked|ट्यूब ज़्यादा गरम है और एक्सपोज़र बंद है|Wait for cooling before the next exposure|अगले एक्सपोज़र से पहले ठंडा होने दें|alarm
gwall|There is a thin crack in the glass|काँच में पतली दरार है|Do not use it; put it in the broken glass bin|इस्तेमाल न करें; टूटे काँच के डिब्बे में डालें|leak
menis|Your volume is different from your partner's|आपकी और साथी की मात्रा अलग आती है|Read the lowest point at eye level|आँख की सीध में सबसे नीचे का बिंदु पढ़ें|alarm
stopc|Liquid drips although the tap is closed|टोंटी बंद है फिर भी तरल टपकता है|Clean the stopcock and grease or replace it|स्टॉपकॉक साफ़ करें, ग्रीस लगाएँ या बदलें|leak
piston|The volume is always low|मात्रा हमेशा कम आती है|Replace the worn seal and calibrate by weighing water|घिसी सील बदलें और पानी तौलकर कैलिब्रेट करें|leak
cap|The sample has leaked or dried|सैंपल रिस गया या सूख गया|Close the cap fully and check the seal|ढक्कन पूरा बंद करें और सील जाँचें|leak
fpaper|Solid is seen in the filtered liquid|छने तरल में ठोस दिखता है|Fit a new paper that is not torn|नया बिना फटा पेपर लगाएँ|leak
smear|Cells lie on top of each other|कोशिकाएँ एक-दूसरे पर हैं|Make a thinner smear|और पतला स्मीयर बनाएँ|dark
rubber|Liquid does not come up|तरल ऊपर नहीं आता|Replace the cracked rubber bulb|फटा रबर बल्ब बदलें|leak
worke|Unknown traces are seen in your sample|सैंपल में अनजान चीज़ दिखती है|Wash and dry the tool before each use|हर बार इस्तेमाल से पहले धोकर सुखाएँ|alarm
holes|A tube leans and may fall|एक ट्यूब झुकी है और गिर सकती है|Use a rack that fits the tube size|ट्यूब के आकार वाला रैक लें|shake
clear|The reading is high; there are fingerprints|रीडिंग ज़्यादा है; उँगलियों के निशान हैं|Wipe with lint-free tissue and hold the frosted sides|बिना रोएँ वाले टिशू से पोंछें और धुँधली सतह पकड़ें|alarm
agar|Drops of water spread the colonies|पानी की बूँदों से कॉलोनी फैल गई|Dry the plate and incubate it upside down|प्लेट सुखाएँ और उल्टी रखकर इनक्यूबेट करें|leak
label|Nobody knows which sample this is|पता नहीं यह किसका सैंपल है|Discard it and label before use next time|इसे हटाएँ और अगली बार पहले नाम लिखें|alarm
`;
// daily care, in the right order: English|Hindi
const CARE = {
  spin: ['Unplug the machine|प्लग निकालें', 'Take out the rotor and buckets|रोटर और बकेट निकालें', 'Wipe the chamber with mild disinfectant|चैंबर को हल्के डिसइन्फ़ेक्टेंट से पोंछें', 'Dry everything and check the rotor for cracks|सब सुखाएँ और रोटर में दरार देखें', 'Fit the rotor and write it in the log book|रोटर लगाएँ और लॉग बुक में लिखें'],
  optic: ['Switch on and let the lamp warm up|चालू करें और लैंप गरम होने दें', 'Clean lenses or windows with lens paper|लेंस या खिड़की को लेंस पेपर से साफ़ करें', 'Set zero with the blank|ब्लैंक से शून्य करें', 'Check one known standard|एक ज्ञात स्टैंडर्ड जाँचें', 'Switch off, cover it and fill the log book|बंद करें, ढकें और लॉग बुक भरें'],
  heat: ['Switch off and let it cool|बंद करें और ठंडा होने दें', 'Remove samples and trays|सैंपल और ट्रे निकालें', 'Clean spills inside|अंदर गिरी चीज़ें साफ़ करें', 'Check the door seal|दरवाज़े की सील जाँचें', 'Compare the display with a thermometer and record|डिस्प्ले को थर्मामीटर से मिलाएँ और लिखें'],
  cold: ['Read and record the temperature|तापमान पढ़ें और लिखें', 'Check that the alarm works|अलार्म चलता है या नहीं देखें', 'Remove old, unlabelled samples|पुराने बिना नाम वाले सैंपल हटाएँ', 'Clear frost and wipe the seal|बर्फ़ हटाएँ और सील पोंछें', 'Close the door firmly and check again later|दरवाज़ा ठीक से बंद करें और बाद में फिर देखें'],
  fluid: ['Remove the samples|सैंपल निकालें', 'Rinse the lines with water or wash solution|पाइपों को पानी या वॉश घोल से धोएँ', 'Flush with storage solution|स्टोरेज घोल चलाएँ', 'Empty the waste safely|वेस्ट को सुरक्षित खाली करें', 'Switch off and fill the log book|बंद करें और लॉग बुक भरें'],
  probe: ['Rinse the probe with distilled water|प्रोब को डिस्टिल्ड वॉटर से धोएँ', 'Blot it gently, do not rub|हल्के से सोखें, रगड़ें नहीं', 'Calibrate with fresh standards|ताज़े स्टैंडर्ड से कैलिब्रेट करें', 'Check a middle standard|बीच का एक स्टैंडर्ड जाँचें', 'Keep the probe in storage solution|प्रोब को स्टोरेज घोल में रखें'],
  clinic: ['Check reagents, expiry dates and waste|रीएजेंट, तारीख़ और वेस्ट जाँचें', 'Run the start-up wash|शुरुआती वॉश चलाएँ', 'Run quality control samples|QC सैंपल चलाएँ', 'Accept QC, then run patient samples|QC सही हो तभी मरीज़ के सैंपल चलाएँ', 'Run the shutdown wash and disinfect|बंद करने वाला वॉश चलाएँ और साफ़ करें'],
  glass: ['Empty it into the correct waste|सही वेस्ट में खाली करें', 'Wash with detergent and a brush|डिटर्जेंट और ब्रश से धोएँ', 'Rinse with tap water|नल के पानी से धोएँ', 'Rinse with distilled water|डिस्टिल्ड वॉटर से धोएँ', 'Dry it and check for cracks|सुखाएँ और दरार देखें'],
  vacuum: ['Release the vacuum slowly|वैक्यूम धीरे-धीरे छोड़ें', 'Switch off the pump|पंप बंद करें', 'Remove the sample|सैंपल निकालें', 'Check pump oil and seals|पंप का तेल और सील जाँचें', 'Clean, close and record|साफ़ करें, बंद करें और लिखें'],
  gelc: ['Switch off the power supply|पावर सप्लाई बंद करें', 'Disconnect the leads and open the lid|तार निकालें और ढक्कन खोलें', 'Take out the gel with gloves|दस्ताने पहनकर जेल निकालें', 'Throw gel and buffer in the correct waste|जेल और बफ़र सही वेस्ट में डालें', 'Rinse with distilled water and dry; do not touch the wires|डिस्टिल्ड वॉटर से धोकर सुखाएँ; तार न छुएँ'],
  hoodc: ['Switch on the blower and wait|ब्लोअर चालू करें और इंतज़ार करें', 'Check the airflow gauge|हवा का गेज जाँचें', 'Wipe the surface before work|काम से पहले सतह पोंछें', 'Remove everything after work and wipe again|काम के बाद सब हटाएँ और फिर पोंछें', 'Close the sash and record|सैश बंद करें और लिखें'],
  gen: ['Switch off and unplug|बंद करें और प्लग निकालें', 'Remove the sample|सैंपल निकालें', 'Clean all surfaces that touched the sample|सैंपल से छुई सतह साफ़ करें', 'Check cables and moving parts|तार और चलने वाले भाग जाँचें', 'Cover it and fill the log book|ढकें और लॉग बुक भरें'],
};
const CARE_OF = {spin: 'spin', spectro: 'optic', fluor: 'optic', scope: 'optic', reader: 'optic', scatter: 'optic', refract: 'optic', nano: 'optic', ftir: 'optic', raman: 'optic', cd: 'optic', heatcab: 'heat', furnace: 'heat', autoclave: 'heat',
  bath: 'heat', hot: 'heat', mantle: 'heat', cycler: 'heat', shakeheat: 'heat', moist: 'heat', fridge: 'cold', lc: 'fluid', cartridge: 'fluid', washer: 'fluid', tff: 'fluid', bio: 'fluid', airlift: 'fluid', packed: 'fluid', mbr: 'fluid', flameatom: 'fluid', deion: 'fluid',
  ph: 'probe', cond: 'probe', chem: 'clinic', isean: 'clinic', coag: 'clinic', immuno: 'clinic', count: 'clinic', stripr: 'clinic', gluco: 'clinic', esr: 'clinic', osmo: 'clinic', vessel: 'glass', burette: 'glass', pipet: 'glass', ttube: 'glass', sep: 'glass',
  funnel: 'glass', cuvet: 'glass', bottle: 'glass', dropper: 'glass', petri: 'glass', slide: 'glass', cover: 'glass', tube: 'glass', tool: 'glass', em: 'vacuum', ms: 'vacuum', freeze: 'vacuum', pump: 'vacuum', vfilter: 'vacuum', desic: 'vacuum', gel: 'gelc', blot: 'gelc', hood: 'hoodc', fume: 'hoodc'};
// calibration practice: name, unit, known standards, decimals, tolerance
const CAL = {ph: ['pH', [4, 7, 10], 2, 0.05], balance: ['g', [0, 50, 100], 3, 0.02], mpip: ['µL', [10, 50, 100], 1, 0.5], cond: ['µS/cm', [84, 1413], 0, 15], refract: ['°Bx', [0, 10, 20], 1, 0.15], heatcab: ['°C', [37, 60], 1, 0.3], bath: ['°C', [37, 60], 1, 0.3],
  scatter: ['NTU', [0, 20, 100], 1, 1], spectro: ['A', [0, 0.5, 1], 3, 0.01], loadcell: ['N', [0, 10], 2, 0.05], texture: ['N', [0, 10, 50], 1, 0.3]};
const rows = (text, keys) => Object.fromEntries(text.trim().split('\n').map(l => { const v = l.split('|'); return [v[0], Object.fromEntries(keys.map((k, i) => [k, v[i]]))]; }));
export const parts = rows(LIB, ['id', 'en', 'hi', 'fen', 'fhi', 'shape', 'color']);
export const faults = rows(FAULTS, ['id', 'en', 'hi', 'fixen', 'fixhi', 'fx']);
export function machine(id, kind, mode) {
  const t = MAP[id] || MAP[kind + ':' + (mode || '')] || MAP[kind]; if (!t) return null;
  const [layout, list] = TPL[t].split(':');
  return {tpl: t, layout, parts: list.split(' ').map(p => parts[p]), care: CARE[CARE_OF[t] || 'gen'].map(x => x.split('|')), cal: CAL[t] || null};
}
export const _all = {TPL, MAP, CARE, CARE_OF, CAL};
