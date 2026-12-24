"""Saved research papers, stored per user in Supabase (table research_papers, with RLS).

PRIVATE_PAPERS: each signed-in user only sees and saves their own papers.
"""
import logging
import time

import streamlit as st

from core.auth import get_authenticated_supabase_client
from services.classifier import classify_research

log = logging.getLogger("orinnco.papers")
TABLE = "research_papers"
CACHE_KEY = "_saved_papers_cache"
CACHE_SECONDS = 300


def _forget_cache():
    st.session_state.pop(CACHE_KEY, None)


def _user_id():
    user = st.session_state.get("sb_user") or {}
    if not user.get("id"):
        raise RuntimeError("Please sign in to continue.")
    return user["id"]


def _year(value):
    try:
        return int(str(value)[:4])
    except (TypeError, ValueError):
        return None


def save_paper(paper):
    """Save a paper for the signed-in user. Returns False if it was already saved."""
    classification = classify_research(
        title=paper.get("title", ""),
        abstract=paper.get("abstract", ""),
        keywords=paper.get("keywords", ""),
    )
    user_id = _user_id()
    client = get_authenticated_supabase_client()

    doi = (paper.get("doi") or "").strip() or None
    if doi:
        existing = (client.table(TABLE).select("id").eq("user_id", user_id).eq("doi", doi).limit(1).execute())
        if existing.data:
            return False

    row = {
        "user_id": user_id,
        "title": paper.get("title") or "Untitled research paper",
        "authors": paper.get("authors"),
        "journal": paper.get("journal"),
        "publication_year": _year(paper.get("year")),
        "doi": doi,
        "abstract": paper.get("abstract"),
        "source": paper.get("source"),
        "url": paper.get("url"),
        "research_field": classification["primary_field"],
        "keywords": paper.get("keywords", ""),
    }
    client.table(TABLE).insert(row).execute()
    _forget_cache()
    return True


def get_saved_papers():
    """All papers saved by the signed-in user, newest first. Empty list if anything fails."""
    user_id = (st.session_state.get("sb_user") or {}).get("id")
    cached = st.session_state.get(CACHE_KEY)
    if cached and cached["user"] == user_id and time.time() < cached["until"]:
        return list(cached["rows"])
    try:
        client = get_authenticated_supabase_client()
        response = (client.table(TABLE).select("*").eq("user_id", _user_id())
                    .order("saved_at", desc=True).execute())
        rows = response.data or []
        st.session_state[CACHE_KEY] = {"user": user_id, "rows": rows, "until": time.time() + CACHE_SECONDS}
        return list(rows)
    except Exception:
        log.exception("Could not load saved papers")
        return []


def search_saved_papers(keyword):
    """Search the signed-in user's own papers."""
    keyword = (keyword or "").strip().lower()
    papers = get_saved_papers()
    if not keyword:
        return papers
    fields = ("title", "authors", "abstract", "research_field", "keywords")
    return [p for p in papers if any(keyword in str(p.get(f) or "").lower() for f in fields)]
