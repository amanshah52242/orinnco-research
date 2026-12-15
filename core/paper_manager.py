
from core.database import get_connection
from services.classifier import classify_research


def save_paper(paper):
    classification = classify_research(
        title=paper.get("title", ""),
        abstract=paper.get("abstract", ""),
        keywords=paper.get("keywords", "")
    )

    research_field = classification["primary_field"]

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT OR IGNORE INTO research_papers
            (
                title,
                authors,
                journal,
                publication_year,
                doi,
                abstract,
                source,
                url,
                research_field,
                keywords
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            paper.get("title"),
            paper.get("authors"),
            paper.get("journal"),
            paper.get("year"),
            paper.get("doi"),
            paper.get("abstract"),
            paper.get("source"),
            paper.get("url"),
            research_field,
            paper.get("keywords", "")
        ))

        connection.commit()
        return cursor.rowcount > 0

    finally:
        connection.close()


def get_saved_papers():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT *
            FROM research_papers
            ORDER BY saved_at DESC
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def search_saved_papers(keyword):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        search_term = f"%{keyword}%"

        cursor.execute("""
            SELECT *
            FROM research_papers
            WHERE title LIKE ?
               OR authors LIKE ?
               OR abstract LIKE ?
               OR research_field LIKE ?
               OR keywords LIKE ?
            ORDER BY saved_at DESC
        """, (
            search_term,
            search_term,
            search_term,
            search_term,
            search_term
        ))

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()
