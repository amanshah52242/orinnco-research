import streamlit as st
import pandas as pd
from fpdf import FPDF

from core.auth import get_authenticated_supabase_client


def build_project_pdf(project, notes):
    """Create a compact, downloadable PDF report for one research project."""
    def safe(value):
        return str(value or "").encode("latin-1", "replace").decode("latin-1")

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()
    pdf.set_title(safe(project.get("project_name", "Research Project")))
    pdf.set_font("Arial", "B", 18)
    pdf.multi_cell(0, 10, safe("ORINNCO Research Report"))
    pdf.ln(2)
    pdf.set_font("Arial", "B", 13)
    pdf.multi_cell(0, 8, safe(project.get("project_name", "Untitled project")))
    pdf.set_font("Arial", "", 10)
    pdf.multi_cell(0, 6, safe("Research field: " + str(project.get("research_field") or "Not specified")))
    pdf.multi_cell(0, 6, safe("Status: " + str(project.get("status") or "Active")))
    pdf.multi_cell(0, 6, safe("Created: " + str(project.get("created_at") or "Not available")))
    pdf.ln(3)
    pdf.set_font("Arial", "B", 11)
    pdf.multi_cell(0, 7, "Project description")
    pdf.set_font("Arial", "", 10)
    pdf.multi_cell(0, 6, safe(project.get("description") or "No description provided."))
    pdf.ln(3)
    pdf.set_font("Arial", "B", 11)
    pdf.multi_cell(0, 7, safe("Research notes (" + str(len(notes)) + ")"))
    for index, note in enumerate(notes, 1):
        pdf.ln(2)
        pdf.set_font("Arial", "B", 10)
        pdf.multi_cell(0, 6, safe(str(index) + ". " + str(note.get("title") or "Untitled note")))
        pdf.set_font("Arial", "", 9)
        pdf.multi_cell(0, 5, safe(note.get("content") or ""))
        pdf.set_font("Arial", "I", 8)
        pdf.multi_cell(0, 5, safe("Saved: " + str(note.get("created_at") or "Unknown")))
    pdf.ln(5)
    pdf.set_font("Arial", "I", 8)
    pdf.multi_cell(0, 5, "Generated with ORINNCO Research. Verify scientific findings against original sources.")
    return bytes(pdf.output())



def get_user_context():
    client = get_authenticated_supabase_client()
    user = st.session_state.get("sb_user")

    if not user or not user.get("id"):
        raise RuntimeError("Please sign in again.")

    return client, user["id"]


def get_projects():
    client, user_id = get_user_context()
    response = (
        client.table("research_projects")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


def create_project(name, field, description):
    client, user_id = get_user_context()
    client.table("research_projects").insert({
        "user_id": user_id,
        "project_name": name,
        "research_field": field,
        "description": description,
        "status": "Active"
    }).execute()


def update_status(project_id, status):
    client, user_id = get_user_context()
    client.table("research_projects").update({
        "status": status
    }).eq("id", project_id).eq("user_id", user_id).execute()


def add_note(project_id, title, content):
    client, user_id = get_user_context()
    client.table("research_notes").insert({
        "user_id": user_id,
        "project_id": project_id,
        "title": title,
        "content": content
    }).execute()


def get_notes(project_id):
    client, user_id = get_user_context()
    response = (
        client.table("research_notes")
        .select("*")
        .eq("project_id", project_id)
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .execute()
    )
    return response.data or []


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

from core.billing import require_researcher  # noqa: E402
require_researcher("Research Project Workspace")
st.caption("Your personal scientific research management centre.")

try:
    projects = get_projects()
except Exception:
    st.error("Could not load your research projects. Please check your connection and sign in again.")
    st.stop()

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
                try:
                    create_project(
                        project_name.strip(),
                        research_field,
                        description.strip()
                    )
                    st.success("Research project created!")
                    st.rerun()
                except Exception:
                    st.error("Project could not be created. Please try again.")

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
            try:
                update_status(selected_id, new_status)
                st.success("Project status updated!")
                st.rerun()
            except Exception:
                st.error("Project status could not be updated.")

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
                    try:
                        add_note(
                            selected_id,
                            note_title.strip(),
                            note_content.strip()
                        )
                        st.success("Research note saved!")
                        st.rerun()
                    except Exception:
                        st.error("Research note could not be saved.")

        try:
            notes = get_notes(selected_id)
        except Exception:
            st.error("Could not load research notes.")
            notes = []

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

            try:
                report_pdf = build_project_pdf(project, notes)
                st.download_button(
                    "📄 Download Research Report (PDF)",
                    data=report_pdf,
                    file_name=f"orinnco_project_{selected_id}_report.pdf",
                    mime="application/pdf",
                    key=f"project_pdf_{selected_id}"
                )
            except Exception:
                st.info("PDF report is temporarily unavailable. You can still export your notes as CSV.")
        else:
            st.info("No notes saved for this project yet.")

st.divider()
st.caption("ORINNCO Research | Personal Research Workspace")
