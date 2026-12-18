-- ORINNCO: owner controls for Premium (admin panel), user notices and app settings.
-- Run once in Supabase > SQL Editor after 20261217120000_payments_pro.sql. Safe to run again.
-- Only the app server (service key) writes these tables, so a student cannot change them.

-- 1. App-wide switches the owner can flip from the Admin panel (for example free_launch on/off)
CREATE TABLE IF NOT EXISTS public.app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.app_settings ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.app_settings FROM anon, authenticated;
GRANT SELECT ON public.app_settings TO anon, authenticated;
DROP POLICY IF EXISTS "Anyone can read app settings" ON public.app_settings;
CREATE POLICY "Anyone can read app settings" ON public.app_settings
FOR SELECT TO anon, authenticated USING (true);

-- 2. Extra subscription details for owner actions
--    source: how the plan was given (payment, admin_gift, college)
--    note: owner's private note, shown only in the Admin panel
--    launch_excluded: TRUE = this user must buy Pro even while the free launch is on
ALTER TABLE public.subscriptions ADD COLUMN IF NOT EXISTS source TEXT;
ALTER TABLE public.subscriptions ADD COLUMN IF NOT EXISTS note TEXT;
ALTER TABLE public.subscriptions ADD COLUMN IF NOT EXISTS launch_excluded BOOLEAN NOT NULL DEFAULT FALSE;

-- 3. Messages from the owner to one user (for example "Please upgrade to Pro")
CREATE TABLE IF NOT EXISTS public.user_notices (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL DEFAULT 'info' CHECK (kind IN ('info', 'upgrade', 'gift')),
    message TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    dismissed_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_user_notices_user ON public.user_notices(user_id, created_at DESC);
ALTER TABLE public.user_notices ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.user_notices FROM anon, authenticated;
GRANT SELECT ON public.user_notices TO authenticated;
GRANT UPDATE (dismissed_at) ON public.user_notices TO authenticated;
DROP POLICY IF EXISTS "Users read their own notices" ON public.user_notices;
CREATE POLICY "Users read their own notices" ON public.user_notices
FOR SELECT TO authenticated USING (user_id = auth.uid());
DROP POLICY IF EXISTS "Users dismiss their own notices" ON public.user_notices;
CREATE POLICY "Users dismiss their own notices" ON public.user_notices
FOR UPDATE TO authenticated USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- 4. Let users edit their own display name in profiles (if the table exists)
DO $$
BEGIN
    IF to_regclass('public.profiles') IS NOT NULL THEN
        EXECUTE 'GRANT UPDATE (full_name) ON public.profiles TO authenticated';
        EXECUTE 'DROP POLICY IF EXISTS "Users update their own name" ON public.profiles';
        EXECUTE 'CREATE POLICY "Users update their own name" ON public.profiles FOR UPDATE TO authenticated '
                'USING (id = auth.uid()) WITH CHECK (id = auth.uid())';
    END IF;
END $$;
