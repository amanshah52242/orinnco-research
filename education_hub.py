import streamlit as st

st.title("📚 Education Hub")
st.caption(
    "Everything a student needs in one place: what you study, the entrance exams, "
    "trusted free learning resources and where each path can take you."
)

# Each field: about, branches (with key subjects), exams, free resources, careers
MEDICAL = {
    "MBBS (Doctor)": {
        "about": "5.5 years including a 1-year internship. Trains you to diagnose and treat patients.",
        "subjects": ["Anatomy", "Physiology", "Biochemistry", "Pathology", "Pharmacology", "Microbiology",
                     "Forensic Medicine", "Community Medicine", "Medicine", "Surgery", "Paediatrics", "Obstetrics & Gynaecology"],
        "exams": ["NEET-UG (admission)", "NEET-PG / NExT (post-graduation)", "USMLE / PLAB (abroad)"],
        "careers": ["Physician", "Surgeon", "Specialist after MD/MS", "Public health officer", "Medical researcher"],
    },
    "BDS (Dentistry)": {
        "about": "5 years including internship. Focuses on oral health, teeth and jaw.",
        "subjects": ["Dental Anatomy", "Oral Pathology", "Prosthodontics", "Orthodontics", "Periodontics", "Oral Surgery"],
        "exams": ["NEET-UG", "NEET-MDS"],
        "careers": ["Dentist", "Orthodontist", "Oral surgeon", "Dental researcher"],
    },
    "AYUSH (BAMS, BHMS, BUMS)": {
        "about": "Ayurveda, Homoeopathy and Unani medicine degrees, about 5.5 years.",
        "subjects": ["Anatomy", "Physiology", "Dravyaguna / Materia Medica", "Pathology", "Clinical practice"],
        "exams": ["NEET-UG", "AIAPGET (post-graduation)"],
        "careers": ["AYUSH doctor", "Wellness centre", "Herbal product research", "Government AYUSH services"],
    },
    "Nursing": {
        "about": "B.Sc Nursing is 4 years. Nurses deliver and coordinate patient care.",
        "subjects": ["Anatomy & Physiology", "Nutrition", "Medical-Surgical Nursing", "Child Health Nursing", "Mental Health Nursing", "Community Health Nursing"],
        "exams": ["NEET-UG or state / institute nursing entrance tests"],
        "careers": ["Staff nurse", "ICU / critical care nurse", "Nurse educator", "Nursing abroad (NCLEX, OET)"],
    },
    "Pharmacy": {
        "about": "B.Pharm is 4 years, Pharm.D is 6 years. Science of medicines.",
        "subjects": ["Pharmaceutics", "Pharmaceutical Chemistry", "Pharmacology", "Pharmacognosy", "Clinical Pharmacy"],
        "exams": ["State CETs / institute tests", "GPAT (M.Pharm)", "NIPER JEE"],
        "careers": ["Pharmacist", "Drug development", "Quality control", "Regulatory affairs", "Clinical research"],
    },
    "Physiotherapy & Allied Health": {
        "about": "BPT (4.5 years), Medical Lab Technology, Radiology, Optometry and more.",
        "subjects": ["Anatomy", "Biomechanics", "Exercise Therapy", "Lab diagnostics", "Imaging techniques"],
        "exams": ["State / university entrance tests", "Some via NEET-UG scores"],
        "careers": ["Physiotherapist", "Lab technologist", "Radiographer", "Optometrist", "Sports rehab"],
    },
}
MEDICAL_RESOURCES = [
    ("NEET-UG official site (NTA)", "https://neet.nta.nic.in"),
    ("NCERT textbooks (Class 11-12 Biology, Chemistry, Physics)", "https://ncert.nic.in/textbook.php"),
    ("Khan Academy: Health & Medicine", "https://www.khanacademy.org/science/health-and-medicine"),
    ("NCBI Bookshelf: free medical textbooks", "https://www.ncbi.nlm.nih.gov/books/"),
    ("PubMed: medical research papers", "https://pubmed.ncbi.nlm.nih.gov"),
    ("WHO: health topics and guidelines", "https://www.who.int/health-topics"),
    ("SWAYAM: free government courses", "https://swayam.gov.in"),
]

ENGINEERING = {
    "Computer Science (CSE)": {
        "about": "Programming, algorithms and how computers and software systems work.",
        "subjects": ["Programming (C, Python, Java)", "Data Structures & Algorithms", "Operating Systems", "Databases",
                     "Computer Networks", "Theory of Computation", "Software Engineering"],
        "exams": ["JEE Main", "JEE Advanced (IITs)", "State CETs", "GATE (M.Tech / PSU jobs)"],
        "careers": ["Software engineer", "Web / app developer", "Cybersecurity", "Cloud engineer", "Researcher"],
    },
    "AI & Data Science": {
        "about": "Teaching computers to learn from data. One of the fastest-growing branches.",
        "subjects": ["Linear Algebra", "Probability & Statistics", "Python", "Machine Learning", "Deep Learning", "Big Data"],
        "exams": ["JEE Main", "State CETs", "GATE (DA paper)"],
        "careers": ["Data scientist", "ML engineer", "AI researcher", "Data analyst"],
    },
    "Electronics & Communication (ECE)": {
        "about": "Circuits, chips, signals and communication systems.",
        "subjects": ["Analog & Digital Electronics", "Signals & Systems", "Microprocessors", "VLSI", "Communication Systems"],
        "exams": ["JEE Main", "JEE Advanced", "GATE (EC)"],
        "careers": ["Chip / VLSI design", "Embedded systems", "Telecom engineer", "IoT developer"],
    },
    "Electrical (EE)": {
        "about": "Power generation, machines, and electrical systems.",
        "subjects": ["Circuit Theory", "Electrical Machines", "Power Systems", "Control Systems", "Power Electronics"],
        "exams": ["JEE Main", "JEE Advanced", "GATE (EE)"],
        "careers": ["Power sector", "Electric vehicles", "Renewable energy", "PSU engineer"],
    },
    "Mechanical": {
        "about": "Design and manufacturing of machines, engines and moving systems.",
        "subjects": ["Engineering Mechanics", "Thermodynamics", "Fluid Mechanics", "Machine Design", "Manufacturing", "CAD/CAM"],
        "exams": ["JEE Main", "JEE Advanced", "GATE (ME)"],
        "careers": ["Automobile & aerospace", "Robotics", "Manufacturing", "Design engineer"],
    },
    "Civil": {
        "about": "Buildings, roads, bridges, water and the built environment.",
        "subjects": ["Structural Analysis", "Geotechnical Engineering", "Surveying", "Transportation", "Environmental Engineering"],
        "exams": ["JEE Main", "JEE Advanced", "GATE (CE)"],
        "careers": ["Site / structural engineer", "Urban planning", "Government PWD / PSU", "Construction management"],
    },
    "Chemical": {
        "about": "Turning raw materials into useful products at industrial scale.",
        "subjects": ["Mass & Heat Transfer", "Reaction Engineering", "Process Control", "Thermodynamics"],
        "exams": ["JEE Main", "JEE Advanced", "GATE (CH)"],
        "careers": ["Process engineer", "Petrochemicals", "Pharma manufacturing", "Food processing"],
    },
    "Biotechnology & Biomedical": {
        "about": "Engineering applied to living systems, medicine and healthcare devices.",
        "subjects": ["Molecular Biology", "Genetic Engineering", "Bioinformatics", "Bioprocess Engineering", "Biomedical Instrumentation"],
        "exams": ["JEE Main", "State CETs", "GATE (BT)", "GAT-B (M.Sc Biotech)"],
        "careers": ["Biotech R&D", "Medical device design", "Bioinformatics analyst", "Biotech startup founder"],
    },
}
ENGINEERING_RESOURCES = [
    ("JEE Main official site (NTA)", "https://jeemain.nta.nic.in"),
    ("JEE Advanced official site", "https://jeeadv.ac.in"),
    ("NPTEL: free IIT course videos", "https://nptel.ac.in"),
    ("MIT OpenCourseWare", "https://ocw.mit.edu"),
    ("Harvard CS50: intro to computer science", "https://cs50.harvard.edu"),
    ("freeCodeCamp: learn to code", "https://www.freecodecamp.org"),
    ("Khan Academy: Maths & Physics", "https://www.khanacademy.org"),
]

OTHER_FIELDS = {
    "🔬 Pure Sciences (B.Sc)": {
        "about": "Physics, Chemistry, Mathematics, Biology, Biotechnology, Microbiology and more. Leads to research and teaching.",
        "subjects": ["Choose a major: Physics / Chemistry / Maths / Life Sciences", "Lab work", "Research methods"],
        "exams": ["CUET-UG", "IISER Aptitude Test", "NEST", "IIT JAM (M.Sc)", "CSIR-NET (research / lecturer)"],
        "resources": [("CUET official site", "https://cuet.nta.nic.in"), ("e-PG Pathshala", "https://epgp.inflibnet.ac.in"), ("SWAYAM", "https://swayam.gov.in")],
        "careers": ["Scientist", "Professor", "Lab analyst", "Data analyst", "Science communicator"],
    },
    "💼 Commerce & Finance": {
        "about": "B.Com, BBA, CA, CS, CMA, economics and banking.",
        "subjects": ["Accounting", "Economics", "Business Law", "Taxation", "Financial Management"],
        "exams": ["CUET-UG", "CA Foundation (ICAI)", "CS (ICSI)", "Banking exams (IBPS, SBI)"],
        "resources": [("ICAI (Chartered Accountancy)", "https://www.icai.org"), ("Khan Academy: Economics", "https://www.khanacademy.org/economics-finance-domain")],
        "careers": ["Chartered accountant", "Banker", "Financial analyst", "Entrepreneur"],
    },
    "⚖️ Law": {
        "about": "5-year integrated LLB after Class 12, or 3-year LLB after graduation.",
        "subjects": ["Constitutional Law", "Criminal Law", "Contract Law", "Corporate Law", "Intellectual Property"],
        "exams": ["CLAT", "AILET", "LSAT India"],
        "resources": [("CLAT (Consortium of NLUs)", "https://consortiumofnlus.ac.in"), ("India Code: all central laws", "https://www.indiacode.nic.in")],
        "careers": ["Lawyer", "Judge", "Corporate counsel", "Patent / IP attorney", "Legal researcher"],
    },
    "🎨 Arts & Humanities": {
        "about": "History, political science, psychology, sociology, languages, journalism and more.",
        "subjects": ["Choose a major", "Research and writing", "Critical thinking"],
        "exams": ["CUET-UG", "University entrance tests", "UGC-NET (lecturer)"],
        "resources": [("National Digital Library of India", "https://ndl.iitkgp.ac.in"), ("SWAYAM", "https://swayam.gov.in")],
        "careers": ["Civil services", "Journalist", "Psychologist", "Teacher", "Policy analyst"],
    },
    "📊 Management (MBA)": {
        "about": "BBA after Class 12, MBA after graduation. Business, leadership and strategy.",
        "subjects": ["Marketing", "Finance", "Human Resources", "Operations", "Strategy"],
        "exams": ["IPMAT (5-year IIM)", "CAT", "XAT", "GMAT (abroad)"],
        "resources": [("CAT official site", "https://iimcat.ac.in"), ("NPTEL management courses", "https://nptel.ac.in")],
        "careers": ["Manager", "Consultant", "Product manager", "Startup founder"],
    },
    "✏️ Design & Architecture": {
        "about": "Product, fashion, communication and interior design, plus B.Arch (5 years).",
        "subjects": ["Drawing & visualisation", "Design thinking", "Materials", "Digital design tools"],
        "exams": ["NID DAT", "NIFT entrance", "UCEED", "NATA / JEE Main Paper 2 (B.Arch)"],
        "resources": [("NID", "https://www.nid.edu"), ("NIFT", "https://www.nift.ac.in")],
        "careers": ["Product / UX designer", "Fashion designer", "Architect", "Animator"],
    },
    "🌾 Agriculture & Veterinary": {
        "about": "B.Sc Agriculture, horticulture, food technology and B.V.Sc (veterinary).",
        "subjects": ["Agronomy", "Soil Science", "Plant Breeding", "Animal Science", "Agri-business"],
        "exams": ["ICAR AIEEA / CUET", "State agriculture CETs", "NEET-UG (B.V.Sc)"],
        "resources": [("ICAR", "https://icar.org.in"), ("SWAYAM agriculture courses", "https://swayam.gov.in")],
        "careers": ["Agricultural scientist", "Veterinarian", "Agri-tech startup", "Food technologist"],
    },
    "🏛️ Civil Services & Government Jobs": {
        "about": "IAS, IPS, IFS and other government careers. Open to graduates of any stream.",
        "subjects": ["Polity", "History", "Geography", "Economy", "Current affairs", "Ethics"],
        "exams": ["UPSC Civil Services", "State PSC", "SSC CGL"],
        "resources": [("UPSC official site", "https://upsc.gov.in"), ("NCERT textbooks (foundation)", "https://ncert.nic.in/textbook.php")],
        "careers": ["IAS / IPS / IFS officer", "State administrative services", "Central government officer"],
    },
}


def show_branch(info):
    st.write(info["about"])
    st.markdown("**Main subjects:** " + " · ".join(info["subjects"]))
    st.markdown("**Entrance exams:** " + " · ".join(info["exams"]))
    st.markdown("**Careers:** " + " · ".join(info["careers"]))
    for name, url in info.get("resources", []):
        st.markdown(f"- [{name}]({url})")


main_tab, other_tab, tools_tab = st.tabs(["🩺 Medical & ⚙️ Engineering", "🌍 All Other Fields", "🧪 Study Tools"])

with main_tab:
    medical_col, engineering_col = st.columns(2, gap="large")

    with medical_col:
        with st.container(border=True):
            st.header("🩺 Medical")
            branch = st.selectbox("Choose a course", list(MEDICAL), key="medical_branch")
            show_branch(MEDICAL[branch])
            st.markdown("**Free resources**")
            for name, url in MEDICAL_RESOURCES:
                st.markdown(f"- [{name}]({url})")

    with engineering_col:
        with st.container(border=True):
            st.header("⚙️ Engineering")
            branch = st.selectbox("Choose a branch", list(ENGINEERING), key="engineering_branch")
            show_branch(ENGINEERING[branch])
            st.markdown("**Free resources**")
            for name, url in ENGINEERING_RESOURCES:
                st.markdown(f"- [{name}]({url})")

with other_tab:
    st.write("Pick any field to see what you study, the exams, free resources and careers.")
    field = st.radio("Field", list(OTHER_FIELDS), horizontal=True, label_visibility="collapsed")
    with st.container(border=True):
        st.subheader(field)
        info = OTHER_FIELDS[field]
        show_branch({k: v for k, v in info.items() if k != "resources"})
        st.markdown("**Free resources**")
        for name, url in info["resources"]:
            st.markdown(f"- [{name}]({url})")

with tools_tab:
    st.write("Practise and build your skills with ORINNCO's student tools.")
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.page_link("student_hub.py", label="🎓 Student Learning Hub")
            st.caption("Science glossary, practice sequences, quiz and lab calculators.")
    with c2:
        with st.container(border=True):
            st.page_link("idea_submission.py", label="💡 Submit Your Idea")
            st.caption("Share a research idea or startup plan with ORINNCO.")
    st.info("Tip: exam dates and rules change every year. Always confirm on the official exam website.")
