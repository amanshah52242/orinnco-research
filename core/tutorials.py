import streamlit as st

LANGUAGES = ["English"]

# Official ORINNCO YouTube channel (all tutorial videos)
YOUTUBE_CHANNEL = "https://www.youtube.com/@heym.a.n"

# ------------------------------------------------------------------
# VIDEOS: paste a YouTube (or any video) link for a tool and language.
# Leave it "" until the video is ready; the written steps show instead.
# Example: "BLAST Explorer": {"English": "https://youtu.be/xxxx", "हिन्दी (Hindi)": ""},
# ------------------------------------------------------------------
TUTORIAL_VIDEOS = {
    "BLAST Explorer": {"English": "", "हिन्दी (Hindi)": ""},
    "DNA RNA Analyzer": {"English": "", "हिन्दी (Hindi)": ""},
    "Protein Sequence Explorer": {"English": "", "हिन्दी (Hindi)": ""},
    "Amino Acid Explorer": {"English": "", "हिन्दी (Hindi)": ""},
    "Active Site Explorer": {"English": "", "हिन्दी (Hindi)": ""},
    "Protein Structure Analysis": {"English": "", "हिन्दी (Hindi)": ""},
    "Protein 3D Structure Explorer": {"English": "", "हिन्दी (Hindi)": ""},
    "Literature Search": {"English": "", "हिन्दी (Hindi)": ""},
    "Biological Database Explorer": {"English": "", "हिन्दी (Hindi)": ""},
    "Research Project Workspace": {"English": "", "हिन्दी (Hindi)": ""},
}

# Where each tool lives: a page file, or a Dashboard section name
TOOL_LOCATION = {
    "BLAST Explorer": "app_pages/BLAST_Explorer.py",
    "DNA RNA Analyzer": "app_pages/DNA_RNA_Analyzer.py",
    "Protein Sequence Explorer": "app_pages/Protein_Sequence_Explorer.py",
    "Amino Acid Explorer": "app_pages/Amino_Acid_Explorer.py",
    "Active Site Explorer": "app_pages/Active_Site_Explorer.py",
    "Protein Structure Analysis": "app_pages/Protein_Structure_Analysis.py",
    "Protein 3D Structure Explorer": "app_pages/Protein_3D_Structure_Explorer.py",
    "Literature Search": "section:Literature Search",
    "Biological Database Explorer": "section:Biological Database Explorer",
    "Research Project Workspace": "app_pages/Research_Project_Workspace.py",
    "Daily Challenge & Flashcards": "https://orinnco.com/practice/",
    "Install ORINNCO on your phone": "https://orinnco.com/practice/",
    "Share a certificate": "pricing.py",
    "College report & attendance": "institutional.py",
}

GUIDES = {
    "BLAST Explorer": {
        "what": {
            "English": "Finds sequences in the NCBI database that are similar to your DNA or protein sequence.",
            "हिन्दी (Hindi)": "आपके DNA या प्रोटीन सीक्वेंस से मिलते-जुलते सीक्वेंस NCBI डेटाबेस में ढूँढता है।",
        },
        "English": [
            "Open ☰ Menu → Tools → BLAST Explorer.",
            "In the BLAST Search tab, choose the sequence type: DNA (BLASTN) or Protein (BLASTP).",
            "Paste your sequence in the box (plain letters or FASTA format).",
            "Click 🚀 Submit BLAST Search. You get a Request ID.",
            "Wait 1 to 3 minutes, then click 📥 Retrieve BLAST Results.",
            "Read the table: higher identity % and smaller E-value mean a better match.",
            "Click 💾 Save Results to keep them, or download them as CSV.",
        ],
        "हिन्दी (Hindi)": [
            "☰ Menu → Tools → BLAST Explorer खोलें।",
            "BLAST Search टैब में सीक्वेंस का प्रकार चुनें: DNA (BLASTN) या Protein (BLASTP)।",
            "अपना सीक्वेंस बॉक्स में पेस्ट करें (सीधे अक्षर या FASTA फ़ॉर्मेट)।",
            "🚀 Submit BLAST Search पर क्लिक करें। आपको एक Request ID मिलेगा।",
            "1 से 3 मिनट रुकें, फिर 📥 Retrieve BLAST Results पर क्लिक करें।",
            "टेबल पढ़ें: ज़्यादा identity % और छोटा E-value मतलब बेहतर मैच।",
            "रिज़ल्ट रखने के लिए 💾 Save Results दबाएँ, या CSV डाउनलोड करें।",
        ],
    },
    "DNA RNA Analyzer": {
        "what": {
            "English": "Analyses a DNA or RNA sequence: length, GC content, reverse complement, transcription and translation.",
            "हिन्दी (Hindi)": "DNA या RNA सीक्वेंस का विश्लेषण करता है: लंबाई, GC content, reverse complement, transcription और translation।",
        },
        "English": [
            "Open ☰ Menu → Tools → DNA RNA Analyzer.",
            "Select the sequence type: DNA or RNA.",
            "Upload a FASTA/TXT file, or paste the sequence in the text box.",
            "Click 🔬 Analyze Sequence.",
            "Scroll down to see statistics, nucleotide composition, reverse complement and the six reading frames.",
            "Use the download buttons to save any result.",
        ],
        "हिन्दी (Hindi)": [
            "☰ Menu → Tools → DNA RNA Analyzer खोलें।",
            "सीक्वेंस का प्रकार चुनें: DNA या RNA।",
            "FASTA/TXT फ़ाइल अपलोड करें, या सीक्वेंस टेक्स्ट बॉक्स में पेस्ट करें।",
            "🔬 Analyze Sequence पर क्लिक करें।",
            "नीचे स्क्रॉल करें: statistics, nucleotide composition, reverse complement और छह reading frames दिखेंगे।",
            "कोई भी रिज़ल्ट सेव करने के लिए download बटन का उपयोग करें।",
        ],
    },
    "Protein Sequence Explorer": {
        "what": {
            "English": "Gets a protein's details and amino acid sequence from UniProt using its accession ID.",
            "हिन्दी (Hindi)": "UniProt accession ID से किसी प्रोटीन की जानकारी और amino acid सीक्वेंस लाता है।",
        },
        "English": [
            "Open ☰ Menu → Tools → Protein Sequence Explorer.",
            "Type a UniProt Accession ID, for example P26222.",
            "Click 🔍 Retrieve Protein Sequence.",
            "Read the protein information, the full sequence and its amino acid composition.",
            "Download the sequence if you need it for BLAST or other tools.",
        ],
        "हिन्दी (Hindi)": [
            "☰ Menu → Tools → Protein Sequence Explorer खोलें।",
            "UniProt Accession ID लिखें, जैसे P26222।",
            "🔍 Retrieve Protein Sequence पर क्लिक करें।",
            "प्रोटीन की जानकारी, पूरा सीक्वेंस और amino acid composition देखें।",
            "BLAST या दूसरे टूल के लिए ज़रूरत हो तो सीक्वेंस डाउनलोड करें।",
        ],
    },
    "Amino Acid Explorer": {
        "what": {
            "English": "Shows the amino acid make-up of a protein structure from the PDB.",
            "हिन्दी (Hindi)": "PDB से किसी प्रोटीन स्ट्रक्चर के amino acids की बनावट दिखाता है।",
        },
        "English": [
            "Open ☰ Menu → Tools → Amino Acid Explorer.",
            "Enter a PDB ID, for example 1EG1.",
            "Click Analyse Amino Acids.",
            "Pick a chain if the structure has more than one.",
            "See the composition chart and the sequence, and download them if needed.",
        ],
        "हिन्दी (Hindi)": [
            "☰ Menu → Tools → Amino Acid Explorer खोलें।",
            "PDB ID डालें, जैसे 1EG1।",
            "Analyse Amino Acids पर क्लिक करें।",
            "अगर स्ट्रक्चर में एक से ज़्यादा chain हैं तो एक chain चुनें।",
            "Composition चार्ट और सीक्वेंस देखें, ज़रूरत हो तो डाउनलोड करें।",
        ],
    },
    "Active Site Explorer": {
        "what": {
            "English": "Finds the catalytic (active site) residues of an enzyme from UniProt annotations.",
            "हिन्दी (Hindi)": "UniProt जानकारी से किसी एंज़ाइम के catalytic (active site) residues ढूँढता है।",
        },
        "English": [
            "Open ☰ Menu → Tools → Active Site Explorer.",
            "Enter a UniProt Accession, for example P07981.",
            "Click Analyse Functional Sites.",
            "Read the Catalytic Residues table and the positions on the sequence.",
            "Download the annotations as a file if you need them.",
        ],
        "हिन्दी (Hindi)": [
            "☰ Menu → Tools → Active Site Explorer खोलें।",
            "UniProt Accession डालें, जैसे P07981।",
            "Analyse Functional Sites पर क्लिक करें।",
            "Catalytic Residues टेबल और सीक्वेंस पर उनकी जगह देखें।",
            "ज़रूरत हो तो annotations फ़ाइल के रूप में डाउनलोड करें।",
        ],
    },
    "Protein Structure Analysis": {
        "what": {
            "English": "Shows experimental details of a protein structure from the PDB (method, resolution, chains).",
            "हिन्दी (Hindi)": "PDB से प्रोटीन स्ट्रक्चर की experimental जानकारी दिखाता है (method, resolution, chains)।",
        },
        "English": [
            "Open ☰ Menu → Tools → Protein Structure Analysis.",
            "Enter a PDB ID, for example 1EG1.",
            "Click Analyse Structure.",
            "Read the experimental information and download the summary.",
        ],
        "हिन्दी (Hindi)": [
            "☰ Menu → Tools → Protein Structure Analysis खोलें।",
            "PDB ID डालें, जैसे 1EG1।",
            "Analyse Structure पर क्लिक करें।",
            "Experimental जानकारी पढ़ें और summary डाउनलोड करें।",
        ],
    },
    "Protein 3D Structure Explorer": {
        "what": {
            "English": "Shows a protein in interactive 3D.",
            "हिन्दी (Hindi)": "प्रोटीन को interactive 3D में दिखाता है।",
        },
        "English": [
            "Open ☰ Menu → Tools → Protein 3D Structure Explorer.",
            "Drag with the mouse to rotate the structure, and scroll to zoom.",
            "Look for the highlighted regions described on the page.",
        ],
        "हिन्दी (Hindi)": [
            "☰ Menu → Tools → Protein 3D Structure Explorer खोलें।",
            "स्ट्रक्चर घुमाने के लिए माउस से drag करें, zoom के लिए scroll करें।",
            "पेज पर बताए गए highlighted हिस्सों को देखें।",
        ],
    },
    "Literature Search": {
        "what": {
            "English": "Searches scientific papers in Europe PMC and PubMed.",
            "हिन्दी (Hindi)": "Europe PMC और PubMed में scientific research papers खोजता है।",
        },
        "English": [
            "Open ☰ Menu → Research → Literature Search.",
            "Type a topic, for example: cellulase production from agricultural waste.",
            "Choose the database (Europe PMC, PubMed or Both) and the number of results.",
            "Click 🔍 Search Scientific Literature.",
            "Open a paper's link to read it, or click 💾 Save Paper to keep it in your Research Library.",
        ],
        "हिन्दी (Hindi)": [
            "☰ Menu → Research → Literature Search खोलें।",
            "कोई विषय लिखें, जैसे: cellulase production from agricultural waste।",
            "डेटाबेस (Europe PMC, PubMed या Both) और रिज़ल्ट की संख्या चुनें।",
            "🔍 Search Scientific Literature पर क्लिक करें।",
            "पेपर पढ़ने के लिए उसका लिंक खोलें, या 💾 Save Paper दबाकर Research Library में रखें।",
        ],
    },
    "Biological Database Explorer": {
        "what": {
            "English": "Searches real records in UniProt (proteins), NCBI Gene and NCBI Taxonomy (organisms).",
            "हिन्दी (Hindi)": "UniProt (प्रोटीन), NCBI Gene और NCBI Taxonomy (जीव) में असली रिकॉर्ड खोजता है।",
        },
        "English": [
            "Open ☰ Menu → Research → Biological Database Explorer.",
            "Select a database: proteins, genes or organisms.",
            "Type a search word, for example cellulase or Trichoderma reesei.",
            "Choose the maximum number of records.",
            "Click 🔍 Search Biological Database and read the results.",
        ],
        "हिन्दी (Hindi)": [
            "☰ Menu → Research → Biological Database Explorer खोलें।",
            "डेटाबेस चुनें: प्रोटीन, जीन या जीव।",
            "खोज शब्द लिखें, जैसे cellulase या Trichoderma reesei।",
            "अधिकतम रिकॉर्ड की संख्या चुनें।",
            "🔍 Search Biological Database पर क्लिक करें और रिज़ल्ट देखें।",
        ],
    },
    "Research Project Workspace": {
        "what": {
            "English": "Keeps your research projects and notes in one private place.",
            "हिन्दी (Hindi)": "आपके research projects और notes को एक निजी जगह पर रखता है।",
        },
        "English": [
            "Open ☰ Menu → Tools → Research Project Workspace.",
            "In the first tab, enter a project name, field and description, then create the project.",
            "Open the projects tab and select your project.",
            "Change its status (Active, On Hold, Completed) and click Update Project Status.",
            "Add research notes with a title and content. Download all notes as CSV anytime.",
        ],
        "हिन्दी (Hindi)": [
            "☰ Menu → Tools → Research Project Workspace खोलें।",
            "पहले टैब में प्रोजेक्ट का नाम, फ़ील्ड और विवरण लिखकर प्रोजेक्ट बनाएँ।",
            "Projects टैब खोलें और अपना प्रोजेक्ट चुनें।",
            "उसका status (Active, On Hold, Completed) बदलें और Update Project Status दबाएँ।",
            "Title और content के साथ research notes जोड़ें। सभी notes कभी भी CSV में डाउनलोड करें।",
        ],
    },
    "Daily Challenge & Flashcards": {
        "what": {"English": "Five new questions a day and flashcards for lab machines, bones and organs.",
                 "हिन्दी (Hindi)": "हर दिन 5 नए सवाल, और लैब मशीनों, हड्डियों और अंगों के फ्लैशकार्ड।"},
        "English": [
            "Open orinnco.com/practice, or press 🔥 Daily challenge at the bottom of any page.",
            "Press Start and answer the 5 questions. The right answer is shown after each one.",
            "Come back every day to keep your 🔥 streak and earn badges.",
            "In Flashcards, choose a set and tap a card to see the answer. Press I know it, or Not yet to see it again soon.",
            "Progress is saved in that browser only. Clearing the browser removes it.",
        ],
        "हिन्दी (Hindi)": [
            "orinnco.com/practice खोलें, या किसी भी पेज के नीचे 🔥 Daily challenge दबाएँ।",
            "Start दबाकर 5 सवालों के जवाब दें। हर सवाल के बाद सही जवाब दिखता है।",
            "🔥 स्ट्रीक और बैज के लिए रोज़ आएँ।",
            "Flashcards में सेट चुनें और जवाब देखने के लिए कार्ड पर टैप करें।",
            "प्रगति सिर्फ़ उसी ब्राउज़र में रहती है।",
        ],
    },
    "Install ORINNCO on your phone": {
        "what": {"English": "Puts an ORINNCO icon on your home screen. Practice pages then open without internet too.",
                 "हिन्दी (Hindi)": "होम स्क्रीन पर ORINNCO का आइकन लगाता है। प्रैक्टिस पेज बिना इंटरनेट भी खुलते हैं।"},
        "English": [
            "On the phone, open orinnco.com/practice in Chrome (Android) or Safari (iPhone).",
            "Android: press Install app. iPhone: press Share, then Add to Home Screen.",
            "Open ORINNCO from the new icon. The menu at the bottom has Home, Challenge, Cards, Tools and Me.",
            "Home also opens Body Lens, the 3D practicals, and your account pages such as the virtual lab and certificates.",
            "Without internet you can use the daily challenge, flashcards, calculators, glossary, machine notes, the 3D microscope and the 3D PCR. "
            "Body Lens works for the parts you have already opened with internet.",
            "Signing in, the other lab machines, results and payments need internet.",
        ],
        "हिन्दी (Hindi)": [
            "फ़ोन पर Chrome (Android) या Safari (iPhone) में orinnco.com/practice खोलें।",
            "Android: Install app दबाएँ। iPhone: Share, फिर Add to Home Screen दबाएँ।",
            "नए आइकन से ORINNCO खोलें।",
            "बिना इंटरनेट: दैनिक चैलेंज, फ्लैशकार्ड, 3D माइक्रोस्कोप और 3D PCR।",
            "लॉगिन, बाकी मशीनें, रिज़ल्ट और पेमेंट के लिए इंटरनेट चाहिए।",
        ],
    },
    "Share a certificate": {
        "what": {"English": "Sends your certificate's check link on WhatsApp, or adds it to your LinkedIn profile.",
                 "हिन्दी (Hindi)": "सर्टिफिकेट का लिंक WhatsApp पर भेजता है, या LinkedIn प्रोफ़ाइल में जोड़ता है।"},
        "English": [
            "Open your certificate: on the Plans page, or in Exam Prep & Courses.",
            "Press 💬 Share on WhatsApp and choose a person or group.",
            "Press 💼 Add to LinkedIn to fill in the certificate details on LinkedIn, then save there.",
            "Anyone who opens the link sees your name, course and score on ORINNCO's check page.",
        ],
        "हिन्दी (Hindi)": [
            "अपना सर्टिफिकेट खोलें: Plans पेज पर, या Exam Prep & Courses में।",
            "💬 Share on WhatsApp दबाएँ और व्यक्ति या ग्रुप चुनें।",
            "💼 Add to LinkedIn दबाएँ, फिर LinkedIn पर सेव करें।",
            "लिंक खोलने वाले को आपका नाम, कोर्स और स्कोर दिखता है।",
        ],
    },
    "College report & attendance": {
        "what": {"English": "For college admins: a monthly PDF report and a day-by-day practice sheet for Excel.",
                 "हिन्दी (Hindi)": "कॉलेज एडमिन के लिए: महीने की PDF रिपोर्ट और Excel के लिए हाज़िरी शीट।"},
        "English": [
            "Open your college dashboard and press 📈 Activity.",
            "Choose the month and, if you want, one class.",
            "Press Monthly report (PDF) for the summary, or Attendance (Excel, CSV) for every day.",
            "P means the student did practical work in ORINNCO that day. Only opening a page does not count.",
        ],
        "हिन्दी (Hindi)": [
            "कॉलेज डैशबोर्ड खोलें और 📈 Activity दबाएँ।",
            "महीना चुनें, और चाहें तो एक क्लास।",
            "Monthly report (PDF) या Attendance (Excel, CSV) दबाएँ।",
            "P का मतलब उस दिन छात्र ने ORINNCO में प्रैक्टिकल किया।",
        ],
    },
}

UI_TEXT = {
    "English": {"what": "What it does", "steps": "Step by step", "open": "Open this tool",
                "soon": "🎬 Video for this tool is coming soon. Follow the steps below."},
    "हिन्दी (Hindi)": {"what": "यह क्या करता है", "steps": "स्टेप बाय स्टेप", "open": "यह टूल खोलें",
                       "soon": "🎬 इस टूल का वीडियो जल्द आएगा। तब तक नीचे दिए स्टेप्स देखें।"},
}


TUTORIAL_CSS = """
<style>
[role="dialog"]:has(.st-key-orinnco_tutorials) { background: #0f1424 !important; }
[role="dialog"]:has(.st-key-orinnco_tutorials) h2 { color: #7dd3fc !important; }
[role="dialog"]:has(.st-key-orinnco_tutorials) button[aria-label="Close"] { color: #e2e8ff !important; }
.st-key-orinnco_tutorials p, .st-key-orinnco_tutorials li,
.st-key-orinnco_tutorials label, .st-key-orinnco_tutorials strong { color: #e2e8ff !important; }
.st-key-orinnco_tutorials [data-testid="stAlert"] p { color: #1e3a8a !important; }
</style>
"""


@st.dialog("🎬 How to use ORINNCO tools", width="large")
def tutorials_dialog(home_page):
    st.markdown(TUTORIAL_CSS, unsafe_allow_html=True)
    with st.container(key="orinnco_tutorials"):
        _tutorial_body(home_page)


def _tutorial_body(home_page):
    c1, c2 = st.columns([1, 2])
    language = "English"  # ENGLISH_ONLY: Hindi guides are hidden
    tool = c2.selectbox("Tool", list(GUIDES), key="tutorial_tool")
    text = UI_TEXT[language]
    guide = GUIDES[tool]

    st.link_button("▶️ Watch all tutorials on our YouTube channel", YOUTUBE_CHANNEL)

    video = TUTORIAL_VIDEOS.get(tool, {}).get(language, "")
    if video:
        st.video(video)
    else:
        st.info(text["soon"])

    st.markdown(f"**{text['what']}:** {guide['what'][language]}")
    st.markdown(f"**{text['steps']}**")
    for number, step in enumerate(guide[language], 1):
        st.markdown(f"{number}. {step}")

    location = TOOL_LOCATION[tool]
    if location.startswith("https://"):
        st.link_button(text["open"] + " →", location, type="primary")
    elif st.button(text["open"] + " →", type="primary"):
        if location.startswith("section:"):
            st.session_state["home_section"] = location.split(":", 1)[1]
            st.switch_page(home_page)
        st.switch_page(location)
