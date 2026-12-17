-- ORINNCO Research: student idea and startup submissions

CREATE TABLE IF NOT EXISTS public.idea_submissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT,
    title TEXT NOT NULL,
    submission_type TEXT NOT NULL,
    sector TEXT,
    stage TEXT,
    problem TEXT NOT NULL,
    solution TEXT NOT NULL,
    novelty TEXT,
    target_users TEXT,
    applicant_name TEXT NOT NULL,
    institution TEXT,
    team_size INTEGER,
    team_details TEXT,
    funding_needed_inr BIGINT,
    use_of_funds TEXT,
    milestones TEXT,
    ip_status TEXT,
    status TEXT NOT NULL DEFAULT 'Submitted',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_idea_submissions_user
ON public.idea_submissions(user_id);

ALTER TABLE public.idea_submissions ENABLE ROW LEVEL SECURITY;

-- Students can add and read only their own submissions.
-- They cannot edit or delete after submitting, and cannot change the status.
GRANT SELECT, INSERT ON public.idea_submissions TO authenticated;

DROP POLICY IF EXISTS "Users read their own ideas" ON public.idea_submissions;
CREATE POLICY "Users read their own ideas"
ON public.idea_submissions
FOR SELECT TO authenticated
USING (user_id = auth.uid());

DROP POLICY IF EXISTS "Users submit their own ideas" ON public.idea_submissions;
CREATE POLICY "Users submit their own ideas"
ON public.idea_submissions
FOR INSERT TO authenticated
WITH CHECK (user_id = auth.uid() AND status = 'Submitted');
