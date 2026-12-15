
from core.database import get_connection


def initialize_blast_database():
    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS blast_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT,
                program TEXT,
                database_name TEXT,
                query_length INTEGER,
                title TEXT,
                accession TEXT,
                identity REAL,
                query_coverage REAL,
                evalue TEXT,
                bit_score REAL,
                saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(request_id, accession)
            )
        """)

        connection.commit()

    finally:
        connection.close()


def save_blast_results(job, results):
    initialize_blast_database()

    connection = get_connection()
    saved_count = 0

    try:
        for result in results:
            cursor = connection.execute("""
                INSERT OR IGNORE INTO blast_results (
                    request_id,
                    program,
                    database_name,
                    query_length,
                    title,
                    accession,
                    identity,
                    query_coverage,
                    evalue,
                    bit_score
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                job.get("rid"),
                job.get("program"),
                job.get("database"),
                job.get("sequence_length"),
                result.get("title"),
                result.get("accession"),
                result.get("identity"),
                result.get("query_coverage"),
                str(result.get("evalue", "")),
                float(result.get("bit_score") or 0)
            ))

            if cursor.rowcount > 0:
                saved_count += 1

        connection.commit()
        return saved_count

    finally:
        connection.close()


def get_saved_blast_results():
    initialize_blast_database()

    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT *
            FROM blast_results
            ORDER BY saved_at DESC
        """).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


def search_saved_blast_results(keyword):
    initialize_blast_database()

    connection = get_connection()

    try:
        term = f"%{keyword}%"

        rows = connection.execute("""
            SELECT *
            FROM blast_results
            WHERE title LIKE ?
               OR accession LIKE ?
               OR request_id LIKE ?
            ORDER BY saved_at DESC
        """, (term, term, term)).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()
