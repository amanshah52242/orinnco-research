from pathlib import Path

p = Path("app.py")
if not p.exists():
    raise SystemExit("ERROR: app.py not found. Put this file in the BioResearch-AI project folder.")

s = p.read_text(encoding="utf-8")
start = s.find('if page == "Dashboard":')
end = s.find("# 2. LITERATURE SEARCH", start)

if start < 0 or end < 0 or end <= start:
    raise SystemExit("ERROR: Dashboard/Literature Search markers were not found. No changes made.")

backup = Path("app.py.before_dashboard_upgrade.bak")
if not backup.exists():
    backup.write_text(s, encoding="utf-8")

new = '''if page == "Dashboard":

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
'''

s = s[:start] + new + s[end:]
p.write_text(s, encoding="utf-8")
print("SUCCESS: Dashboard upgraded. Existing app.py backup preserved.")
