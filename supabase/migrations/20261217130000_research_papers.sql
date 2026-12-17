-- ORINNCO Research: saved papers are private to each user
CREATE TABLE IF NOT EXISTS public.research_papers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL DEFAULT auth.uid() REFERENCES auth.users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    authors TEXT,
    journal TEXT,
    publication_year INTEGER,
    doi TEXT,
    abstract TEXT,
    source TEXT,
    url TEXT,
    research_field TEXT,
    keywords TEXT,
    saved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, doi)
);

CREATE INDEX IF NOT EXISTS idx_papers_user ON public.research_papers(user_id, saved_at DESC);

ALTER TABLE public.research_papers ENABLE ROW LEVEL SECURITY;

GRANT SELECT, INSERT, UPDATE, DELETE ON public.research_papers TO authenticated;

DROP POLICY IF EXISTS "Users manage their own papers" ON public.research_papers;
CREATE POLICY "Users manage their own papers"
ON public.research_papers
FOR ALL TO authenticated
USING (user_id = auth.uid())
WITH CHECK (user_id = auth.uid());
