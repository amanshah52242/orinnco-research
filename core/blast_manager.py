import streamlit as st

from core.auth import get_authenticated_supabase_client


def get_user_context():
    """Return the authenticated Supabase client and current user's ID."""
    user = st.session_state.get("sb_user")

    if not user or not user.get("id"):
        raise RuntimeError("Please sign in to access your BLAST history.")

    client = get_authenticated_supabase_client()
    return client, user["id"]


def save_blast_results(job, results):
    """Save BLAST results securely under the current researcher's account."""
    if not results:
        return 0

    client, user_id = get_user_context()
    records = []

    for result in results:
        records.append({
            "user_id": user_id,
            "request_id": job.get("rid"),
            "program": job.get("program"),
            "database_name": job.get("database"),
            "query_length": job.get("sequence_length"),
            "title": result.get("title"),
            "accession": result.get("accession"),
            "identity": result.get("identity"),
            "query_coverage": result.get("query_coverage"),
            "evalue": str(result.get("evalue", "")),
            "bit_score": float(result.get("bit_score") or 0),
        })

    response = (
        client.table("blast_results")
        .upsert(
            records,
            on_conflict="user_id,request_id,accession",
            ignore_duplicates=True
        )
        .execute()
    )

    return len(response.data or [])


def get_saved_blast_results():
    """Fetch only the current researcher's saved BLAST results."""
    client, user_id = get_user_context()

    response = (
        client.table("blast_results")
        .select("*")
        .eq("user_id", user_id)
        .order("saved_at", desc=True)
        .execute()
    )

    return response.data or []


def search_saved_blast_results(keyword):
    """Search only the current researcher's BLAST history."""
    keyword = (keyword or "").strip()

    if not keyword:
        return get_saved_blast_results()

    client, user_id = get_user_context()
    term = f"%{keyword}%"
    results_by_id = {}

    for column in ("title", "accession", "request_id"):
        response = (
            client.table("blast_results")
            .select("*")
            .eq("user_id", user_id)
            .ilike(column, term)
            .order("saved_at", desc=True)
            .execute()
        )

        for record in response.data or []:
            results_by_id[record["id"]] = record

    return sorted(
        results_by_id.values(),
        key=lambda record: record.get("saved_at") or "",
        reverse=True
    )
