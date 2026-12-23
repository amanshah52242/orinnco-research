-- Evaluate auth.uid() once per statement in row-level security policies.
-- This preserves the ownership checks while avoiding per-row function evaluation.
ALTER POLICY "Users manage their own BLAST results" ON public.blast_results
    USING (user_id = (SELECT auth.uid()))
    WITH CHECK (user_id = (SELECT auth.uid()));

ALTER POLICY "Users read their own certificates" ON public.certificates
    USING (user_id = (SELECT auth.uid()));

ALTER POLICY "Users read their own ideas" ON public.idea_submissions
    USING (user_id = (SELECT auth.uid()));

ALTER POLICY "Users submit their own ideas" ON public.idea_submissions
    WITH CHECK (user_id = (SELECT auth.uid()) AND status = 'Submitted');

ALTER POLICY "Users manage their own lab results" ON public.lab_results
    USING (user_id = (SELECT auth.uid()))
    WITH CHECK (user_id = (SELECT auth.uid()));

ALTER POLICY "Users read their own payments" ON public.payments
    USING (user_id = (SELECT auth.uid()));

-- The existing "Users update own profile" policy already enforces the same
-- ownership condition and uses the optimized scalar-subquery form.
DROP POLICY IF EXISTS "Users update their own name" ON public.profiles;

ALTER POLICY "Users manage notes in their own projects" ON public.research_notes
    USING (
        user_id = (SELECT auth.uid())
        AND EXISTS (
            SELECT 1 FROM public.research_projects p
            WHERE p.id = research_notes.project_id
              AND p.user_id = (SELECT auth.uid())
        )
    )
    WITH CHECK (
        user_id = (SELECT auth.uid())
        AND EXISTS (
            SELECT 1 FROM public.research_projects p
            WHERE p.id = research_notes.project_id
              AND p.user_id = (SELECT auth.uid())
        )
    );

ALTER POLICY "Users manage their own papers" ON public.research_papers
    USING (user_id = (SELECT auth.uid()))
    WITH CHECK (user_id = (SELECT auth.uid()));

ALTER POLICY "Users manage their own projects" ON public.research_projects
    USING (user_id = (SELECT auth.uid()))
    WITH CHECK (user_id = (SELECT auth.uid()));

ALTER POLICY "Users read their own plan" ON public.subscriptions
    USING (user_id = (SELECT auth.uid()));

ALTER POLICY "Users submit their own feedback" ON public.user_feedback
    WITH CHECK (user_id = (SELECT auth.uid()));

ALTER POLICY "Users dismiss their own notices" ON public.user_notices
    USING (user_id = (SELECT auth.uid()))
    WITH CHECK (user_id = (SELECT auth.uid()));

ALTER POLICY "Users read their own notices" ON public.user_notices
    USING (user_id = (SELECT auth.uid()));
