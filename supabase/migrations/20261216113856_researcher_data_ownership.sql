-- ORINNCO Research: researcher-wise data ownership

-- 1. Research Projects
CREATE TABLE IF NOT EXISTS public.research_projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    project_name TEXT NOT NULL,
    research_field TEXT,
    description TEXT,
    status TEXT NOT NULL DEFAULT 'Active'
        CHECK (status IN ('Active', 'On Hold', 'Completed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Research Notes
CREATE TABLE IF NOT EXISTS public.research_notes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.research_projects(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. BLAST History
CREATE TABLE IF NOT EXISTS public.blast_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    request_id TEXT,
    program TEXT,
    database_name TEXT,
    query_length INTEGER,
    title TEXT,
    accession TEXT,
    identity DOUBLE PRECISION,
    query_coverage DOUBLE PRECISION,
    evalue TEXT,
    bit_score DOUBLE PRECISION,
    saved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, request_id, accession)
);

-- 4. Indexes
CREATE INDEX IF NOT EXISTS idx_projects_user
ON public.research_projects(user_id);

CREATE INDEX IF NOT EXISTS idx_notes_user_project
ON public.research_notes(user_id, project_id);

CREATE INDEX IF NOT EXISTS idx_blast_user
ON public.blast_results(user_id);

-- 5. Enable Row Level Security
ALTER TABLE public.research_projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.research_notes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.blast_results ENABLE ROW LEVEL SECURITY;

-- 6. Permissions
GRANT SELECT, INSERT, UPDATE, DELETE
ON public.research_projects TO authenticated;

GRANT SELECT, INSERT, UPDATE, DELETE
ON public.research_notes TO authenticated;

GRANT SELECT, INSERT, UPDATE, DELETE
ON public.blast_results TO authenticated;

-- 7. Project ownership
DROP POLICY IF EXISTS "Users manage their own projects"
ON public.research_projects;

CREATE POLICY "Users manage their own projects"
ON public.research_projects
FOR ALL TO authenticated
USING (user_id = auth.uid())
WITH CHECK (user_id = auth.uid());

-- 8. Notes ownership and parent-project verification
DROP POLICY IF EXISTS "Users manage notes in their own projects"
ON public.research_notes;

CREATE POLICY "Users manage notes in their own projects"
ON public.research_notes
FOR ALL TO authenticated
USING (
    user_id = auth.uid()
    AND EXISTS (
        SELECT 1 FROM public.research_projects p
        WHERE p.id = project_id
        AND p.user_id = auth.uid()
    )
)
WITH CHECK (
    user_id = auth.uid()
    AND EXISTS (
        SELECT 1 FROM public.research_projects p
        WHERE p.id = project_id
        AND p.user_id = auth.uid()
    )
);

-- 9. BLAST ownership
DROP POLICY IF EXISTS "Users manage their own BLAST results"
ON public.blast_results;

CREATE POLICY "Users manage their own BLAST results"
ON public.blast_results
FOR ALL TO authenticated
USING (user_id = auth.uid())
WITH CHECK (user_id = auth.uid());
