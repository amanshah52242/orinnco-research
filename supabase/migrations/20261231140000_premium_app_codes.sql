-- The phone app (orinnco.com/practice) opens only with a premium member's app code.
-- The code itself is never stored, only its SHA-256 hash. One code works on at most 3 phones or browsers.
CREATE TABLE IF NOT EXISTS public.app_codes (
    user_id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    code_hash TEXT NOT NULL UNIQUE,
    version INTEGER NOT NULL DEFAULT 1,
    staff BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS public.app_devices (
    user_id UUID NOT NULL REFERENCES public.app_codes(user_id) ON DELETE CASCADE,
    device_hash TEXT NOT NULL,
    first_seen TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, device_hash)
);
ALTER TABLE public.app_codes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.app_devices ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.app_codes, public.app_devices FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.app_codes, public.app_devices TO service_role;

-- The only thing a phone may ask: "does this code open the app here?" It answers yes or no, never who the member is.
CREATE OR REPLACE FUNCTION public.orinnco_app_open(p_code TEXT, p_device TEXT)
RETURNS JSONB LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
DECLARE
    v_code TEXT := upper(regexp_replace(coalesce(p_code, ''), '[^A-Za-z0-9]', '', 'g'));
    v_row public.app_codes%ROWTYPE;
    v_end TIMESTAMPTZ;
    v_ok BOOLEAN := FALSE;
    v_dev TEXT;
BEGIN
    IF length(v_code) <> 12 OR length(coalesce(p_device, '')) NOT BETWEEN 16 AND 64 THEN
        RETURN jsonb_build_object('ok', FALSE, 'why', 'code');
    END IF;
    SELECT * INTO v_row FROM public.app_codes
     WHERE code_hash = encode(sha256(convert_to(v_code, 'UTF8')), 'hex') FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('ok', FALSE, 'why', 'code');
    END IF;
    IF v_row.staff THEN
        v_ok := TRUE;
    ELSE
        SELECT TRUE, s.current_period_end INTO v_ok, v_end FROM public.subscriptions s
         WHERE s.user_id = v_row.user_id AND s.status = 'active' AND s.plan IN ('pro', 'researcher', 'college')
           AND (s.current_period_end IS NULL OR s.current_period_end > now())
           AND (s.plan <> 'college' OR EXISTS (
                SELECT 1 FROM public.college_members m JOIN public.colleges c ON c.id = m.college_id
                 WHERE m.user_id = s.user_id AND c.status = 'active' AND (c.valid_until IS NULL OR c.valid_until > now())))
         LIMIT 1;
    END IF;
    IF NOT coalesce(v_ok, FALSE) THEN
        RETURN jsonb_build_object('ok', FALSE, 'why', 'plan');
    END IF;
    v_dev := encode(sha256(convert_to(p_device, 'UTF8')), 'hex');
    UPDATE public.app_devices SET last_seen = now() WHERE user_id = v_row.user_id AND device_hash = v_dev;
    IF NOT FOUND THEN
        IF (SELECT count(*) FROM public.app_devices WHERE user_id = v_row.user_id) >= 3 THEN
            RETURN jsonb_build_object('ok', FALSE, 'why', 'devices');
        END IF;
        INSERT INTO public.app_devices (user_id, device_hash) VALUES (v_row.user_id, v_dev);
    END IF;
    RETURN jsonb_build_object('ok', TRUE, 'until', v_end);
END $$;
REVOKE ALL ON FUNCTION public.orinnco_app_open(TEXT, TEXT) FROM PUBLIC, authenticated;
GRANT EXECUTE ON FUNCTION public.orinnco_app_open(TEXT, TEXT) TO anon, service_role;
