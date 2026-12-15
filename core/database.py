
import sqlite3
from config.settings import DATABASE_PATH


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS research_papers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            authors TEXT,
            journal TEXT,
            publication_year INTEGER,
            doi TEXT UNIQUE,
            abstract TEXT,
            source TEXT,
            url TEXT,
            saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS organisms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scientific_name TEXT NOT NULL,
            organism_type TEXT,
            taxonomy TEXT,
            description TEXT,
            source TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS biological_entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_name TEXT NOT NULL,
            entity_type TEXT,
            accession_id TEXT,
            description TEXT,
            source TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS research_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name TEXT NOT NULL,
            research_field TEXT,
            description TEXT,
            status TEXT DEFAULT 'Active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS research_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER,
            title TEXT,
            content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES research_projects(id)
        )
    """)

    connection.commit()
    connection.close()


def upgrade_database():
    connection = get_connection()
    cursor = connection.cursor()

    columns = [
        row["name"]
        for row in cursor.execute(
            "PRAGMA table_info(research_papers)"
        ).fetchall()
    ]

    if "research_field" not in columns:
        cursor.execute(
            "ALTER TABLE research_papers ADD COLUMN research_field TEXT"
        )

    if "keywords" not in columns:
        cursor.execute(
            "ALTER TABLE research_papers ADD COLUMN keywords TEXT"
        )

    connection.commit()
    connection.close()


if __name__ == "__main__":
    initialize_database()
    upgrade_database()
    print("BioResearch AI database ready!")
