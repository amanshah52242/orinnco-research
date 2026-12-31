"""One list of every ORINNCO tool. The Dashboard tool grid and the header menu both read it,
so a new tool only needs one line here.

target:
    ("section", "<name>")  -> a section of the Dashboard page (home.py)
    ("page", "<file.py>")  -> its own page
    ("action", "<name>")   -> a popup (handled in core/topbar.py)
"""
import importlib.util
from pathlib import Path

# (group title, group caption, [ (key, icon, name, what it does, target, premium) ])
# premium: False = free, True = Student plan (labs), "research" = Free + Researcher (not Student), "researcher" = Researcher / College Student
TOOL_GROUPS = [
    ("Research", "Find papers, keep a library and manage your projects.", [
        ("literature", "📚", "Literature Search", "Search Europe PMC and PubMed and save papers.",
         ("section", "Literature Search"), "research"),
        ("library", "🗂️", "Research Library", "All the papers you saved, with search.",
         ("section", "Research Library"), "research"),
        ("projects", "📁", "Research Project Workspace", "Create projects and keep research notes.",
         ("page", "app_pages/Research_Project_Workspace.py"), "researcher"),
        ("fields", "🧬", "Scientific Fields", "Topics and methods of every research discipline.",
         ("section", "Scientific Fields"), "research"),
        ("explorer", "🔭", "Scientific Explorer", "Explore scientific topics and concepts.",
         ("section", "Scientific Explorer"), "research"),
        ("databases", "🔎", "Biological Database Explorer", "Search UniProt, NCBI Gene and NCBI Taxonomy.",
         ("section", "Biological Database Explorer"), "researcher"),
    ]),
    ("Bioinformatics", "Analyse DNA, RNA and proteins online.", [
        ("dna", "🧬", "DNA & RNA Analyzer", "GC content, reverse complement, transcription and reading frames.",
         ("page", "app_pages/DNA_RNA_Analyzer.py"), "research"),
        ("blast", "🎯", "BLAST Explorer", "Find similar sequences with NCBI BLAST and save hits.",
         ("page", "app_pages/BLAST_Explorer.py"), "researcher"),
        ("protseq", "🧪", "Protein Sequence Explorer", "Fetch and study protein sequences.",
         ("page", "app_pages/Protein_Sequence_Explorer.py"), "research"),
        ("amino", "🔤", "Amino Acid Explorer", "Amino acid composition of any protein.",
         ("page", "app_pages/Amino_Acid_Explorer.py"), "research"),
        ("prot3d", "🧊", "Protein 3D Structure", "Rotate and inspect 3D protein structures.",
         ("page", "app_pages/Protein_3D_Structure_Explorer.py"), "researcher"),
        ("protstruct", "🔬", "Protein Structure Analysis", "Chains, residues and structure details.",
         ("page", "app_pages/Protein_Structure_Analysis.py"), "researcher"),
        ("active", "⚗️", "Active Site Explorer", "Catalytic residues and binding sites.",
         ("page", "app_pages/Active_Site_Explorer.py"), "researcher"),
    ]),
    ("Learning", "Learn, practise and share your ideas.", [
        ("lab3d", "🔬", "3D Virtual Lab & Education Hub", "Lab machines in 3D with a tutor, for every field.",
         ("page", "education_hub.py"), True),
        ("bodylens", "🦴", "Body Lens", "Every bone and organ in 3D, live heart and hormones, and a camera that shows the skeleton.",
         ("action", "bodylens"), False),
        ("practice", "📲", "ORINNCO Phone App", "Premium: daily challenge, flashcards, 3D practicals and calculators on your phone, also without internet.",
         ("action", "practice"), False),
        ("student", "🎓", "Student Learning Hub", "Glossary, practice sequences, quizzes and calculators.",
         ("page", "student_hub.py"), False),
        ("idea", "💡", "Submit Your Idea", "Send your research or startup idea to ORINNCO.",
         ("page", "idea_submission.py"), False),
        ("howto", "🎬", "How to use ORINNCO", "Short guides for every tool, in English and Hindi.",
         ("action", "tutorials"), False),
    ]),
]

# Premium features shown in the header menu
PREMIUM_FEATURES = [
    ("🔬", "3D Virtual Lab", "Every 3D lab machine with the guided tutor", ("page", "education_hub.py")),
    ("🎓", "Certificates", "Completion certificates (PDF) with a verify ID", ("page", "pricing.py")),
    ("🤖", "AI Research Assistant", "Ask research questions from any page", ("action", "ai")),
    ("🏫", "For colleges", "Institutional Partnership: you choose the duration", ("page", "institutional.py")),
]


LAB_TOOLS_PAGE = "lab_tools.py"


def lab_tools_available():
    """True when the Laboratory Tools page (lab_tools.py + core/lab_tools.py) is in the app."""
    try:
        return Path(LAB_TOOLS_PAGE).exists() and importlib.util.find_spec("core.lab_tools") is not None
    except Exception:
        return False


def all_tools():
    return [tool for _, _, tools in TOOL_GROUPS for tool in tools]


def tool_count():
    return sum(t[0] != "practice" for t in all_tools())   # a quiz is not a research tool
