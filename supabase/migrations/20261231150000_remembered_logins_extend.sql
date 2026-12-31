-- "Keep me logged in" is renewed at every visit, so the app server must be able to move the end date.
GRANT UPDATE (expires_at) ON public.remembered_logins TO service_role;
