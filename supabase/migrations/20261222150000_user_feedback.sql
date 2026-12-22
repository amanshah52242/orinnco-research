-- ORINNCO user feedback submissions
CREATE TABLE IF NOT EXISTS public.user_feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT,
    category TEXT NOT NULL,
    message TEXT NOT NULL CHECK (char_length(message) BETWEEN 3 AND 5000),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_user_feedback_created_at ON public.user_feedback(created_at DESC);
ALTER TABLE public.user_feedback ENABLE ROW LEVEL SECURITY;
GRANT INSERT ON public.user_feedback TO authenticated;
DROP POLICY IF EXISTS "Users submit their own feedback" ON public.user_feedback;
CREATE POLICY "Users submit their own feedback"
ON public.user_feedback FOR INSERT TO authenticated
WITH CHECK (user_id = auth.uid());
