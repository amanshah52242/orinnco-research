
import streamlit as st
import pandas as pd

from core.database import get_connection, initialize_database

st.set_page_config(
    page_title="Research Project Workspace",
    page_icon="📁",
    layout="wide"
)

initialize_database()


def get_projects():
    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT * FROM research_projects
            ORDER BY created_at DESC
        """).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


def create_project(name, field, description):
    connection = get_connection()
    try:
        connection.execute("""
            INSERT INTO research_projects
            (project_name, research_field, description)
            VALUES (?, ?, ?)
        """, (name, field, description))
        connection.commit()
    finally:
        connection.close()


def update_status(project_id, status):
    connection = get_connection()
    try:
        connection.execute("""
            UPDATE research_projects
            SET status = ?
            WHERE id = ?
        """, (status, project_id))
        connection.commit()
    finally:
        connection.close()


def add_note(project_id, title, content):
    connection = get_connection()
    try:
        connection.execute("""
            INSERT INTO research_notes
            (project_id, title, content)
            VALUES (?, ?, ?)
        """, (project_id, title, content))
        connection.commit()
    finally:
        connection.close()


def get_notes(project_id):
    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT * FROM research_notes
            WHERE project_id = ?
            ORDER BY created_at DESC
        """, (project_id,)).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()


st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0b1024, #17183b, #241747);
}
[data-testid="stMetric"] {
    background: rgba(85, 105, 190, 0.15);
    padding: 15px;
    border-radius: 12px;
    border: 1px solid rgba(120, 140, 255, 0.3);
}
</style>
""", unsafe_allow_html=True)

st.title("📁 Research Project Workspace")
st.caption("Your personal scientific research management centre.")

projects = get_projects()

total = len(projects)
active = sum(p["status"] == "Active" for p in projects)
completed = sum(p["status"] == "Completed" for p in projects)

col1, col2, col3 = st.columns(3)
col1.metric("Total Projects", total)
col2.metric("Active Projects", active)
col3.metric("Completed Projects", completed)

st.divider()

create_tab, workspace_tab = st.tabs([
    "➕ Create Project",
    "📚 My Research Projects"
])

with create_tab:
    st.subheader("Create a New Research Project")

    with st.form("create_project_form"):
        project_name = st.text_input(
            "Project Name",
            placeholder="Example: Cellulase Production from Agricultural Waste"
        )

        research_field = st.selectbox(
            "Research Field",
            [
                "Biochemistry",
                "Microbiology",
                "Biotechnology",
                "Molecular Biology",
                "Bioinformatics",
                "Cell Biology",
                "Immunology",
                "Neuroscience",
                "Multidisciplinary"
            ]
        )

        description = st.text_area(
            "Project Description",
            placeholder="Write your research objective and project details..."
        )

        submitted = st.form_submit_button(
            "Create Research Project",
            type="primary"
        )

        if submitted:
            if not project_name.strip():
                st.error("Please enter a project name.")
            else:
                create_project(
                    project_name.strip(),
                    research_field,
                    description.strip()
                )
                st.success("Research project created!")
                st.rerun()

with workspace_tab:
    st.subheader("Your Research Projects")

    if not projects:
        st.info("No projects yet. Create your first research project.")
    else:
        selected_id = st.selectbox(
            "Select a project",
            [p["id"] for p in projects],
            format_func=lambda project_id: next(
                p["project_name"]
                for p in projects if p["id"] == project_id
            )
        )

        project = next(
            p for p in projects if p["id"] == selected_id
        )

        st.markdown(f"### 🔬 {project['project_name']}")
        st.write("**Research Field:**", project["research_field"])
        st.write("**Description:**", project["description"] or "Not provided")

        status_options = ["Active", "On Hold", "Completed"]

        current_status = (
            project["status"]
            if project["status"] in status_options
            else "Active"
        )

        new_status = st.selectbox(
            "Project Status",
            status_options,
            index=status_options.index(current_status)
        )

        if st.button("Update Project Status"):
            update_status(selected_id, new_status)
            st.success("Project status updated!")
            st.rerun()

        st.divider()
        st.subheader("📝 Research Notes")

        with st.form("add_research_note"):
            note_title = st.text_input(
                "Note Title",
                placeholder="Example: Experimental observation"
            )

            note_content = st.text_area(
                "Research Note",
                height=160,
                placeholder="Record observations, results, methods or ideas..."
            )

            save_note = st.form_submit_button(
                "Save Research Note",
                type="primary"
            )

            if save_note:
                if not note_title.strip() or not note_content.strip():
                    st.error("Please enter both note title and content.")
                else:
                    add_note(
                        selected_id,
                        note_title.strip(),
                        note_content.strip()
                    )
                    st.success("Research note saved!")
                    st.rerun()

        notes = get_notes(selected_id)

        st.markdown(f"**Saved notes: {len(notes)}**")

        if notes:
            for note in notes:
                with st.expander(note["title"]):
                    st.write(note["content"])
                    st.caption(f"Created: {note['created_at']}")

            export_data = pd.DataFrame(notes)

            st.download_button(
                "⬇️ Export Project Notes (CSV)",
                data=export_data.to_csv(index=False).encode("utf-8"),
                file_name=f"project_{selected_id}_notes.csv",
                mime="text/csv"
            )
        else:
            st.info("No notes saved for this project yet.")

st.divider()
st.caption("BioResearch AI | Personal Research Workspace")
