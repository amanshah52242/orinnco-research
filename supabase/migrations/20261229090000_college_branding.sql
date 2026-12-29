-- College logo and certificate design. Certificates remember the college they were earned through.

-- One row per college, or per agreement before its college exists (logo given in the application form).
CREATE TABLE IF NOT EXISTS public.college_branding (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    college_id UUID UNIQUE REFERENCES public.colleges(id) ON DELETE CASCADE,
    contract_id UUID UNIQUE REFERENCES public.institution_contracts(id) ON DELETE CASCADE,
    logo_png TEXT CHECK (char_length(logo_png) <= 700000),
    department TEXT CHECK (char_length(department) <= 100),
    signatory_name TEXT CHECK (char_length(signatory_name) <= 80),
    signatory_title TEXT CHECK (char_length(signatory_title) <= 80),
    style TEXT NOT NULL DEFAULT 'dark' CHECK (style IN ('dark', 'light')),
    permission_by TEXT NOT NULL CHECK (char_length(permission_by) <= 150),
    permission_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (num_nonnulls(college_id, contract_id) = 1)
);

-- Only the app server (service key) may touch it.
ALTER TABLE public.college_branding ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.college_branding FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.college_branding TO service_role;

-- {id, name, roll_no, class_name} at the time the certificate was earned; NULL for individual users.
ALTER TABLE public.certificates ADD COLUMN IF NOT EXISTS college JSONB;
