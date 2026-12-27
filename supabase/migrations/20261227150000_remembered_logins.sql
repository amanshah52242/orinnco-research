-- "Keep me logged in": one row per remembered browser. The browser holds a random code; only its SHA-256 hash is stored here.
CREATE TABLE IF NOT EXISTS public.remembered_logins (
    token_hash TEXT PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS remembered_logins_user_idx ON public.remembered_logins (user_id);

-- Only the app server (service key) may read or write it.
ALTER TABLE public.remembered_logins ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.remembered_logins FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, DELETE ON public.remembered_logins TO service_role;
