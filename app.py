
import streamlit as st
from core.database import initialize_database, upgrade_database
import requests

from config.settings import (
    APP_NAME,
    BRAND_NAME,
    APP_TAGLINE,
    APP_VERSION,
    SCIENTIFIC_FIELDS
)

from core.paper_manager import (
    save_paper,
    get_saved_papers,
    search_saved_papers
)

from services.providers.literature_engine import search_literature
from services.classifier import classify_research
from services.ai_agent import generate_answer

from services.biological_databases import (
    search_uniprot,
    search_ncbi_gene,
    search_ncbi_taxonomy
)

from modules.field_content import FIELD_CONTENT


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title=APP_NAME,
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)




@st.cache_resource
def initialize_app_database():
    initialize_database()
    upgrade_database()

initialize_app_database()
# ==================================================
# ORINNCO DESIGN SYSTEM
# ==================================================

st.markdown("""
<style>

.stApp {
    background:
        radial-gradient(circle at 10% 10%, #182b55 0%, transparent 35%),
        radial-gradient(circle at 90% 20%, #302052 0%, transparent 35%),
        linear-gradient(135deg, #080d20, #101a35, #17102e);
    color: #f4f6ff;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0b142b, #15132d);
    border-right: 1px solid #293b65;
}

h1, h2, h3 {
    color: #8ddcff !important;
}

p, label, li {
    color: #e2e8ff;
}

div.stButton > button {
    background: linear-gradient(90deg, #1769aa, #7045b5);
    color: white;
    border: 1px solid #5269a6;
    border-radius: 10px;
    padding: 9px 18px;
    transition: 0.2s;
}

div.stButton > button:hover {
    background: linear-gradient(90deg, #278edb, #9663e8);
    color: white;
    border-color: #9acbff;
}

.research-card {
    background: linear-gradient(135deg, #172747, #241c43);
    border: 1px solid #394e7b;
    border-radius: 14px;
    padding: 18px;
    margin-bottom: 14px;
}

.small-note {
    color: #a9b9dd;
    font-size: 13px;
}

.brand-panel {
    background: linear-gradient(120deg, #152b53, #322052);
    border: 1px solid #5269a6;
    border-radius: 18px;
    padding: 26px;
    margin-bottom: 22px;
}

.brand-name {
    color: #ffffff;
    font-size: 36px;
    font-weight: 800;
    letter-spacing: 4px;
}

.brand-tagline {
    color: #a9c9ff;
    font-size: 14px;
    letter-spacing: 2px;
}

div[data-testid="stMetric"] {
    background: #172747;
    border: 1px solid #394e7b;
    padding: 16px;
    border-radius: 12px;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# SESSION STATE
# ==================================================

if "ai_history" not in st.session_state:
    st.session_state.ai_history = []

if "papers" not in st.session_state:
    st.session_state.papers = []

if "biological_records" not in st.session_state:
    st.session_state.biological_records = []

if "biological_database" not in st.session_state:
    st.session_state.biological_database = ""


# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.markdown(
    f"""
    <div style="padding:10px 0;">
        <div style="
            font-size:27px;
            font-weight:900;
            letter-spacing:3px;
            color:#ffffff;">
            {BRAND_NAME}
        </div>
        <div style="
            color:#9fc8ff;
            font-size:12px;
            margin-top:5px;">
            SCIENCE • TECHNOLOGY • DISCOVERY
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.caption("Multidisciplinary Research Ecosystem")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Dashboard",
        "Literature Search",
        "Research Library",
        "Scientific Fields",
        "Scientific Explorer",
        "Biological Database Explorer",
        "AI Research Assistant"
    ]
)

st.sidebar.markdown("---")
st.sidebar.markdown("**FOUNDER**")
st.sidebar.markdown("Aman Shah")
st.sidebar.caption(f"Version {APP_VERSION} | Research Platform")

st.sidebar.markdown("---")
st.sidebar.caption("Research Beyond Boundaries.")


# ==================================================
# MAIN HEADER
# ==================================================

st.markdown(
    f"""
    <div style="margin-bottom:20px;">
        <div style="
            color:#9fc8ff;
            font-size:12px;
            letter-spacing:3px;">
            SCIENTIFIC INTELLIGENCE PLATFORM
        </div>
        <h1 style="
            font-size:34px;
            letter-spacing:2px;
            margin-bottom:0;">
            {APP_NAME}
        </h1>
        <p style="color:#a9b9dd;">
            {APP_TAGLINE}
        </p>
    </div>
    """,
    unsafe_allow_html=True
)


# ==================================================
# 1. DASHBOARD
# ==================================================

if page == "Dashboard":

    papers = get_saved_papers() or []

    st.header("Your Research Workspace")
    st.caption("A central workspace for scientific discovery, analysis and knowledge management.")

    metric1, metric2, metric3, metric4 = st.columns(4)
    metric1.metric("Scientific Fields", len(SCIENTIFIC_FIELDS))
    metric2.metric("Saved Papers", len(papers))
    metric3.metric("Research Tools", 6)
    metric4.metric("Data Sources", 5)

    st.markdown("---")
    st.subheader("Quick Research Access")
    st.caption("Choose a workspace from the navigation panel on the left.")

    quick = st.columns(4)
    quick_items = [
        ("Literature Search", "Find scientific publications", "📚"),
        ("Research Library", "Review your saved papers", "🗂️"),
        ("Scientific Fields", "Explore research disciplines", "🧬"),
        ("Biological Database Explorer", "Search genes and organisms", "🔎"),
    ]
    for column, item in zip(quick, quick_items):
        with column:
            st.markdown(
                f"<div class='research-card'><h3>{item[2]} {item[0]}</h3>"
                f"<p class='small-note'>{item[1]}</p></div>",
                unsafe_allow_html=True
            )

    st.markdown("---")
    left, right = st.columns([1.35, 1])

    with left:
        st.subheader("Recent Research")
        if papers:
            for paper in papers[:5]:
                title = paper.get("title", "Untitled research paper")
                authors = paper.get("authors", "Authors unavailable")
                journal = paper.get("journal", "Journal unavailable")
                year = paper.get("year", "Year unavailable")
                with st.container(border=True):
                    st.markdown(f"**{title}**")
                    st.caption(f"{authors} · {journal} · {year}")
                    if paper.get("url"):
                        st.markdown(f"[Open original paper]({paper['url']})")
        else:
            st.info("Your research library is empty. Search scientific literature and save papers to see them here.")

    with right:
        st.subheader("Scientific Database Hub")
        sources = [
            ("Europe PMC", "Literature and life-science publications"),
            ("PubMed", "Biomedical and life-science literature"),
            ("UniProt", "Protein sequences and functional information"),
            ("NCBI Gene", "Gene records and annotations"),
            ("NCBI Taxonomy", "Organism classification records"),
        ]
        for name, description in sources:
            st.markdown(f"**{name}**")
            st.caption(description)

        st.markdown("---")
        st.subheader("Research Activity")
        st.metric("Papers in your library", len(papers))
        st.caption("Activity figures are based on records currently saved in your local research database.")

    st.markdown("---")
    st.subheader("Explore Research Domains")
    domain_columns = st.columns(4)
    for index, field in enumerate(SCIENTIFIC_FIELDS):
        with domain_columns[index % 4]:
            st.markdown(
                f"<div class='research-card'><h4>{field}</h4>"
                "<p class='small-note'>Explore scientific knowledge and related topics.</p></div>",
                unsafe_allow_html=True
            )

    st.markdown("---")
    st.subheader("Suggested Research Workflow")
    workflow = [
        "Search scientific literature using Europe PMC and PubMed.",
        "Explore proteins, genes and organisms in biological databases.",
        "Save useful publications to your Research Library.",
        "Explore scientific fields and specialist research tools.",
        "Use the AI Research Assistant to help investigate scientific questions."
    ]
    for number, step in enumerate(workflow, 1):
        st.write(f"**{number}.** {step}")

    st.info("ORINNCO Research is a free-first multidisciplinary scientific research platform.")


# ==================================================
# 2. LITERATURE SEARCH
# ==================================================

elif page == "Literature Search":

    st.header("📚 Scientific Literature Search")

    query = st.text_input(
        "Enter a research topic or scientific keyword",
        placeholder="Example: cellulase production from agricultural waste"
    )

    col1, col2 = st.columns(2)

    with col1:
        source = st.selectbox(
            "Select database",
            ["Europe PMC", "PubMed", "Both"]
        )

    with col2:
        page_size = st.selectbox(
            "Number of results",
            [5, 10, 20, 50]
        )

    st.session_state.setdefault("papers", [])
    st.session_state.setdefault("provider_status", {})
    st.session_state.setdefault("literature_total", 0)

    if st.button("🔍 Search Scientific Literature"):

        if not query.strip():
            st.warning("Please enter a research topic.")

        else:
            with st.spinner("Searching scientific databases..."):
                try:
                    search_result = search_literature(
                        query=query,
                        limit=page_size,
                        source=source
                    )

                    st.session_state.papers = search_result["papers"]
                    st.session_state.provider_status = search_result["provider_status"]
                    st.session_state.literature_total = search_result["total_results"]

                except Exception as error:
                    st.error(f"Literature search failed: {error}")
                    st.session_state.papers = []
                    st.session_state.provider_status = {}
                    st.session_state.literature_total = 0

    for provider, status in st.session_state.provider_status.items():
        st.caption(f"{provider}: {status}")

    results = st.session_state.papers

    if results:
        st.success(f"Found {len(results)} research papers.")

        for index, paper in enumerate(results):

            with st.container(border=True):
                st.subheader(paper.get("title", "Untitled"))

                st.caption(
                    f"{paper.get('authors', 'Unknown')} | "
                    f"{paper.get('journal', 'Unknown')} | "
                    f"{paper.get('year', 'Year unavailable')}"
                )

                st.write(
                    paper.get("abstract", "") or "Abstract unavailable"
                )

                classification = classify_research(
                    title=paper.get("title", ""),
                    abstract=paper.get("abstract", "")
                )

                st.write(
                    "Research Field:",
                    classification["primary_field"]
                )

                if paper.get("url"):
                    st.markdown(
                        f"[Open Original Research Paper]({paper['url']})"
                    )

                if st.button("💾 Save Paper", key=f"save_{index}"):
                    try:
                        saved = save_paper(paper)

                        if saved:
                            st.success("Paper saved successfully!")
                        else:
                            st.info("This paper is already in your Research Library.")

                    except Exception as error:
                        st.error(f"Could not save paper: {error}")

    else:
        st.info("Search for a scientific topic to view research papers.")


# ==================================================
# 3. RESEARCH LIBRARY
# ==================================================

elif page == "Research Library":

    st.header("📖 Research Library")

    keyword = st.text_input(
        "Search your saved research",
        placeholder="Search by title, author or keyword"
    )

    if keyword.strip():
        papers = search_saved_papers(keyword)
    else:
        papers = get_saved_papers()

    st.write(f"Saved papers: {len(papers)}")

    if not papers:
        st.info(
            "Your research library is empty. "
            "Save papers from Literature Search."
        )

    for paper in papers:

        with st.container(border=True):

            st.subheader(
                paper.get("title", "Untitled")
            )

            st.caption(
                f"{paper.get('journal', 'Unknown')} | "
                f"{paper.get('publication_year', 'Unknown year')}"
            )

            st.write(
                "Research Field:",
                paper.get("research_field", "Unclassified")
            )

            with st.expander("Read Abstract"):
                st.write(
                    paper.get("abstract", "No abstract available")
                )

            if paper.get("url"):
                st.markdown(
                    f"[Open Paper]({paper['url']})"
                )


# ==================================================
# 4. SCIENTIFIC FIELDS
# ==================================================

elif page == "Scientific Fields":

    st.header("🧪 Scientific Knowledge Explorer")

    selected_field = st.selectbox(
        "Choose a scientific discipline",
        list(SCIENTIFIC_FIELDS.keys())
    )

    topics = SCIENTIFIC_FIELDS[selected_field]

    selected_topic = st.selectbox(
        "Choose a topic",
        topics
    )

    st.markdown("---")
    st.subheader(f"🧬 {selected_topic}")

    field_data = FIELD_CONTENT.get(selected_field, {})
    topic_data = field_data.get(selected_topic, {})

    if topic_data:

        st.write(
            topic_data.get(
                "description",
                "Detailed scientific content is being developed."
            )
        )

        mechanisms = topic_data.get("mechanism", [])

        if mechanisms:
            st.subheader("⚙️ Mechanism")
            for step in mechanisms:
                st.write(f"• {step}")

        examples = topic_data.get("examples", [])

        if examples:
            st.subheader("Examples")
            for example in examples:
                st.write(f"• {example}")

        applications = topic_data.get("applications", [])

        if applications:
            st.subheader("Applications")
            for application in applications:
                st.write(f"• {application}")

    else:
        st.info(
            "Detailed content for this topic "
            "will be added in upcoming development phases."
        )


# ==================================================
# 5. SCIENTIFIC EXPLORER
# ==================================================

elif page == "Scientific Explorer":

    st.header("🔎 Scientific Explorer")

    st.write(
        "Classify a scientific research topic "
        "into relevant life-science disciplines."
    )

    title = st.text_input("Research Title")

    abstract = st.text_area(
        "Research Abstract",
        height=180
    )

    keywords = st.text_input("Keywords")

    if st.button("Analyse Research Topic"):

        if not title and not abstract and not keywords:

            st.warning("Enter some research information.")

        else:

            result = classify_research(
                title=title,
                abstract=abstract,
                keywords=keywords
            )

            st.success(
                f"Primary Field: {result['primary_field']}"
            )

            st.write("Confidence:", result["confidence"])
            st.write("Related Fields:")
            st.write(result["related_fields"])

            st.write("Field Scores:")
            st.json(result["scores"])

            st.caption(
                "This is a keyword-based classification system, "
                "not a trained machine-learning model."
            )


# ==================================================
# 6. BIOLOGICAL DATABASE EXPLORER
# ==================================================

elif page == "Biological Database Explorer":

    st.header("🧬 Biological Database Explorer")

    st.write(
        "Explore real biological records from "
        "UniProt and NCBI public databases."
    )

    database = st.selectbox(
        "Select biological database",
        [
            "Protein Explorer - UniProt",
            "Gene Explorer - NCBI",
            "Organism Explorer - NCBI Taxonomy"
        ]
    )

    st.markdown("---")

    if database == "Protein Explorer - UniProt":

        st.subheader("🧫 Protein Explorer")

        st.caption(
            "Search protein records, accession IDs, "
            "organisms and gene names."
        )

        query = st.text_input(
            "Protein search",
            placeholder="Example: cellulase",
            key="protein_search"
        )

    elif database == "Gene Explorer - NCBI":

        st.subheader("🧬 Gene Explorer")

        st.caption("Search gene records from NCBI Gene.")

        query = st.text_input(
            "Gene search",
            placeholder="Example: cellulase",
            key="gene_search"
        )

    else:

        st.subheader("🦠 Organism Explorer")

        st.caption(
            "Search scientific organisms using NCBI Taxonomy."
        )

        query = st.text_input(
            "Organism search",
            placeholder="Example: Trichoderma reesei",
            key="organism_search"
        )

    limit = st.selectbox(
        "Maximum records",
        [5, 10, 20, 50]
    )

    if st.button("🔍 Search Biological Database"):

        if not query.strip():

            st.warning("Please enter a search term.")

        else:

            try:

                with st.spinner(
                    "Retrieving live biological records..."
                ):

                    if database == "Protein Explorer - UniProt":
                        records = search_uniprot(query, limit)

                    elif database == "Gene Explorer - NCBI":
                        records = search_ncbi_gene(query, limit)

                    else:
                        records = search_ncbi_taxonomy(query, limit)

                st.session_state.biological_records = records
                st.session_state.biological_database = database

            except requests.RequestException as error:

                st.error(f"Database connection error: {error}")

            except Exception as error:

                st.error(f"An unexpected error occurred: {error}")

    records = st.session_state.biological_records

    active_database = st.session_state.biological_database

    if active_database == database and records:

        st.success(
            f"Retrieved {len(records)} biological records."
        )

        for record in records:

            with st.container(border=True):

                if database == "Protein Explorer - UniProt":

                    st.markdown(
                        f"### 🧫 {record['protein_name']}"
                    )

                    st.write("**Accession:**", record["accession"])
                    st.write("**Gene:**", record["gene"])
                    st.write("**Organism:**", record["organism"])
                    st.write("**Sequence length:**", record["length"])

                elif database == "Gene Explorer - NCBI":

                    st.markdown(
                        f"### 🧬 {record['name']}"
                    )

                    st.write("**Gene ID:**", record["gene_id"])
                    st.write("**Description:**", record["description"])
                    st.write("**Organism:**", record["organism"])

                else:

                    st.markdown(
                        f"### 🦠 {record['scientific_name']}"
                    )

                    st.write("**Taxonomy ID:**", record["tax_id"])
                    st.write("**Rank:**", record["rank"])
                    st.write("**Division:**", record["division"])

                st.caption(f"Source: {record['source']}")

                st.markdown(
                    f"[Open Original Database Record]({record['url']})"
                )

    elif active_database == database and not records:

        st.info("No records found. Try another search term.")

    st.markdown("---")

    st.caption(
        "Data is retrieved live from public scientific databases. "
        "Always verify individual records using their original source."
    )


# ==================================================
# 7. AI RESEARCH ASSISTANT
# ==================================================

elif page == "AI Research Assistant":

    st.header("🤖 AI Research Assistant")

    st.write(
        "Ask scientific questions and explore concepts "
        "using your locally running Qwen model."
    )

    st.info(
        "This assistant uses a local Ollama model. "
        "Unless research evidence is supplied, answers are "
        "general AI-generated explanations, not verified literature reviews."
    )

    question = st.text_area(
        "Ask your scientific question",
        placeholder=(
            "Example: Explain the mechanism of cellulase "
            "production by Trichoderma reesei."
        ),
        height=120
    )

    if st.button("🧠 Generate Scientific Answer"):

        if not question.strip():

            st.warning("Please enter a question.")

        else:

            with st.spinner(
                "AI is preparing your scientific answer..."
            ):

                try:
                    answer = generate_answer(question)

                    st.session_state.ai_history.append({
                        "question": question,
                        "answer": answer
                    })

                except Exception as error:
                    st.error(f"AI assistant error: {error}")

    if st.session_state.ai_history:

        st.markdown("---")
        st.subheader("Scientific Discussion")

        for item in reversed(st.session_state.ai_history):

            with st.container(border=True):

                st.markdown("**Your Question**")
                st.write(item["question"])

                st.markdown("**AI Research Assistant**")
                st.markdown(item["answer"])

        if st.button("Clear Conversation"):

            st.session_state.ai_history = []
            st.rerun()


# ==================================================
# FOOTER
# ==================================================

st.markdown("---")

st.markdown(
    """
    <div style="
        text-align:center;
        color:#9eafd4;
        padding:15px;">
        <strong style="color:#b8caff;letter-spacing:3px;">
            ORINNCO
        </strong>
        <br>
        Research Beyond Boundaries.
        <br>
        <small>Scientific Technology • Discovery • Innovation</small>
    </div>
    """,
    unsafe_allow_html=True
)
